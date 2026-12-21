# emag 国内采集平台种子分组字段修改方案

最后核验：2026-12-16（基于本地工作区代码静态分析；未修改平台配置、未写数据库、未提交 git）

## 最终执行规则（2026-12-16 修订，覆盖下文旧建议）

1. **已经配置了的种子分组不再改动**：`acq_seed_field` 非空的分组保持现状，不新增、不删除、不改别名。
2. **待命种子池不配置 `batch_id`**：`standby_seed=1` 的分组不在平台字段配置里加 `batch_id`，统一放到代码中处理。

| 种子分组 | seedId | standby_seed | 当前配置 | 最终动作 |
| --- | --- | --- | --- | --- |
| 【Emag】品类信息模块 | `1965213763063189506` | 1 | 已配置 3 个字段 | **不修改** |
| 【Emag】品类列表模块 | `1965213936413773826` | 1 | 已配置 4 个字段 | **不修改** |
| 【Emag】评论模块 | `1965214114658242562` | 0 | 已配置 8 个字段 | **不修改** |

> 下文旧方案中“改 `site_id` 别名”“补 `batch_id`”等建议已废止，以本表为准。

## 结论

三个在线种子分组中，**品类信息模块的当前配置已够用**；**品类列表模块存在 2 个模板字段缺口，但缺口字段不在种子表 15 列里**，不能直接写进平台字段配置，需要先确认平台侧是否接受非表列字段；**评论模块当前 8 个字段可用，建议不动**。

| 种子分组 | 当前配置 | 建议字段数 | 变更量 | 是否有硬缺口 |
| --- | --- | --- | --- | --- |
| 【Emag】品类信息模块 `Emag_monthly` | 3 | 3（可选 +1） | 改别名 1；`batch_id` 可选 | 无 |
| 【Emag】品类列表模块 `Emag_weekly` | 4 | 4~6 | 改别名 1；`batch_id` 可选；`offset`/`new_category_son_url` 待确认 | **有 2 处（都不在种子表列里）** |
| 【Emag】评论模块 `Emag_weekly` | 8 | 8 | 无 | 无（`offset` 由 init mapping + 翻页自给） |

最需要决策的一点：`spiders/category/list.py` 的 `download.params` 里有 `'{offset}'` 和 `'{new_category_son_url}'` 两处模板（`list.py:86,100`），而平台种子表 `ecommerce_emag_base_seed_fdc` 的 15 列**都不包含这两个名字**（见 `briefs/emag.json` 的 `table_columns`，完整列表见本文“种子表列”小节）。因此：

- 若平台只允许表内列 → 字段配置解决不了，只能走 seeds 注入或改代码；
- 若平台允许非表列 fieldName（类似 `prompt` 里提到的常量别名模式）→ 才能按第 2 节的清单提交。

---

## 仓库核对

| 项目 | 值 |
| --- | --- |
| 本地仓库 | `D:/projects/emag` |
| 本地 origin | `https://1.14.197.109/webscraping/ecommerce/emag.git` |
| 平台 git_url | `https://10.0.0.184/webscraping/ecommerce/emag.git` |
| remote 核对结论 | **仅主机不同、仓库路径一致**（`/webscraping/ecommerce/emag.git`），视为同一仓库的不同访问入口，不构成阻塞 |
| 分支 | `master`，跟踪 `origin/master`（`git status -sb` 显示 `## master...origin/master`，无 ahead/behind 标记） |
| HEAD | `123480a17452d147ce4ce05d5a4676ea63792ea6` `feat(captcha): 新增本地 CLIP 验证码识别工具并切换爬虫指纹策略` |
| working tree | 有未提交修改；暂存区为空（`git diff --cached` 无输出） |

未提交修改（分析一律以当前工作区为准）：

| 文件 | 状态 | 与本方案的关系 |
| --- | --- | --- |
| `spiders/category/list.py` | 已修改未提交，+45 行 | 新增 `activate_ip` / `ensure_ip_activated` 并挂到 `before_request`；**未触碰任何 seeds 字段读取**，不影响字段清单 |
| `requirements.txt` | 标记 M，但 `git diff` 为空 | 行尾（LF/CRLF）差异，非内容变更 |
| `.idea/`、`artifacts/`、`docs/`、`tests/`、`emag运维文档.md`、`utils/1.html`、`utils/clash*.py`、`utils/comment_test.py`、`utils/emag_*.py` 等 | 未跟踪 | 与种子字段无关 |

