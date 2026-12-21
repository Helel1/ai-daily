# 采集平台 QC 配置流程

最后核验：2026-12-04（2026-12-03 Reqable 抓包还原；2026-12-04 首次真实上传 8 个分组 11 条 QC，登录、验证、提交、回读全链路实测）

## 当前信息

平台页面：`http://<平台host>/micro/acquisition/operations/dispatch` → 调度列表 → 种子组业务设置 → QC 策略。
接口统一前缀 `http://<平台host>/sandalwood/`，鉴权头：

```
X-Access-Token: <登录后拿到，见下节>
tenant-id: 0
Content-Type: application/json
```

### 登录拿 token（脚本方式，已实测）

不要手从浏览器复制 token，直接走登录接口，每批上传前重新登一次：

1. `GET /sys/getEncryptedString` → 返回 `result.key` / `result.iv`（实测固定，但每次仍重新取）
2. 密码 AES-CBC / ZeroPadding / Base64 加密（`pycryptodome`，16 字节 key，不足补 `\x00`）
3. `POST /sys/login` body `{"username": "<完整邮箱>", "password": <加密后>, "code": "123456"}`
   - **账号用户名是完整邮箱**，不是工号短名
   - **邮箱验证码是假的**，`code` 任意值即可，不要点「发送邮箱验证码」
4. `result.token` 即 `X-Access-Token`。JWT 里的 `exp` 看着只有约 1 分钟，服务端不严格校验，10 分钟内可用；脚本每次运行重新登录规避

账号密码放服务器 `.env`（权限 600），不写进脚本、不写进文档。加载方式 `set -a && . ./.env && set +a`（cron 不读 `.bashrc`）。

加密函数（标准库 + pycryptodome）：

```python
from Crypto.Cipher import AES
import base64

def aes_encrypt_zero_padding(plain: str, key: str, iv: str) -> str:
    key_b = key.encode().ljust(16, b"\x00")[:16]
    iv_b = iv.encode().ljust(16, b"\x00")[:16]
    data = plain.encode().ljust((len(plain.encode()) // 16 + 1) * 16, b"\x00")
    return base64.b64encode(AES.new(key_b, AES.MODE_CBC, iv_b).encrypt(data)).decode()
```

`tenant-id` 实测 0 和 1 都能查到同一批种子组，用 0。

### 四步流程

| 步 | 做什么 | 接口 | 抓包 | 关键点 |
| --- | --- | --- | --- | --- |
| 1 | 查配置 | `GET project/model/version/getSeedTactic?seedId=<seedId>&_t=<毫秒>` | #34 | 一次返回该 seedId 全部 QC，无分页；`_t` 只是防缓存 |
| 2 | 写 QC | 本地构造 `tactics` 条目 | — | SQL 必须查出 `isPass` 列（1 通过 / 0 不通过） |
| 3 | 验证 | `POST verify/sql` body `{"qcSql": "..."}` | #35–#37、#54 | 只校验语法，不执行、不回显结果；失败时 `success:false` |
| 4 | 上传 | `POST project/model/version/batchEditSeedTactic` | #55、#61 | **全量覆盖**：提交的 `tactics` 就是最终列表 |

页面点「验证」才发步骤 3，查配置时不会自动验证。

### 查配置响应（步骤 1）

`result` 就是上传时的 `seedTacticDTOs` 本体：

```json
{"seedId":"1952210140188315650","seedName":"【JD】日度sku拓展","theme":"ecommerce",
 "datasourceName":"JD","frequency":"weekly",
 "tactics":[
   {"id":"2127304648397537282","tacticsName":"数据量QC","tacticsType":21,
    "monitorFrequency":0,"monitorType":"0","triggerType":"其他","patchUpSize":0,
    "customParam":"SELECT ...","createBy":"...","createTime":"...","delFlag":0},
   {"id":"...","tacticsName":"速度QC","tacticsType":20,"monitorFrequency":1,"monitorType":"H",...}
 ]}
```

### 上传请求体（步骤 4）

```json
{"seedGroupCodes":["1952210140188315650"],
 "seedTacticDTOs":{"seedId":"1952210140188315650","seedName":"【JD】日度sku拓展","theme":"ecommerce",
   "tactics":[{"tacticsName":"数据量QC","tacticsType":21,"customParam":"SELECT ...",
               "monitorFrequency":0,"monitorType":"0","triggerType":"其他","patchUpSize":0}]}}
```

前端提交时**不带 `id`**，平台按 `tacticsName` 重建。

### tactics 字段

| 字段 | 说明 |
| --- | --- |
| `tacticsName` | 唯一键，同名覆盖 |
| `tacticsType` | `21` 普通 SQL QC；`20` 速度 QC |
| `customParam` | QC SQL 正文 |
| `monitorFrequency` + `monitorType` | 普通 QC 为 `0`/`"0"`；速度 QC 为 `1`/`"H"`（每小时） |
| `triggerType` | 普通 QC 填 `"其他"`，速度 QC 为 `null` |
| `patchUpSize` | 补爬比例，默认 `0` |

### SQL 占位符（平台运行时替换，脚本里原样保留）

