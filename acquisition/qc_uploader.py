"""采集平台 QC 配置上传脚本（基于 Reqable 抓包还原）。

接口（均为 X-Access-Token + tenant-id: 1 鉴权）：
  GET  /acquisition-app/autocolletion/project/model/version/getSeedTactic?seedId=...
  POST /acquisition-app/autocolletion/verify/sql                      {"qcSql": "..."}
  POST /acquisition-app/autocolletion/project/model/version/batchEditSeedTactic

用法：
    from qc_uploader import QcUploader, make_sql_qc, make_speed_qc
    QcUploader(token).upload_qc("1952210140188315650", [
        make_sql_qc("我的QC", "SELECT 1 AS isPass"),
    ])
"""

import json
import time
import urllib.error
import urllib.parse
import urllib.request

BASE_URL = "http://43.163.97.96/sandalwood"
TENANT_ID = "1"


class QcUploader:
    def __init__(self, token: str, base_url: str = BASE_URL, tenant_id: str = TENANT_ID,
                 timeout: int = 30):
        self.token = token
        self.base_url = base_url.rstrip("/")
        self.tenant_id = tenant_id
        self.timeout = timeout

    # ---------- HTTP ----------
    def _request(self, method: str, path: str, body: dict | None = None,
                 query: dict | None = None) -> dict:
        url = f"{self.base_url}{path}"
        if query:
            url += "?" + urllib.parse.urlencode(query)
        data = json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None
        req = urllib.request.Request(url, data=data, method=method)
        req.add_header("X-Access-Token", self.token)
        req.add_header("tenant-id", self.tenant_id)
        req.add_header("Content-Type", "application/json")
        req.add_header("Accept", "application/json, text/plain, */*")
        req.add_header("Origin", self.base_url)
        req.add_header("Referer", f"{self.base_url}/micro/acquisition/operations/dispatch")
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            raise RuntimeError(f"{method} {path} HTTP {e.code}: {e.read().decode('utf-8', 'replace')}") from e
        if not payload.get("success"):
            raise RuntimeError(f"{method} {path} 业务失败: {payload}")
        return payload

    # ---------- 平台接口 ----------
    def get_seed_tactic(self, seed_id: str) -> dict:
        """返回 seedTacticDTO，含 seedId/seedName/theme/... 和 tactics 列表。"""
        return self._request(
            "GET",
            "/acquisition-app/autocolletion/project/model/version/getSeedTactic",
            query={"seedId": seed_id, "_t": str(time.time())},
        )["result"]

    def verify_sql(self, qc_sql: str) -> None:
        """平台只校验 SQL 合法性，不返回查询结果。失败会抛异常。"""
        self._request("POST", "/acquisition-app/autocolletion/verify/sql", body={"qcSql": qc_sql})

    def batch_edit_seed_tactic(self, seed_ids: list[str], seed_tactic_dto: dict) -> None:
        """整体覆盖：提交的 tactics 列表 = 该种子组最终的 QC 列表。"""
        self._request(
            "POST",
            "/acquisition-app/autocolletion/project/model/version/batchEditSeedTactic",
            body={"seedGroupCodes": seed_ids, "seedTacticDTOs": seed_tactic_dto},
        )

    # ---------- 高层 ----------
    def upload_qc(self, seed_id: str, tactics: list[dict], verify: bool = True,
                  dry_run: bool = False) -> dict:
        """读取当前配置 → 按 tacticsName 合并 → 校验 SQL → 提交。

        同名 tactic 整体替换，不同名追加，平台上有而本脚本未提及的旧 tactic 保留。
        dry_run=True 时只校验并打印，不提交。
        """
        dto = self.get_seed_tactic(seed_id)
        by_name = {t["tacticsName"]: t for t in dto.get("tactics", [])}
        for t in tactics:
            by_name[t["tacticsName"]] = t
        # 前端提交时不带 id（抓包 #55/#61），统一剥掉，平台按 name 重建
        dto["tactics"] = [{k: v for k, v in t.items() if k != "id"} for t in by_name.values()]

        if verify:
            for t in dto["tactics"]:
                if not t.get("customParam"):
                    continue
                start = time.time()
                self.verify_sql(t["customParam"])
                print(f"[verify] {t['tacticsName']} OK ({time.time() - start:.1f}s)")

        if dry_run:
            print(f"[dry-run] seedId={seed_id} 将提交 {len(dto['tactics'])} 条: "
                  + ", ".join(t["tacticsName"] for t in dto["tactics"]))
            return dto

        self.batch_edit_seed_tactic([seed_id], dto)
        print(f"[upload] seedId={seed_id} 已提交 {len(dto['tactics'])} 条 tactics")
        return dto


# ---------- tactic 构造器 ----------
def make_sql_qc(name: str, sql: str, monitor_frequency: int = 0, monitor_type: str = "0") -> dict:
    """普通 SQL QC（tacticsType=21）。SQL 需查出 isPass 列（1 通过 / 0 不通过）。"""
    return {
        "tacticsName": name,
        "tacticsType": 21,
        "customParam": sql,
        "monitorFrequency": monitor_frequency,
        "monitorType": monitor_type,
        "triggerType": "其他",
        "patchUpSize": 0,
    }


def make_speed_qc(name: str, sql: str) -> dict:
    """速度 QC（tacticsType=20，按小时监控）。SQL 中可用 ${surplus_seeds}。"""
    return {
        "tacticsName": name,
        "tacticsType": 20,
        "customParam": sql,
        "monitorFrequency": 1,
        "monitorType": "H",
        "triggerType": None,
        "patchUpSize": 0,
    }
