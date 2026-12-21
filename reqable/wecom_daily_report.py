"""企业微信「研发人员日报」自动提交。

接口是普通函数，可直接 import 调用：

    from wecom_daily_report import send_daily_report

    # 最简单：一段文本就是「今日工作内容」
    send_daily_report("修了 QC 表的 url 解析，给 DLC 中台补了 3 个字段")

    # 指定项目与工时（项目 1~7，工时 1~8）
    send_daily_report("跑通了 xx 采集", project=6, hours=6)

    # 多行（一天做了多个项目，报表就是多行表格）
    send_daily_report(rows=[
        {"project": 6, "content": "xx 采集上线", "hours": 6},
        {"project": 7, "content": "日常答疑", "hours": 2},
    ])

    # 带「明日计划」（表单 question_id=2，富文本独立字段，非必填）
    send_daily_report(
        "跑通了 xx 采集",
        project=6,
        hours=8,
        tomorrow="1、继续推进 yy 采集（预计 4h）\n2、处理 zz 告警",
    )

    # 覆盖修改当天已提交的那条（需 journaluuid + answer_id，由调用方传入）
    modify_daily_report(
        "修改后的工作内容",
        project=7,
        hours=8,
        tomorrow="1、明日计划",
        journaluuid="4mrtm1qNv6GZU4wpu7UwSY8frtd…",
        answer_id=18,
    )

    # 只拼装不发送，用于联调
    send_daily_report("测试内容", dry_run=True)

项目编号（question_id=1 的选项）：
    1 基于Spring AI的SaaS平台系统     2 自助式数据清洗平台
    3 基于DLC的数据湖化中台系统       4 基于大模型的电商评论智能打标与评分系统
    5 AGI驱动的品类标准化模型系统     6 AI驱动的智能化数据采集系统
    7 其他日常工作（默认）

两种提交模式：
    send_daily_report   首次提交（type=8，无 journaluuid / modify_answer_id）
    modify_daily_report 覆盖修改当天已提交的那条（type=9 + 顶层 journaluuid + modify_answer_id）
    注意：submit_again=true 只表示「允许再次提交」，不会擦除旧记录；要改已提交的记录必须用 modify。

cookie 来源（按优先级自动回退，任一成功即缓存 12 小时）：
    1. 调用时显式传入 cookie=
    2. 本地缓存 %LOCALAPPDATA%\\wecom_daily\\cookie.json
    3. 企微 CEF 库 D:\\WXWork\\qtCef\\Network\\Cookies（需企微已退出，运行时被独占锁）
    4. Reqable 抓包库 %APPDATA%\\Reqable\\box\\data.mdb（明文，需近期有 doc 域流量）
"""

from __future__ import annotations

import base64
import ctypes
import glob
import json
import os
import re
import shutil
import sqlite3
import tempfile
import time
from ctypes import wintypes
from typing import Any

import requests
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

# ---------------------------------------------------------------- 常量

DOC_COOKIE_HOSTS = (".doc.weixin.qq.com",)
CEF_COOKIE_DB = r"D:\WXWork\qtCef\Network\Cookies"
CEF_LOCAL_STATE = r"D:\WXWork\Local State"
REQABLE_MDB = os.path.join(os.environ.get("APPDATA", ""), "Reqable", "box", "data.mdb")
CACHE_PATH = os.path.join(
    os.environ.get("LOCALAPPDATA", tempfile.gettempdir()), "wecom_daily", "cookie.json"
)
CACHE_TTL_SECONDS = 12 * 3600
SENT_PATH = os.path.join(
    os.environ.get("LOCALAPPDATA", tempfile.gettempdir()), "wecom_daily", "sent.json"
)

USER_INFO_URL = "https://doc.weixin.qq.com/cgi-bin/online_docs/user_info?f=json"
SUBMIT_URL = "https://doc.weixin.qq.com/formcol/answer_page"

# 表单标识（2026 年研发人员日报，抓包固定值，换模板时覆盖参数）
DEFAULT_FORM_ID = "AJIAbAe9AA4ASYAxgbMAIgCNha6ca4Uyj_base"
DEFAULT_TEMPLATE_ID = "C4cA2YEbNa9vRHEX9t1EQzNQyECVNvLXkRzdkpmrd"
DEFAULT_MANAGER_VID = "1688851108741881"

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; WOW64) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/129.0.6668.101 Safari/537.36 Language/zh ColorScheme/Light wxwork/5.0.13 "
    "(MicroMessenger/6.2) WindowsWechat  MailPlugin_Electron WeMail embeddisk "
    "wwmver/3.26.511.637"
)