未提交 diff 摘录（`spiders/category/list.py`，完整 76 行）：

```diff
+import threading
+import time
+from loguru import logger
+
+# 出口 IP 激活：过完 AWS WAF 验证码后该 IP 会被放行一段时间，不需要 cookie
+IP_ACTIVATE_INTERVAL = 1800  # 30 分钟
+...
@@ before_request
                     {
                         "func": self.set_go_fingerprint,
                     },
+                    {
+                        "func": self.ensure_ip_activated,
+                    },
@@
+    def ensure_ip_activated(self, request):
+        """距上次激活超过 30 分钟时，后台跑一轮验证码激活出口 IP。"""
+        ...
+        proxies = request.proxies or {}
```

`request.proxies` 是 `Request` 属性，不是 seeds 读取；新增逻辑不新增任何种子字段依赖。

### 种子表列（`ecommerce_emag_base_seed_fdc`，15 列，来自 `briefs/emag.json`）

```text
batch_id, gen_uuid, seed_group_code, category_son_url, ct,
category_son_id, category_son_name, site_id, spu_id, item_id,
sku_url, rule, comment_time, modify_at, host_ip
```

**没有** `offset`，**没有** `new_category_son_url`，**没有** `page`，**没有** `site`（只有 `site_id`）。后续带“是否在表内”的标注都以这一行为准。

### 三个分组共用的框架级依赖

| 依赖 | 位置 | 需要什么 |
| --- | --- | --- |
| `site_id` 模板渲染 | `info.py:28,50,52,115`；`list.py:57,140`；`detail.py:40,99` | 种子字段 `site_id` |
| `{category_son_url}` 渲染 | `list.py:141`（parse mapping） | 种子字段 `category_son_url` |
| `{sku_url}` / `{spu_id}` 渲染 + 直读 | `detail.py:40,101,231` | 种子字段 `sku_url`、`spu_id` |
| `AUTO_TOPIC=True` 依赖 `seed_group_code` | `depends/packages/storage.py:193-194`；`depends/packages/public.py:230` | 种子字段 `seed_group_code`，否则 topic 变 `es_webscraping_sgc_None_prod` |
| `site` 指纹分流 | `templates/v1.py:163-169` | 读 `request.seeds.get("site") == "ro"`；表里只有 `site_id` |
| `$config` 选择配置段 | `lego/core/spider/deploy.py:216-232`、`:292` | 见“常量别名模式”说明 |
| `batch_id` 注入 | `depends/templates/v1.py:470-478` `put_batch_id` | 挂在 `before_put_seeds` / `before_save_status`，自动 `setdefault` |

**`$config` 常量别名模式**：`info.py:21` 的 `init.mapping` 写死 `'$config': {'default': 0}`，`list.py:49-51` 写死 `page/offset`，`detail.py:32` 写死 `offset`。这些是 `seeds_group` 引擎的 init mapping，发生在种子进入队列之前，与平台字段配置是两条链路。种子表里没有 `$config`/`0` 这类列，所以本方案**不为 `$config` 增配字段**；只在待确认里记录。

---

## 范围汇总表

| # | 种子分组 / seedId | seed_code | 调度 | spider 代码 | 当前字段 | 建议字段 | 变更 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 【Emag】品类信息模块 `1965213763063189506` | `Emag_monthly` | 1（启用） | `spiders/category/info.py` `Info` | `ct`, `seed_group_code`, `site_id` | `ct`, `seed_group_code`, `site_id`（alias `site`），可选 `batch_id` | 改别名 1；新增 0~1 |
| 2 | 【Emag】品类列表模块 `1965213936413773826` | `Emag_weekly` | 1（启用） | `spiders/category/list.py` `List` | `category_son_url`, `ct`, `seed_group_code`, `site_id` | 当前 4 个 + `site_id` alias `site` + 可选 `batch_id`；`offset`/`new_category_son_url` 由于不在表列里，**待确认后才能加** | 改别名 1；新增 0~1（可选）；待确认 2 |
| 3 | 【Emag】评论模块 `1965214114658242562` | `Emag_weekly` | 0（停用） | `spiders/comment/detail.py` `Detail` | `site_id`, `ct`, `seed_group_code`, `sku_url`, `spu_id`, `rule`, `batch_id`, `comment_time` | 同当前 8 个 | 无 |

