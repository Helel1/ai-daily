"""QC-1 spu总销 种子完整性QC —— 读现有 → 合并 → 验证 → 提交（默认 dry-run）。
用法：
  .venv/bin/python qc_upload_01.py            # dry-run，只查+验证+打印
  .venv/bin/python qc_upload_01.py --commit   # 真正提交
"""
import os
import sys

sys.path.insert(0, os.path.expanduser("~/project_e_alerts"))
from project_e_alerts import ProjectE  # noqa: E402
from qc_uploader import QcUploader, make_sql_qc  # noqa: E402

SEED = "2089621615076130817"
NAME = "种子完整性QC-和结果表作对比"
SQL = """SELECT
    CASE
        WHEN t3.seeds_total = 0 THEN 0
        WHEN t3.no_result / CAST(t3.seeds_total AS DOUBLE) > 0.2 THEN 0
        ELSE 1
    END AS isPass,
    CASE WHEN t3.seeds_total = 0 THEN NULL ELSE t3.no_result / CAST(t3.seeds_total AS DOUBLE) END AS miss_rate,
    t3.seeds_total AS 种子总数,
    t3.no_request AS 未发请求数,
    t3.no_result AS 无结果数,
    t3.data_total AS 有结果数
FROM (
    SELECT
        COUNT(DISTINCT s.sku_id) AS seeds_total,
        COUNT(DISTINCT CASE WHEN q.seed_id IS NULL THEN s.sku_id END) AS no_request,
        COUNT(DISTINCT CASE WHEN r.seed_sku_id IS NULL THEN s.sku_id END) AS no_result,
        COUNT(DISTINCT r.seed_sku_id) AS data_total
    FROM (
        SELECT DISTINCT sku_id FROM webscraping_seed.ecommerce_jd_base_seed_fdc
        WHERE batch_id = '${batch_id}' AND seed_group_code = '${seed_group_code}'
    ) s
    LEFT JOIN (
        SELECT DISTINCT seed_id FROM web_scraping.webscraping_ecommerce_jd_sku_sales_standard_qc
        WHERE p_tech_date = '${batch_id}' AND seed_group_code = '${seed_group_code}'
    ) q ON s.sku_id = q.seed_id
    LEFT JOIN (
        SELECT DISTINCT CAST(seed_sku_id AS VARCHAR) AS seed_sku_id FROM web_scraping.webscraping_ecommerce_jd_sales_weekly
        WHERE p_tech_date = '${batch_id}' AND seed_group_code = '${seed_group_code}'
    ) r ON s.sku_id = r.seed_sku_id
) t3"""

auth = ProjectE()
auth.login(os.environ["QC_PLATFORM_USER"], os.environ["QC_PLATFORM_PASS"])
up = QcUploader(auth.token, tenant_id="0")

commit = "--commit" in sys.argv
before = up.get_seed_tactic(SEED)
print(f"[before] {len(before['tactics'])} 条:", ", ".join(t["tacticsName"] for t in before["tactics"]))

dto = up.upload_qc(SEED, [make_sql_qc(NAME, SQL)], verify=True, dry_run=not commit)

names = [t["tacticsName"] for t in dto["tactics"]]
old_names = [t["tacticsName"] for t in before["tactics"]]
lost = [n for n in old_names if n not in names]
assert not lost, f"合并后丢了旧 QC: {lost}"
print(f"[after ] 将有 {len(names)} 条:", ", ".join(names))

if commit:
    after = up.get_seed_tactic(SEED)
    print(f"[verify-readback] 平台现在 {len(after['tactics'])} 条:")
    for t in after["tactics"]:
        print(f"  - {t['tacticsName']} | type={t['tacticsType']} | id={t.get('id')} | {t.get('monitorType')}/{t.get('monitorFrequency')} | trigger={t.get('triggerType')}")
