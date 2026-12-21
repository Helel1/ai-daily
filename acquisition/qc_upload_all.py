"""批量上传 QC-2 ~ QC-10。同一分组的 QC 合并成一次提交。
默认 dry-run；--commit 才提交。每条提交后回读校验旧 QC 一个不少。
"""
import os
import sys
from collections import OrderedDict

sys.path.insert(0, os.path.expanduser("~/project_e_alerts"))
from project_e_alerts import ProjectE  # noqa: E402
from qc_uploader import QcUploader, make_sql_qc  # noqa: E402
from qc_plan import PLAN  # noqa: E402

commit = "--commit" in sys.argv
only = [a for a in sys.argv[1:] if not a.startswith("--")]  # 可选：只跑指定标签

auth = ProjectE()
auth.login(os.environ["QC_PLATFORM_USER"], os.environ["QC_PLATFORM_PASS"])
up = QcUploader(auth.token, tenant_id="0")

# 按 seed 分组，保持顺序
by_seed = OrderedDict()
for tag, seed, gname, name, sql in PLAN:
    if only and tag not in only:
        continue
    by_seed.setdefault((seed, gname), []).append((tag, name, sql))

results = []
for (seed, gname), items in by_seed.items():
    print(f"\n{'=' * 70}\n[{gname}] {seed}  新增 {len(items)} 条: " + ", ".join(t for t, _, _ in items))
    before = up.get_seed_tactic(seed)
    before_names = [t["tacticsName"] for t in before["tactics"]]
    print(f"[before] {len(before_names)} 条: {', '.join(before_names)}")

    tactics = [make_sql_qc(name, sql) for _, name, sql in items]
    dto = up.upload_qc(seed, tactics, verify=True, dry_run=not commit)
    after_names = [t["tacticsName"] for t in dto["tactics"]]
    lost = [n for n in before_names if n not in after_names]
    if lost:
        print(f"!!! 合并后丢了旧 QC，跳过提交: {lost}")
        results.append((gname, seed, "ABORT-lost " + str(lost)))
        continue
    dup_new = [n for n in after_names if n not in before_names]
    print(f"[after ] {len(after_names)} 条: {', '.join(after_names)}")

    if commit:
        rb = up.get_seed_tactic(seed)
        rb_names = sorted(t["tacticsName"] for t in rb["tactics"])
        if rb_names != sorted(after_names):
            print(f"!!! 回读不一致: 平台={rb_names}")
            results.append((gname, seed, "MISMATCH"))
        else:
            new_rows = [t for t in rb["tactics"] if t["tacticsName"] in dup_new]
            print(f"[readback OK] {len(rb_names)} 条；新增: " + "; ".join(f"{t['tacticsName']}(type={t['tacticsType']},{t['monitorType']}/{t['monitorFrequency']},id={t.get('id')})" for t in new_rows))
            results.append((gname, seed, f"OK +{len(new_rows)}"))

print(f"\n{'=' * 70}\n汇总{'（已提交）' if commit else '（dry-run）'}:")
for g, s, r in results:
    print(f"  {r:12s} {g} {s}")