> `spiders/sku/detail.py` 也继承同一基类，但不在 3 个在线分组内，且走 `init.engine=doris`（`sku/detail.py:20-34`）而非 `seeds_group`，不参与本方案。

---

## 1. 【Emag】品类信息模块 `Emag_monthly`（seedId `1965213763063189506`）

### 当前平台配置

```json
[
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "site_id", "fieldAliasName": ""}
]
```

### 代码依赖定位

spider：`spiders/category/info.py` 的 `Info` 类（`info.py:9-12`，`BATCH_ID_ALIAS = "monthly"`、`AUTO_TOPIC = True`）。

| 种子字段 / 概念 | 代码位置 | 关键片段 | 是否已配置 |
| --- | --- | --- | --- |
| `site_id` | `info.py:28` | `"url": "https://www.emag.{site_id}/"` | 有 |
| `site_id` | `info.py:50` | `'origin': 'https://www.emag.{site_id}'` | 有 |
| `site_id` | `info.py:52` | `'referer': 'https://www.emag.{site_id}/'` | 有 |
| `site_id` | `info.py:115` | `'site_id': {'default': "{site_id}"}`（parse mapping） | 有 |
| `$config` | `info.py:21,144,147,154,156` | `'$config': {'default': 0}`；`request.seeds['$config'] == 1` | init mapping 提供；表内无对应列 |
| `seed_group_code` | `depends/packages/public.py:230` | `items.request['seed_group_code']` | 有 |
| `site`（指纹分流） | `templates/v1.py:164` | `request.seeds.get("site") == "ro"` | **无独立 `site` 列，只能别名** |
| `batch_id` | `info.py:20,127` | `'batch_id': {'default': self.batch_id}`；`row_keys` 含 `batch_id` | 无（init mapping 提供） |

**未发现的读取**：`info.py` 的 `download`（`info.py:25-68`）只有 `url`/`headers`/`params`，无 `body`/`json`；`params` 只有字面量 `'source_id': '7'`。`parse`（`info.py:69-118`）只有 `rules` 和 `mapping`，无 `factory`。`events`（`info.py:133-164`）只有 `before_request`（`self.set_go_fingerprint`，不读 seeds）和 `after_request`（`lego.scripts.is_success` + 内联脚本），不读其它 seeds。无 `before_pipline`/`after_pipline`。`info.py:114` 的 `category_son_url` factory 是输出处理，不读种子。

**注意 `site` 的实际影响**：`info.py:136` 的 `before_request` 直接挂 `self.set_go_fingerprint`，**不是** `self.set_fingerprint`。所以本分组不会走 `templates/v1.py:164` 的 `site` 判断，`site` 别名对本分组当前运行没有影响。它只在列表/评论分组将来改用统一 `set_fingerprint` 入口时才有意义。

### 建议字段 JSON 数组（可直接用于 `batchEditSeedField` 的 `fields`）

```json
[
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "site_id", "fieldAliasName": "site"},
  {"fieldName": "batch_id", "fieldAliasName": ""}
]
```

### 逐项动作

| fieldName | fieldAliasName | 动作 | 原因与依据 |
| --- | --- | --- | --- |
| `ct` | `""` | 保留 | 表列存在；平台通用时间字段（bigint），spider 不读，保持现状 |
| `seed_group_code` | `""` | 保留 | `AUTO_TOPIC = True`（`info.py:12`）+ `add_seed_group_code_2_items`（`depends/packages/public.py:230`）需要；不能删 |
| `site_id` | `""` → `"site"` | **修改别名** | `templates/v1.py:164` 读 `request.seeds.get("site")`。表内无 `site` 列，别名 `site` 顶替。**当前本分组不走该分支（`info.py:136` 挂 `set_go_fingerprint`），所以此改动是防御性/一致性，不是硬需求**。若平台拒绝非表列别名，则放弃该别名，建议改为代码侧兼容：`site = request.seeds.get("site") or request.seeds.get("site_id")` |
| `batch_id` | `""` | 新增（可选） | `info.py:20` init mapping 已有兜底、`put_batch_id`（`depends/templates/v1.py:470-478`）也会写。`info.py:127` `row_keys` 需要。补字段让 seeds 在工作进程阶段也带 `batch_id`，属加固而非硬缺口 |