| 占位符 | 含义 |
| --- | --- |
| `${batch_id}` | 批次日期，如 `2026-12-03` |
| `${seed_group_code}` | 种子组 code，即 `seedId` |
| `${surplus_seeds}` | 剩余种子数，仅速度 QC |

常用 QC 表：`web_scraping.webscraping_ecommerce_jd_spu_info_daily`、`web_scraping.webscraping_ecommerce_jd_sku_expend_standard_qc`、`webscraping_seed.ecommerce_jd_base_seed_fdc`。

## 已验证的经验（2026-12-04 首次真实上传 8 个分组 11 条 QC）

- **上传是全量覆盖**：抓包 #55 新增「常规QC_1」提交 4 条，#61 再提交又回到 3 条，中间没有删除接口。脚本上传前必须先查再合并，否则会丢掉已有 QC。
- **全量覆盖的副作用**：提交后该分组**所有** QC 的 `id` 重建，旧 id 直接消失（不是 `del_flag=1`），`create_by` / `create_time` 变成提交人和提交时间。SQL 内容不变，不影响运行；但追溯「谁什么时候建的这条 QC」会丢，介意的话提交前先 `get_seed_tactic` 把 id 记下来。
- **要删一条 QC 也只能靠全量覆盖**：提交时不带它即可。
- **同名替换、异名追加**：合并按 `tacticsName`，想追加一条「修正版」就换个名字；想替换就同名。
- **`verify/sql` 只做语法校验**，不执行、不回显结果。实测 Doris 特殊语法都能过：`LATERAL VIEW explode_split`、`get_json_string`、窗口函数、`CAST(... AS DOUBLE)`、中文列名。
- **中文列名平台能正常记录**：`acq_seed_qc_status.qc_result_info` 里形如 `{isPass=1,Count=3021124,种子总数=144230}`。
- `getSeedTactic` 按 seedId 单查，抓包中没有「一次查所有种子组 QC」的接口；要遍历需先拿 seedId 列表（`GET seed/ReportSgInterfaceSource/listBySeedId`、`POST seed/spiderSeedGroup/listParent`），或直接从 SaaS 库 `acq_schedule_seed_r` 按项目反查。
- **提交后一定要回读**：`get_seed_tactic` 再查一次，比对条数和名字；再用 SaaS 库 `acq_auto_platforma_module_tactics WHERE module_id=<seedId> AND del_flag=0` 独立核对 SQL 长度。
- 同一分组有多条要加时合并成**一次提交**，不要分多次。

## 脚本

[`acquisition/qc_uploader.py`](qc_uploader.py)，仅标准库。登录部分复用服务器上已有的登录卖（`getEncryptedString` → AES → `sys/login`），不重复实现。

```python
from qc_uploader import QcUploader, make_sql_qc, make_speed_qc

QcUploader(token, tenant_id="0").upload_qc(
    "<seed_group_code>",
    [make_sql_qc("数据量QC", "SELECT ... 1 AS isPass ...")],
    dry_run=True,   # 先只查 + 验证，不提交
)
```

| 函数 | 对应步 |
| --- | --- |
| `get_seed_tactic(seed_id)` | 1 |
| `make_sql_qc()` / `make_speed_qc()` | 2 |
| `verify_sql(sql)` | 3 |
| `batch_edit_seed_tactic([seed_id], dto)` | 4 |
| `upload_qc(seed_id, tactics, verify=True, dry_run=False)` | 1→3→4 |

`upload_qc` 行为：同名替换、异名追加、平台未提及的旧 QC 保留；提交前剥掉 `id`。

批量上传（多条 / 多分组）另写一个驱动脚本，结构：

```python
# PLAN: [(标签, seed_group_code, 分组名, tacticsName, SQL), ...]
by_seed = OrderedDict()
for tag, seed, gname, name, sql in PLAN:
    by_seed.setdefault((seed, gname), []).append((tag, name, sql))

for (seed, gname), items in by_seed.items():
    before = up.get_seed_tactic(seed)
    before_names = [t["tacticsName"] for t in before["tactics"]]
    dto = up.upload_qc(seed, [make_sql_qc(n, s) for _, n, s in items], dry_run=not commit)
    after_names = [t["tacticsName"] for t in dto["tactics"]]
    assert not [n for n in before_names if n not in after_names], "合并后丢了旧 QC"
    if commit:
        rb = up.get_seed_tactic(seed)
        assert sorted(t["tacticsName"] for t in rb["tactics"]) == sorted(after_names)
```

默认 dry-run，`--commit` 才提交；每条提交后自动回读比对。

## 待确认

- Token 失效时的状态码（预期 401/403，未实测；脚本每次运行都重新登录，规避该问题）。
- `verify/sql` 对错误 SQL 的实际返回格式。
- 平台是否有单独的删除 QC 接口（抓包未出现，目前只能通过全量覆盖去掉）。

## 来源与相关记录

- 2026-12-03 Reqable 抓包，记录 #34（查）、#35–#37/#54（验证）、#55/#61（上传）。
- 2026-12-04 首次真实上传：8 个分组、11 条 QC，流程 dry-run → commit → 回读 → SaaS 库独立核对。
- QC 表属 Doris `web_scraping` / `webscraping_seed` 库。
- 检查侧（读现有 QC → 按规则检 → 写修复文档）见 [QC 体检与补全流程](QC体检与补全流程.md)。