# ---------------------------------------------------------------- cookie 读取

class _BLOB(ctypes.Structure):
    _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]


def _dpapi_decrypt(data: bytes) -> bytes:
    crypt32 = ctypes.WinDLL("crypt32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    src = _BLOB(len(data), ctypes.cast(ctypes.create_string_buffer(data), ctypes.POINTER(ctypes.c_char)))
    dst = _BLOB()
    if not crypt32.CryptUnprotectData(ctypes.byref(src), None, None, None, None, 0, ctypes.byref(dst)):
        raise OSError(ctypes.get_last_error(), "CryptUnprotectData failed")
    try:
        return ctypes.string_at(dst.pbData, dst.cbData)
    finally:
        kernel32.LocalFree(dst.pbData)


def _aes_key(local_state: str = CEF_LOCAL_STATE) -> bytes:
    raw = json.load(open(local_state, encoding="utf-8"))["os_crypt"]["encrypted_key"]
    blob = base64.b64decode(raw)
    if blob[:5] == b"DPAPI":
        blob = blob[5:]
    return _dpapi_decrypt(blob)


def _decrypt_value(ev: bytes, key: bytes) -> str | None:
    if not ev:
        return None
    if ev[:3] in (b"v10", b"v11"):
        try:
            return AESGCM(key).decrypt(ev[3:15], ev[15:], None).decode("utf-8")
        except Exception:
            return None
    try:
        return _dpapi_decrypt(ev).decode("utf-8")
    except Exception:
        return None


def cookies_from_cef(db_path: str = CEF_COOKIE_DB, local_state: str = CEF_LOCAL_STATE) -> str:
    """从企微 CEF cookie 库读 doc 域 cookie。企微运行时会抛 PermissionError。"""
    if not os.path.exists(db_path):
        raise FileNotFoundError(f"找不到 cookie 库：{db_path}")
    tmp = tempfile.mkdtemp(prefix="wecom_ck_")
    dst = os.path.join(tmp, "Cookies.db")
    try:
        shutil.copy2(db_path, dst)
    except PermissionError as e:
        raise PermissionError(
            "企微正在运行，cookie 库被独占锁定。请退出企业微信后重试，"
            "或改用 cookie= 直接传入。"
        ) from e

    placeholders = ",".join("?" * len(DOC_COOKIE_HOSTS))
    conn = sqlite3.connect(f"file:{dst.replace(os.sep, '/')}?mode=ro", uri=True)
    try:
        rows = conn.execute(
            f"select name, encrypted_value, value from cookies where host_key in ({placeholders})",
            DOC_COOKIE_HOSTS,
        ).fetchall()
    finally:
        conn.close()

    if not rows:
        raise RuntimeError("cookie 库里没有 doc.weixin.qq.com 条目")

    key = None
    parts = []
    for name, ev, plain in rows:
        val = plain or None
        if not val:
            key = key or _aes_key(local_state)
            val = _decrypt_value(ev or b"", key)
        if val:
            parts.append(f"{name}={val}")
    if not any(p.startswith("wedoc_sid=") for p in parts):
        raise RuntimeError("没解出 wedoc_sid，cookie 可能已失效")
    return "; ".join(parts)


def cookies_from_reqable(mdb_path: str = REQABLE_MDB) -> str:
    """从 Reqable 抓包库提最近一次的明文 cookie。"""
    if not os.path.exists(mdb_path):
        raise FileNotFoundError(f"找不到 {mdb_path}")
    data = open(mdb_path, "rb").read()
    vals = [
        m.decode("utf-8", "replace")
        for m in re.findall(rb'"key":"cookie","value":"((?:[^"\\]|\\.)*)"', data)
    ]
    cands = [v for v in vals if "wedoc_sid=" in v]
    if not cands:
        raise RuntimeError("抓包库里没有带 wedoc_sid 的 cookie（先用企微打开一次日报页面）")
    return max(cands, key=len)


def _load_cache() -> str | None:
    try:
        obj = json.load(open(CACHE_PATH, encoding="utf-8"))
    except Exception:
        return None
    if time.time() - obj.get("saved_at", 0) > CACHE_TTL_SECONDS:
        return None
    return obj.get("cookie") or None


def _save_cache(cookie: str) -> None:
    os.makedirs(os.path.dirname(CACHE_PATH), exist_ok=True)
    with open(CACHE_PATH, "w", encoding="utf-8") as f:
        json.dump({"saved_at": time.time(), "cookie": cookie}, f)


def check_cookie(cookie: str, timeout: int = 15) -> dict[str, Any]:
    """探活：cgicode==0 表示 cookie 有效。"""
    try:
        r = requests.get(
            USER_INFO_URL,
            headers={
                "cookie": cookie,
                "user-agent": USER_AGENT,
                "accept": "application/json, text/plain, */*",
                "referer": "https://doc.weixin.qq.com/",
            },
            timeout=timeout,
        )
        j = r.json()
    except Exception as e:
        return {"ok": False, "error": f"{type(e).__name__}: {e}"}
    return {
        "ok": j.get("cgicode") == 0,
        "cgicode": j.get("cgicode"),
        "retcode": j.get("retcode"),
        "corp_name": j.get("corp_name"),
        "msg": j.get("msg"),
    }


def get_cookie(
    cookie: str | None = None,
    *,
    force_refresh: bool = False,
    verify: bool = True,
    timeout: int = 15,
) -> str:
    """按优先级取一个探活通过的 cookie。"""
    if cookie:
        if verify:
            info = check_cookie(cookie, timeout=timeout)
            if not info["ok"]:
                raise RuntimeError(f"传入的 cookie 无效：{info}")
        return cookie

    if not force_refresh:
        cached = _load_cache()
        if cached:
            if not verify or check_cookie(cached, timeout=timeout)["ok"]:
                return cached

    errors = []
    for name, fn in (("cef", cookies_from_cef), ("reqable", cookies_from_reqable)):
        try:
            ck = fn()
        except Exception as e:
            errors.append(f"{name}: {e}")
            continue
        if verify:
            info = check_cookie(ck, timeout=timeout)
            if not info["ok"]:
                errors.append(f"{name}: 探活失败 {info.get('msg') or info}")
                continue
        _save_cache(ck)
        return ck

    raise RuntimeError("拿不到可用 cookie：\n  " + "\n  ".join(errors))


# ---------------------------------------------------------------- 表单拼装

def build_form_reply(rows: list[dict[str, Any]], tomorrow: str | None = None) -> dict[str, Any]:
    """rows: [{"project": 6, "content": "...", "hours": 4}, ...]

    tomorrow: 明日计划（表单 question_id=2，reply_type 24 富文本，每行包一个 <div>）
    """
    table_rows = []
    for i, row in enumerate(rows):
        project = row.get("project", 7)
        content = str(row.get("content", "")).strip()
        hours = row.get("hours", 4)
        if not content:
            raise ValueError(f"第 {i + 1} 行内容的 content 为空")
        table_rows.append(
            {
                "items": [
                    {"question_id": "1", "option_reply": [str(project)]},
                    {"question_id": "2", "text_reply": str(hours)},
                    {"question_id": "3", "text_reply": content},
                ]
            }
        )
    items: list[dict[str, Any]] = [{"question_id": "1", "table_replys": table_rows}]
    if tomorrow:
        divs = "".join(
            f"<div>{line.strip()}</div>" for line in str(tomorrow).splitlines() if line.strip()
        )
        if divs:
            items.append({"question_id": "2", "rich_text_reply": {"text_reply": divs}})
    return {"items": items}


def _find_key(obj: Any, key: str) -> Any:
    """在嵌套结构里找第一个指定 key 的值（提交响应结构随版本变化，不做强绑定）。"""
    if isinstance(obj, dict):
        if key in obj:
            return obj[key]
        for v in obj.values():
            found = _find_key(v, key)
            if found is not None:
                return found
    elif isinstance(obj, list):
        for v in obj:
            found = _find_key(v, key)
            if found is not None:
                return found
    return None


def _answer_info(body: Any) -> dict[str, Any]:
    """从提交响应提取 answer_id / journaluuid / form_id（用于后续覆盖修改）。"""
    answers = _find_key(body, "answer_replys") or []
    answer_id = None
    if isinstance(answers, list) and answers:
        answer_id = answers[0].get("answer_id") if isinstance(answers[0], dict) else None
    return {
        "answer_id": answer_id or _find_key(body, "answer_id"),
        "journaluuid": _find_key(body, "journaluuid"),
        "form_id": _find_key(body, "form_id"),
    }


def _load_sent() -> dict[str, Any]:
    try:
        return json.load(open(SENT_PATH, encoding="utf-8"))
    except Exception:
        return {}


def _save_sent(state: dict[str, Any]) -> None:
    os.makedirs(os.path.dirname(SENT_PATH), exist_ok=True)
    with open(SENT_PATH, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=1)


def today_sent(day: str | None = None) -> dict[str, Any] | None:
    """查当天是否已提交过日报。day 格式 YYYY-MM-DD，缺省为今天。"""
    key = day or time.strftime("%Y-%m-%d")
    return _load_sent().get(key)


def _remember(day: str, info: dict[str, Any], mode: str) -> None:
    state = _load_sent()
    state[day] = {**info, "mode": mode, "at": time.strftime("%Y-%m-%d %H:%M:%S")}
    _save_sent(state)


def _cookie_dict(cookie: str) -> dict[str, str]:
    out = {}
    for part in cookie.split(";"):
        if "=" in part:
            k, v = part.split("=", 1)
            out[k.strip()] = v.strip()
    return out


# ---------------------------------------------------------------- 提交

def _normalize_rows(
    content: str | None, project: int, hours: int, rows: list[dict[str, Any]] | None
) -> list[dict[str, Any]]:
    if rows is None:
        if not content:
            raise ValueError("必须给 content 或 rows")
        rows = [{"project": project, "content": content, "hours": hours}]
    bad = [r for r in rows if not (1 <= int(r.get("hours", 4)) <= 8)]
    if bad:
        raise ValueError("工时必须在 1~8 之间")
    return rows


def _build_fields(
    form_reply: dict[str, Any],
    *,
    entry_type: str,
    form_id: str,
    template_id: str,
    manager_vid: str,
    journaluuid: str | None = None,
    answer_id: int | str | None = None,
    submit_again: bool = True,
    send_to_room: bool = False,
) -> dict[str, str]:
    """拼 multipart 字段。

    entry_type: "8" = 新建提交（首次）；"9" = 修改已有回答（必须带 journaluuid + answer_id）。
    实证：修改时额外带顶层 `journaluuid`、`modify_answer_id`，且 wwjournal_data.entry 内含 journaluuid。
    """
    entry: dict[str, Any] = {
        "mngreporter": [{"vid": manager_vid}],
        "reporter": [],
        "templateid": template_id,
        "doc_info": {"type": 2, "form_id": form_id, "template_id": template_id},
    }
    fields = {
        "form_id": form_id,
        "form_reply": json.dumps(form_reply, ensure_ascii=False),
        "type": entry_type,
        "check_setting": '{"can_anonymous":2}',
        "use_anonymous": "false",
        "submit_again": "true" if submit_again else "false",
        "isSendToRoom": "true" if send_to_room else "false",
        "f": "json",
    }
    if journaluuid:
        entry["journaluuid"] = journaluuid
        fields["journaluuid"] = journaluuid
    if answer_id is not None:
        fields["modify_answer_id"] = str(answer_id)
    fields["wwjournal_data"] = json.dumps({"entry": entry}, ensure_ascii=False)
    return fields


def _post_answer(
    fields: dict[str, str],
    cookie: str | None,
    *,
    verify_cookie: bool,
    timeout: int,
) -> dict[str, Any]:
    """POST 提交。注意：请求一旦发出即视为已提交，调用方不能把本地异常当作未提交。"""
    ck = get_cookie(cookie, verify=verify_cookie, timeout=timeout)
    sid = _cookie_dict(ck).get("wedoc_sid", "")
    if not sid:
        raise RuntimeError("cookie 里没有 wedoc_sid")

    r = requests.post(
        f"{SUBMIT_URL}?sid={sid}&wedoc_xsrf=1",
        files={k: (None, v) for k, v in fields.items()},
        headers={
            "cookie": ck,
            "user-agent": USER_AGENT,
            "accept": "application/json, text/plain, */*",
            "origin": "https://doc.weixin.qq.com",
            "referer": "https://doc.weixin.qq.com/",
        },
        timeout=timeout,
    )
    try:
        body = r.json()
    except Exception:
        body = {"raw": r.text[:500]}

    head = body.get("head") or {}
    ret = head.get("ret")
    ok = r.status_code == 200 and ret == 0
    info = _answer_info(body)
    if ok:
        _remember(time.strftime("%Y-%m-%d"), info, "create" if fields.get("type") == "8" else "modify")
    return {
        "ok": ok,
        "status": r.status_code,
        "ret": ret,
        "msg": head.get("msg"),
        "cgi": head.get("cgi"),
        **info,
        "response": {"head": head} if ok else body,
    }


def send_daily_report(
    content: str | None = None,
    *,
    project: int = 7,
    hours: int = 4,
    rows: list[dict[str, Any]] | None = None,
    tomorrow: str | None = None,
    cookie: str | None = None,
    dry_run: bool = False,
    verify_cookie: bool = True,
    submit_again: bool = True,
    send_to_room: bool = False,
    form_id: str = DEFAULT_FORM_ID,
    template_id: str = DEFAULT_TEMPLATE_ID,
    manager_vid: str = DEFAULT_MANAGER_VID,
    timeout: int = 30,
) -> dict[str, Any]:
    """首次提交一条日报（type=8，新建）。

    content:   工作内容正文；与 rows 二选一。给了 rows 就忽略 content/project/hours。
    project:   项目编号 1~7（默认 7 = 其他日常工作）。
    hours:     研发工时 1~8。
    tomorrow:  明日计划，写入表单 question_id=2（富文本，多行自动分 <div>）。
    dry_run:   只拼装并返回字段，不真正提交。

    重复调用会新增提交记录（submit_again 不会擦除旧记录）；要改已提交的那条，用 modify_daily_report。
    """
    rows = _normalize_rows(content, project, hours, rows)
    form_reply = build_form_reply(rows, tomorrow)
    fields = _build_fields(
        form_reply,
        entry_type="8",
        form_id=form_id,
        template_id=template_id,
        manager_vid=manager_vid,
        submit_again=submit_again,
        send_to_room=send_to_room,
    )
    result: dict[str, Any] = {
        "fields": fields,
        "rows": len(rows),
        "chars": sum(len(str(r.get("content", ""))) for r in rows),
        "has_tomorrow": bool(tomorrow and str(tomorrow).strip()),
        "mode": "create",
    }
    if dry_run:
        result.update({"ok": True, "dry_run": True})
        return result
    result.update(_post_answer(fields, cookie, verify_cookie=verify_cookie, timeout=timeout))
    return result


def modify_daily_report(
    content: str | None = None,
    *,
    journaluuid: str,
    answer_id: int | str,
    project: int = 7,
    hours: int = 4,
    rows: list[dict[str, Any]] | None = None,
    tomorrow: str | None = None,
    cookie: str | None = None,
    dry_run: bool = False,
    verify_cookie: bool = True,
    submit_again: bool = True,
    send_to_room: bool = False,
    form_id: str = DEFAULT_FORM_ID,
    template_id: str = DEFAULT_TEMPLATE_ID,
    manager_vid: str = DEFAULT_MANAGER_VID,
    timeout: int = 30,
) -> dict[str, Any]:
    """覆盖修改当天已提交的那条日报（type=9 + journaluuid + modify_answer_id）。

    journaluuid: 该条日报的 journal 标识（打开填写页的 URL / type=11 响应里有）。
    answer_id:   要覆盖的那条回答的 answer_id（type=11 响应里 answer_replys[].answer_id）。

    这两个值脚本不自动查询，必须显式传入；其余参数同 send_daily_report。
    """
    if not journaluuid or not str(journaluuid).strip():
        raise ValueError("modify_daily_report 必须提供 journaluuid")
    if answer_id is None or str(answer_id).strip() == "":
        raise ValueError("modify_daily_report 必须提供 answer_id")

    rows = _normalize_rows(content, project, hours, rows)
    form_reply = build_form_reply(rows, tomorrow)
    fields = _build_fields(
        form_reply,
        entry_type="9",
        form_id=form_id,
        template_id=template_id,
        manager_vid=manager_vid,
        journaluuid=str(journaluuid).strip(),
        answer_id=answer_id,
        submit_again=submit_again,
        send_to_room=send_to_room,
    )
    result: dict[str, Any] = {
        "fields": fields,
        "rows": len(rows),
        "chars": sum(len(str(r.get("content", ""))) for r in rows),
        "has_tomorrow": bool(tomorrow and str(tomorrow).strip()),
        "mode": "modify",
        "journaluuid": str(journaluuid).strip(),
        "answer_id": str(answer_id),
    }
    if dry_run:
        result.update({"ok": True, "dry_run": True})
        return result
    result.update(_post_answer(fields, cookie, verify_cookie=verify_cookie, timeout=timeout))
    return result


if __name__ == "__main__":
    # 最小自检：只拼装，不发送
    demo = send_daily_report(
        "【自检】这是一条 dry_run 内容，不会真正提交",
        project=7,
        hours=4,
        tomorrow="1、自检明日计划第一行\n2、自检明日计划第二行",
        dry_run=True,
    )
    print(json.dumps(demo, ensure_ascii=False, indent=2))
    print("\ncookie 探活：", check_cookie(get_cookie(verify=False)))