### 已核对但**不加**的字段

`gen_uuid`（平台 uuid）、`host_ip`、`modify_at`（平台维护列，spider 不读）；`category_son_id`/`category_son_name`/`item_id`/`sku_url`/`spu_id`/`rule`/`comment_time`（其它分组用，本分组不读）；`category_son_url`（本分组只在输出侧构造，`info.py:114` factory，不从种子读）。

---

## 2. 【Emag】品类列表模块 `Emag_weekly`（seedId `1965213936413773826`）

### 当前平台配置

```json
[
  {"fieldName": "category_son_url", "fieldAliasName": ""},
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "site_id", "fieldAliasName": ""}
]
```

### 代码依赖定位

spider：`spiders/category/list.py` 的 `List` 类（`list.py:39-40`，`AUTO_TOPIC = True`）。

| 种子字段 / 概念 | 代码位置 | 关键片段 | 是否已配置 | 是否表内列 |
| --- | --- | --- | --- | --- |
| `site_id` | `list.py:57` | `"url": "https://www.emag.{site_id}/search-by-url"` | 有 | 是 |
| `site_id` | `list.py:140` | `"site_id": {"default": "{site_id}"}`（parse mapping） | 有 | 是 |
| `site_id` | `list.py:317` | `"site_id": seed.get("site_id"),`（QC 写入） | 有 | 是 |
| `category_son_url` | `list.py:141` | `"cat_seed": {"default": "{category_son_url}"}`（parse mapping） | 有 | 是 |
| `category_son_url` | `list.py:269,316` | `url = i.get("category_son_url")`；`"seed_id": remove_url_domains(seed.get("category_son_url"))` | 有 | 是 |
| `seed_group_code` | `list.py:318`、`storage.py:193-194` | QC 字段、自动 topic | 有 | 是 |
| `batch_id` | `list.py:50,149,319` | `'batch_id': {'default': self.batch_id}`；`row_keys`；QC `batch_id` | 无 | 是 |
| `offset` | `list.py:86` | `'page[offset]': '{offset}',`（**download params 模板**） | **无** | **否** |
| `offset` | `list.py:51,220` | `"offset": {"default": 0}`（init mapping）；翻页写入 `"offset":next_offset` | 无 | 否 |
| `new_category_son_url` | `list.py:100` | `'url': 'https://www.emag.{new_category_son_url}',`（**download params 模板**） | **无** | **否** |
| `new_category_son_url` | `list.py:276,220` | `update_url` 写 `i["new_category_son_url"] = new_url`；翻页写 `"new_category_son_url": next_page_url` | 无 | 否 |
| `page` | `list.py:49,215,218,305` | init mapping `"page": {"default": 1}`；`next_page != response.request.seeds.get('page')`；`__key__: 'page'`；QC `current_page` | 无（init mapping 提供） | 否 |
| `site`（指纹分流） | `templates/v1.py:164` | `request.seeds.get("site") == "ro"` | 无独立列，只能别名 | 否 |
| `$config` | — | 只有 1 套 download/parse，缺省 0 即可 | 无需 | 否 |

**`download` 段（`list.py:55-103`）**：GET `/search-by-url`，`headers` 全部字面量；`params` 里只有 `'page[offset]': '{offset}'`（`list.py:86`）和 `'url': 'https://www.emag.{new_category_son_url}'`（`list.py:100`）两处 `{field}` 模板；无 `body`/`json`；无 `factory`、无 `fmt`、无 `int::`/`eval::`。

**`parse` 段（`list.py:105-143`）**：`json` 引擎，`rules`（`list.py:108-137`）无 `{field}`；`mapping`（`list.py:138-142`）只有 `site_id` 和 `cat_seed` 两处模板。**注意**：`rules` 里的 `category1_id`/`category1_name`/`category2_id`/`category2_name`/`category3_*`/`item_id`/`sku_url`/`sku_id` 等是**业务输出字段**（对应表 `webscraping_ecommerce_emag_category_list_weekly`），不要混为种子字段。

**`events` 段（`list.py:155-233`）**：
- `before_put_seeds` → `self.update_url`（`list.py:156-160`）读 `source["seeds"]` 里的 `category_son_url`，写 `new_category_son_url`（`list.py:265-278`）；
- `before_request` → `self.set_go_fingerprint` + 未提交新增的 `self.ensure_ip_activated`；
- `after_request` → `self.my_record`（读 `page`/`category_son_url`/`site_id`/`seed_group_code`，`list.py:280-328`）+ `is_success`；
- `before_pipline` → `self.handle_characteristics`（不读 seeds，`list.py:250-263`）；
- `after_pipline` → `lego.scripts.turn_page`（`list.py:202-231`），内联脚本读 `response.request.seeds.get('page')`（`list.py:215`），写 `__next__ = {**items.request.seeds, "page": next_page, "new_category_son_url": next_page_url, "offset": next_offset}`（`list.py:220`）。
- **未发现** `factory`/`fmt`/`int::`/`eval::`/`match` 之外的选择表达式；`__pre_scripts__` 里只有 `response.get(...)` 和 `items[...]`，不读 seeds 字段。

### 建议字段 JSON 数组

**保守版（只动表内列，平台必然接受）**：

```json
[
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "site_id", "fieldAliasName": "site"},
  {"fieldName": "category_son_url", "fieldAliasName": ""},
  {"fieldName": "batch_id", "fieldAliasName": ""}
]
```

**扩展版（需平台确认接受非表列名后）**：

```json
[
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "site_id", "fieldAliasName": "site"},
  {"fieldName": "category_son_url", "fieldAliasName": ""},
  {"fieldName": "batch_id", "fieldAliasName": ""},
  {"fieldName": "offset", "fieldAliasName": ""},
  {"fieldName": "new_category_son_url", "fieldAliasName": ""}
]
```

### 逐项动作

| fieldName | fieldAliasName | 动作 | 原因与依据 |
| --- | --- | --- | --- |
| `ct` | `""` | 保留 | 表内通用时间列 |
| `seed_group_code` | `""` | 保留 | 自动 topic（`depends/packages/storage.py:193-194`）、`list.py:318` QC |
| `site_id` | `""` → `"site"` | **修改别名** | `templates/v1.py:164`。**本分组 `before_request` 挂 `set_go_fingerprint`（`list.py:163`），也是直接走 go 指纹、不走 `set_fingerprint`**，所以该别名对本分组当前同样无运行影响，属防御性/一致性；若平台拒绝，改代码侧兜底即可（见待确认 1） |
| `category_son_url` | `""` | 保留 | `list.py:141` mapping 模板、`list.py:269` `update_url`、`list.py:316` QC |
| `batch_id` | `""` | 新增（可选） | `list.py:50` init mapping 兜底、`list.py:149` `row_keys`、`list.py:319` QC。**注意**：`batch_id` 若进平台配置，平台下发的行值会覆盖 init mapping 的 `self.batch_id`；`list.py:319` 的 QC 用的是 `self.batch_id` 而非 `seed.get("batch_id")`，所以两处必须一致，**建议确认后同步** |
| `offset` | `""` | **待确认，暂不提交** | 硬缺口（`list.py:86` `'page[offset]': '{offset}'`），但**不在种子表 15 列内**。现值来源：`list.py:51` init mapping（首轮 `0`）+ `list.py:220` 翻页写入。首轮能否拿到取决于 `seeds_group` 引擎里 init mapping 与表行合并的先后；若表行覆盖 init mapping 且该列为空，首轮 `page[offset]=` 会变成空串（`lego/packages/make_request.py:18-24` `errors='fill'`） |
| `new_category_son_url` | `""` | **待确认，暂不提交** | 硬缺口（`list.py:100` `'url': 'https://www.emag.{new_category_son_url}'`），**不在种子表 15 列内**。值由 `list.py:276` `update_url`（`before_put_seeds` 阶段把 `category_son_url` 末段前插 `/sort-reviewsdesc`）和 `list.py:220` 翻页写入。**即使字段配置加上了，若 `before_put_seeds` 阶段看不到 `new_category_son_url` 列的下发值，首轮仍是空串** |
| `page` | — | 不加 | `list.py:49` init mapping + `turn_page` 自己写；表内无该列 |
| `site` | — | 不加 | 用 `site_id` 的别名承载 |
| `category_son_id` / `category_son_name` / `item_id` / `spu_id` / `sku_url` / `rule` / `comment_time` / `gen_uuid` / `host_ip` / `modify_at` | — | 不加 | `list.py` 不读；`category_son_id`/`category_son_name` 是 `info.py` 结果列（`info.py:101-102`）；`item_id`/`sku_url` 是 `list.py` 自己的输出（`list.py:123,125`）；`rule`/`comment_time` 属评论分组；`gen_uuid`/`host_ip`/`modify_at` 是平台维护列 |

---

## 3. 【Emag】评论模块 `Emag_weekly`（seedId `1965214114658242562`，调度 `schedule_run_flag = 0`）

### 当前平台配置

```json
[
  {"fieldName": "site_id", "fieldAliasName": ""},
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "sku_url", "fieldAliasName": ""},
  {"fieldName": "spu_id", "fieldAliasName": ""},
  {"fieldName": "rule", "fieldAliasName": ""},
  {"fieldName": "batch_id", "fieldAliasName": ""},
  {"fieldName": "comment_time", "fieldAliasName": ""}
]
```

### 代码依赖定位

spider：`spiders/comment/detail.py` 的 `Detail` 类（`detail.py:16-19`，`AUTO_TOPIC = True`）。

| 种子字段 | 代码位置 | 关键片段 | 是否已配置 |
| --- | --- | --- | --- |
| `site_id` | `detail.py:40` | `"url": "https://www.emag.{site_id}/product-feedback{sku_url}reviews/list"` | 有 |
| `site_id` | `detail.py:99` | `"site_id": {"default": "{site_id}"},`（parse mapping） | 有 |
| `site_id` | `detail.py:220` | `"country": seed.get("site_id"),` | 有 |
| `sku_url` | `detail.py:40` | 同上 URL 模板 | 有 |
| `spu_id` | `detail.py:101` | `"request_id": {"default": "{spu_id}"},`（parse mapping） | 有 |
| `spu_id` | `detail.py:231` | `"seed_id": seed.get("spu_id"),`（QC） | 有 |
| `rule` | `detail.py:137` | `rule = seeds.get('rule', 2)` | 有 |
| `batch_id` | `detail.py:114` | `row_keys` 含 `batch_id` | 有 |
| `batch_id` | `detail.py:230` | `"batch_id": seed.get("batch_id"),`（QC） | 有 |
| `seed_group_code` | `detail.py:100` | `"seed_group_code": {"default": "{seed_group_code}"},`（parse mapping） | 有 |
| `seed_group_code` | `detail.py:232`、`storage.py:193-194` | QC 字段、自动 topic | 有 |
| `offset` | `detail.py:47` | `"page[offset]": "{offset}",`（download params 模板） | 无（init mapping + 翻页自给，且**不在表内**） |
| `offset` | `detail.py:32,139,141,150,218` | `"offset": {"default": 0}`；`seeds.get('offset', 0)`；翻页写 `'offset': ... + 10`；QC `current_page` | 无 |
| `site`（指纹分流） | `templates/v1.py:164` | `request.seeds.get("site") == "ro"` | 无独立列；**本分组 `before_request` 为空数组（`detail.py:121-122`），不经过 `set_fingerprint`** |
| `comment_time` | 全仓库 grep 无读取 | — | 有配置 |
| `ct` | spider 无读取 | 平台通用列 | 有配置 |

`download`（`detail.py:38-70`）：GET `https://www.emag.{site_id}/product-feedback{sku_url}reviews/list`，`params` 含 `'{offset}'`，`headers` 全字面量（有一条注释掉的 cookie），无 `body`/`json`。

`parse`（`detail.py:71-104`）：`rules` 无 `{field}`；`mapping`（`detail.py:98-103`）有 `{site_id}`、`{seed_group_code}`、`{spu_id}` 三处，`batch_id` 那行被注释（`detail.py:102`）。

`events`（`detail.py:120-181`）：`before_request` 空；`before_retry` → `handle_retry`；`before_pipline` → `turn_page`，内联脚本读 `rule`（`detail.py:137`）、`offset`（`detail.py:139,141,144`）、写 `__next__ = {**items.request.seeds, 'offset': items.request.seeds.get('offset', 0) + 10}`（`detail.py:150`）；`after_request` → `my_record`（读 `offset`/`site_id`/`batch_id`/`spu_id`/`seed_group_code`，`detail.py:184-238`）+ `is_success`（`detail.py:161-179`，不读 seeds）。无 `after_pipline`，无 `factory`。

`pipline`（`detail.py:107-118`）：`eskafka`，`topic` 硬编码 `"es_" + "webscraping_ecommerce_emag_comment_info_weekly"`，`row_keys` 含 `batch_id`。

### 建议字段 JSON 数组

**保持不变**：

```json
[
  {"fieldName": "site_id", "fieldAliasName": ""},
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "sku_url", "fieldAliasName": ""},
  {"fieldName": "spu_id", "fieldAliasName": ""},
  {"fieldName": "rule", "fieldAliasName": ""},
  {"fieldName": "batch_id", "fieldAliasName": ""},
  {"fieldName": "comment_time", "fieldAliasName": ""}
]
```

### 逐项动作

| fieldName | 动作 | 原因 |
| --- | --- | --- |
| `site_id` | 保留 | `detail.py:40,99,220` |
| `ct` | 保留 | 平台通用时间列，spider 不读，保持现状 |
| `seed_group_code` | 保留 | `detail.py:100,232`、自动 topic |
| `sku_url` | 保留 | `detail.py:40` URL 模板 |
| `spu_id` | 保留 | `detail.py:101` mapping、`detail.py:231` QC |
| `rule` | 保留 | `detail.py:137` 翻页策略开关（0 全爬 / 1 近 100 条 / 2 只一页） |
| `batch_id` | 保留 | `detail.py:114,230` `row_keys` + QC |
| `comment_time` | 保留（待确认） | 表内列存在，全仓库无读取；可能是平台种子清洗列或历史残留。**不盲删** |
| `offset` | 不加 | 硬依赖但不在表内；`detail.py:32` init mapping 给 `0`、`detail.py:150` 翻页写。若需首轮稳定可参考第 2 节 `offset` 的待确认结论 |
| `site` | 不加 | 本分组 `before_request` 为空，不经过 `set_fingerprint`。若以后加进去，再按分组 1/2 的 `site` 别名或代码兜底处理 |

---

## 待确认事项（按优先级）

1. **`offset` 和 `new_category_son_url` 能不能写进 `batchEditSeedField`（最高优先级）**
   - 依据：`ecommerce_emag_base_seed_fdc` 15 列里没有这两个名字（`briefs/emag.json` `table_columns`），但 `list.py:86,100` 的 `download.params` 用 `{offset}` 和 `{new_category_son_url}` 直接渲染。
   - 影响：如果不允许，列表分组 `page[offset]` 与 `url` 参数只能靠 init mapping（`list.py:51`）与 `before_put_seeds`→`update_url`（`list.py:265-278`）/翻页（`list.py:220`）注入，**字段配置解决不了**，本方案对分组 2 的字段动作退化为“改 `site_id` 别名 + 可选 `batch_id`”。
   - 操作：先在一个分组做单变量试探（只加一个 `offset`），`batchEditSeedField` 后立刻 `getSeedFields` 回读，看平台是拒绝（业务码非 200）还是静默丢弃、以及 `tableInfo` 是否要求 `fieldName` 必须来自 `fieldMetaList`。

2. **`site` 别名是否被平台接受，以及要不要真的加**
   - 依据：`templates/v1.py:164` `request.seeds.get("site") == "ro"`。三个分组当前都**没有**走 `set_fingerprint`：`info.py:136` 和 `list.py:163` 直接挂 `set_go_fingerprint`，`detail.py:121-122` 的 `before_request` 是空数组。所以别名目前**不影响运行**。
   - 如果平台允许非表列别名 → 统一加 `site_id` alias `site` 以备未来；如果不允许 → 改代码侧兜底：`site = request.seeds.get("site") or request.seeds.get("site_id")`。
   - 本方案在分组 1、2 的“保守版”里已把别名作为建议项，落地前请确认走哪条路。

3. **`batch_id` 进平台字段配置后与 `self.batch_id` 的一致性**
   - `list.py:319` QC 用 `self.batch_id`，`detail.py:230` QC 用 `seed.get("batch_id")`。`batch_id` 进平台配置后，平台下发值会覆盖 init mapping 的 `self.batch_id`。若种子表里的 `batch_id` 与调度 `self.batch_id` 不同步，可能出现 QC 字段与数据 `row_keys` 不一致。需要确认平台种子表 `batch_id` 是否与调度批次同源。

4. **`comment_time` 是否保留（评论分组）**
   - 表内列存在、平台已配置、`detail.py` 和整个仓库都不读。需确认是否为平台侧种子清洗/分片用途，再决定保留或移除。

5. **`rule` 的实际下发值**
   - `detail.py:137` 用 `seeds.get('rule', 2)`；字段配置只控制“是否带出该列”，不保证有值。若调度侧未写入，评论爬取会退化为“只爬一页”。**这是数据/调度配置问题，不是字段配置问题**，需在调度参数里核对。

6. **`batchEditSeedField` 是覆盖还是合并，删字段是否生效**
   - 见 `acquisition/国内采集平台种子分组字段配置流程.md`「待确认」一节：目前只验证过单分组新增 2 个字段可回读；多分组批量、别名非空、字段顺序、删除字段均未验证。本方案所有“新增/改别名”动作都必须在**单分组单变量 + `getSeedFields` 回读**确认后再推广。

7. **`$config` 常量别名模式**
   - `prompt` 示例里的 `fieldName "0" alias "$config"` 在 emag 的种子表 15 列里没有对应；`info.py:21` 的 `'$config': {'default': 0}` 已经由 init mapping 兜底，且 `list.py`/`detail.py` 只有 1 套 download/parse（`$config` 恒为 0）。**本方案不推荐任何 `$config` 平台别名**；如果其它项目（如 Roblox/Mercado）已确认平台支持这种常量别名模式，再回来单独评估是否给 emag 也加。

8. **`seeds_group` 引擎中“表行值与 init mapping”的合并顺序**
   - `list.py:51` 的 `offset` 和 `detail.py:32` 的 `offset`、`info.py:21` 的 `$config` 都是 init mapping 默认值。需要确认是“表行值覆盖 mapping 默认值”还是反过来；若是后者，`offset`/`$config` 即便不进平台字段配置也能工作，前一条缺口优先级可以降低。

---

## 附：核对方法与框架行为依据

- 未调用平台接口、未写数据库、未修改任何爬虫代码、未 commit/push；结论来自阅读工作区代码与 `briefs/emag.json`。
- 关键框架源码依据：
  - `D:/envs/lego_312/Lib/site-packages/lego/core/spider/deploy.py:205-232`：`make_request` 用 `seeds.get("$config", 0)` 选 `download` 段，调用 `make_request.config2request(config={k:v ...}, base=__env__['seeds'], render=__env__['__render__'])`。
  - `D:/envs/lego_312/Lib/site-packages/lego/packages/make_request.py:5-25`：`config2request` 用 `render_template(..., errors='fill', null="convert")`。
  - `D:/envs/lego_312/Lib/site-packages/lego/core/spider/deploy.py:407-415`：parse 的 `mapping` 用 `universal.render_template(setting['mapping'], __env__['response'].request.seeds, errors="fill", null="convert")`。
  - `D:/envs/lego_312/Lib/site-packages/lego/utils/universal.py:191-230`：`template.format(**base)`；`errors == 'fill'` 时 `base.setdefault(e.args[0], "")`，缺字段渲染成空字符串。
  - `D:/envs/lego_312/Lib/site-packages/depends/packages/storage.py:183-194`：`get_topic(_seed_group_code)` 在 `$AUTO_TOPIC` 为真时用 `seed_group_code` 拼 `es_webscraping_sgc_{_seed_group_code}_{env}`。
  - `D:/envs/lego_312/Lib/site-packages/depends/packages/public.py:223-242`：`add_seed_group_code_2_items` 从 `items.request['seed_group_code']` 取值并 `items.setdefault`。
  - `D:/envs/lego_312/Lib/site-packages/depends/templates/v1.py:470-478`：`put_batch_id` 在 `before_put_seeds` / `before_save_status` 给 seeds 打 `batch_id`。
- 平台字段配置流程与已验证边界见 `acquisition/国内采集平台种子分组字段配置流程.md`；本文新增的动作**均未在平台实测**。
