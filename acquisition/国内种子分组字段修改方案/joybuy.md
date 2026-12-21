# joybuy 国内采集平台种子分组字段修改方案

最后核验：2026-12-16（基于本地工作区代码静态分析；未修改平台配置、未写数据库、未提交 git）

## 最终执行规则（2026-12-16 修订，覆盖下文旧建议）

1. **已经配置了的种子分组不再改动**：`acq_seed_field` 非空的分组保持现状，不新增、不删除、不改别名。
2. **待命种子池不配置 `batch_id`**：`standby_seed=1` 的分组不在平台字段配置里加 `batch_id`，统一放到代码中处理。

| 种子分组 | seedId | standby_seed | 当前配置 | 最终动作 |
| --- | --- | --- | --- | --- |
| 【JoyBuy】sku详情 | `2071876388193320962` | 0 | 已配置 5 个字段（本次补齐） | **已配置，后续不修改** |
| 【JoyBuy】分类列表 | `2053022655187587073` | 1 | 已配置 7 个字段 | **不修改** |
| 【JoyBuy】sku评论数 | `2127590617323683842` | 0 | 已配置 3 个字段（本次补齐） | **已配置，后续不修改**；`site_code`/`sku_name` 非表列仍待确认 |

> 下文旧方案中“分类列表补 `batch_id`”等建议已废止，以本表为准。

## 结论

3 个在线种子分组里，**两个分组的平台字段配置是空的**，而对应 spider 的 download 模板与 parse mapping 都直接依赖种子字段；**分类列表分组已配置，按最终规则不修改**；**sku评论数分组除了缺字段，还有 2 个字段在种子表里根本没有对应列**（`site_code`、`sku_name`），不是改字段配置能解决的。

| # | 种子分组 | seedId | 当前字段 | 建议字段 | 变更量 | 是否有硬缺口 |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 【JoyBuy】sku详情 | `2071876388193320962` | 0 个（空） | 5 个（含 1 个可选） | 新增 5 | **有**：`{site}`/`{sku_id}` 无字段供数 |
| 2 | 【JoyBuy】分类列表 | `2053022655187587073` | 7 个 | 7 个 | 已配置，**不修改** | 无硬缺口；`page` 靠 init mapping，`swa_level` 待确认 |
| 3 | 【JoyBuy】sku评论数 | `2127590617323683842` | 0 个（空） | 3 个（表内列） | 新增 3 | **有**：`site_code`、`sku_name` 不在种子表列里 |

三处最需要决策的点：

1. **sku评论数分组（seedId `2127590617323683842`）**：`spiders/sku_comment.py:98-100` 用 `request.seeds.get("site_code")` 查 `SITE_CODE_TO_DOMAIN`（键是 `"DE-Site"`/`"NL-Site"`/`"FR-Site"`/`"UK-Site"`），查不到就直接 `return lego.STATUS.Success` 把种子**静默丢弃**（`sku_comment.py:98-103`）。但项目种子表 `ecommerce_joybuy_base_seed_fdc` 只有 `site` 列（同项目 `sku_detail.py:195`、`product_list.py:368` 把 `site` 当域名后缀用，值形如 `co.uk`/`fr`/`nl`/`de`）。**不能简单把 `site` 别名成 `site_code`**，否则所有种子都会被判为非法站点而丢弃。同时 `sku_name` 也不在种子表列里（`sku_comment.py:199` 的 mapping 会渲染成空串）。
2. **sku详情分组（seedId `2071876388193320962`）**：当前 `fields: []`。`sku_detail.py:195` 的 `"url": "https://www.joybuy.{site}/dp/{sku_id}"` 依赖 `site` 和 `sku_id`；`config2request` 用 `errors='fill'`（`lego/packages/make_request.py:18-22`），缺字段会渲染成空串，URL 退化成 `https://www.joybuy./dp/`。
3. **分类列表分组（seedId `2053022655187587073`）**：当前 7 个字段已覆盖全部 `download`/`parse` 模板字段，按“已配置分组不修改”规则保持现状，不再新增 `batch_id`。`page` 不在种子表列里，靠 `product_list.py:362` 的 init mapping 默认 `1` 兜底（见待确认 4）。

---

## 仓库核对

| 项目 | 值 |
| --- | --- |
| 本地仓库 | `D:/projects/joybuy` |
| 本地 origin | `https://1.14.197.109/webscraping/ecommerce/joybuy.git` |
| 平台 git_url | `https://10.0.0.184/webscraping/ecommerce/joybuy.git` |
| remote 核对结论 | **仅主机别名不同、仓库路径一致**（`/webscraping/ecommerce/joybuy.git`），视为同一仓库的不同访问入口，不构成阻塞 |
| 当前分支 | `master`，跟踪 `origin/master`（`git status -sb` 为 `## master...origin/master`，无 ahead/behind） |
| HEAD | `21c9668041241092c829388eb59bc6263ba7b7e1` `fix(sku_detail): 修复SKU详情JSON-LD商品数据提取的数组与@graph兼容` |
| 其它分支 | `dev/joybuy-cookie-redis`（`9f88873`）、`dev/request_html`（`bafe760`）、`dev/sku-detail`（`a81956d`），本次分析只看当前工作区 |
| working tree | 有未提交修改；**暂存区为空**（`git diff --cached` 无输出） |

未提交修改（分析一律以当前工作区为基准）：

| 文件 | 状态 | 内容 | 与本方案的关系 |
| --- | --- | --- | --- |
| `spiders/product_list.py` | 已修改未提交，3 行 | `:371` `timeout` 30 → 300；`:688` `batch_id = "2026-11-07"` → `"2026-11-21"`；`:705` `queue_name` 日期同步为 `2026-11-21`（均在 `__main__` 自测块与 download 超时） | **未触碰任何 seeds 字段读取**，不影响字段清单 |
| `utils/cookie_test.py` | 已修改未提交 | 改成从 Redis `cookie_record_2026-09-14` 迁移 cookie 的一次性脚本 | 与种子字段无关 |
| `other_files/AI_case_proxy_management.md` | 已修改未提交 | 文档更新 | 与种子字段无关 |
| `.claude/`、`.idea/`、`.vscode/`、`captcha_dataset/`、`debug_screenshots/`、`response_file/`、`spiders/MainThread/`、`spiders/product_list.csv`、`utils/cookie_tools.py`、`utils/sku_detail_page_parser.py`、`utils/test_*.py`、`utils/1.py`、`utils/request_html_test.py`、`captcha_dom.json`、`captcha_page.*`、`sold_null.json`、`anti-risk-detector使用报告.md` 等 | 未跟踪 | 工具/调试产物，与种子字段无关 |

> `spiders/sku_comment.py` 已提交（HEAD `21c9668` 改动过它的 `path` 与 `_is_success` 换行），工作区无未提交修改。

### 种子表列（`ecommerce_joybuy_base_seed_fdc`，14 列，来自 `briefs/joybuy.json`）

```text
batch_id, seed_group_code, gen_uuid, etl_time, ct, seed_group_name,
cat1_id, cat2_id, cat3_id, cat3_name, site, host_ip, modify_at, sku_id
```

**没有** `site_code`，**没有** `sku_name`，**没有** `page`，**没有** `swa_level`。后文所有“是否在表内”的判断都以这一行为准。

### 三个分组共用的框架级依赖

| 依赖 | 位置 | 需要什么 |
| --- | --- | --- |
| `download` 模板渲染 | `lego/core/spider/deploy.py:216-232`（`make_request`，`:220` `index=seeds.get("$config", 0)`）；`lego/packages/make_request.py:5-25` `config2request` 用 `render_template(..., errors='fill', null="convert")` | 模板里出现的 `{field}` 必须有种子字段 |
| `parse.mapping` 模板渲染 | `lego/core/spider/deploy.py:410-415`：`universal.render_template(setting['mapping'], __env__['response'].request.seeds, errors="fill", null="convert")` | mapping 里的 `{field}` 必须有种子字段，缺了渲染成空串（`lego/utils/universal.py:218,224`） |
| `seed_group_code` | `depends/packages/public.py:230` `items.request['seed_group_code']`；`depends/packages/storage.py:193-194` `AUTO_TOPIC` 拼 `es_webscraping_sgc_{seed_group_code}_{env}`；`depends/packages/make_seeds.py:1445` 只注入 `$queue_id`，`:1462-1463` 仅 `from_doris` 才注入 `seed_group_code` | 三个分组都必须在平台字段配置里显式带 `seed_group_code`（框架不会自动补） |
| `batch_id` 注入 | `depends/templates/v1.py:470-478` `put_batch_id`（挂 `before_put_seeds` / `before_save_status`，`setdefault`） | 只对爬虫自己再投放的种子生效；平台下发的首批种子要靠字段配置或 init mapping |
| 平台维护列 | `depends/packages/storage.py:225` `modify_at` 默认、`:242` `row.pop("ct")`、`:245` `host_ip` | `gen_uuid`/`etl_time`/`host_ip`/`modify_at`/`seed_group_name` spider 均不读，不需配置 |
| `$config` 选配置段 | `lego/core/spider/deploy.py:220`、`:292` | 三个 spider 的 `download`/`parse` 都只有 1 套配置，`$config` 缺省 0 即可；**不需要常量别名** |

**关于常量别名模式（`fieldName "0" alias "$config"`、`fieldName "1" alias "page"`）**：joybuy 三个 spider 的 `config` 里 `download`/`parse` 都是单元素列表（`sku_detail.py:194-223`、`product_list.py:366-438`、`sku_comment.py:148-205`），不存在用 `$config` 切配置段的需求；`page` 由 `product_list.py:362` 的 init mapping 提供初值并由 `turn_page` 自己写回。**本方案不推荐任何常量别名**；平台是否接受非表列 `fieldName` 见待确认 6。

---

## 范围汇总表

| # | 种子分组 / seedId | seed_code | 调度 | spider 代码 | 结果表（与 `msg_types` 对照） | 当前字段 | 建议字段 | 变更 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 【joybuy】sku详情页 `2071876388193320962` | `Joybuy_weekly` | 0（停用） | `spiders/sku_detail.py` `SkuDetail` | `es_webscraping_ecommerce_joybuy_sku_info_weekly`（`sku_detail.py:231`）↔ `webscraping_ecommerce_joybuy_sku_info_weekly` | `[]` | `sku_id`, `site`, `batch_id`, `seed_group_code`, `cat3_name`(可选) | 新增 5 |
| 2 | 【Joybuy】品类列表页 `2053022655187587073` | `Joybuy_weekly` | 1（启用） | `spiders/product_list.py` `ProductList` | `es_..._category_list_weekly`（`:444`）+ `webscraping_ecommerce_joybuy_category_list_standard_qc`（`:496,:681`）↔ `msg_types` 前两项 | `cat1_id`, `ct`, `seed_group_code`, `cat2_id`, `cat3_id`, `cat3_name`, `site` | 当前 7 个 + `batch_id` | 新增 1 |
| 3 | 【Joybuy】评论详情页 `2127590617323683842` | `Joybuy_weekly` | 0（停用） | `spiders/sku_comment.py` `SkuComment` | `es_webscraping_ecommerce_joybuy_sku_comment_detail_weekly`（`:210`）↔ `webscraping_ecommerce_joybuy_sku_comment_detail_weekly` | `[]` | `sku_id`, `batch_id`, `seed_group_code`；`site_code`/`sku_name` 待确认 | 新增 3 + 待确认 2 |

> `msg_types` 里第 2 组的第三个表 `webscraping_ecommerce_lv_category_info_monthly` 在整个仓库 grep 不到（见待确认 5）；`spiders/category_list.py`、`utils/category_list.py` 输出的是 `webscraping_ecommerce_joybuy_product_list_monthly`，与 3 个在线分组都对不上，**不是**本次要配的 spider（见待确认 7）。

---

## 1. 【JoyBuy】sku详情（seedId `2071876388193320962`）

### 当前平台配置

```json
[]
```

### 代码依赖定位

spider：`spiders/sku_detail.py` 的 `SkuDetail` 类（`sku_detail.py:25-35`，`AUTO_TOPIC = True`、`BATCH_ID_ALIAS = "weekly"`）。

| 种子字段 / 概念 | 代码位置 | 关键片段 | 是否已配置 | 是否表内列 |
| --- | --- | --- | --- | --- |
| `site` | `sku_detail.py:195` | `"url": "https://www.joybuy.{site}/dp/{sku_id}"`（**download 模板**） | **无** | 是 |
| `sku_id` | `sku_detail.py:195` | 同上 URL 模板 | **无** | 是 |
| `site` | `sku_detail.py:100` | `site = "de" if seeds.get("site", "co.uk") == "Others" else seeds.get("site", "co.uk")` | 无 | 是 |
| `site` | `sku_detail.py:104,163,177` | Redis cookie key `joybuy:cookie:{site}`、`REDIS_COOKIE_KEY.format(site=response.request.seeds.get("site"))` | 无 | 是 |
| `site` | `sku_detail.py:354-360` | `update_site`：`request.seeds.get("site") not in COUNTRY_DICT` 时 `put_seeds({**seeds, "site": "de"})` | 无 | 是 |
| `cat3_name` | `sku_detail.py:137-141` | `cat3_name = seeds.get("cat3_name")` → `Referer: https://www.joybuy.{site}/s?k={quote(cat3_name)}`，为空则退回首页 Referer | **无** | 是 |
| `sku_id` | `sku_detail.py:158` | `_is_success` 失败日志 `sku_id={response.request.seeds.get('sku_id')}` | 无 | 是 |
| `sku_id` | `sku_detail.py:334` | `_extract_sku` 输出 `"sku_id": seed.get("sku_id")`（**结果表 `row_keys` 之一**） | 无 | 是 |
| `batch_id` | `sku_detail.py:190` | init mapping `"batch_id": {"default": self.batch_id}`（兜底） | 无 | 是 |
| `batch_id` | `sku_detail.py:232,349` | `row_keys: ["batch_id", "sku_id"]`；输出 `"batch_id": seed.get("batch_id")` | 无 | 是 |
| `seed_group_code` | `sku_detail.py:34`、`:350` | `AUTO_TOPIC = True`；输出 `"seed_group_code": seed.get("seed_group_code")`；另见 `depends/packages/public.py:230` | **无** | 是 |
| `sku_id` / `site` | `sku_detail.py:314` | 解析告警日志 `sku_id={seed.get('sku_id')}, site={seed.get('site')}` | 无 | 是 |
| `$config` | — | 只有 1 套 download/parse，缺省 0 即可 | 无需 | 否 |

**`download` 段（`sku_detail.py:194-214`）**：GET `https://www.joybuy.{site}/dp/{sku_id}`，`headers` 全字面量（cookie/UA 在 `set_cffi` 里按 site 覆写），无 `params`/`body`/`json`；没有 `factory`/`fmt`/`int::`/`eval::`/`match`。

**`parse` 段（`sku_detail.py:223`）**：`{"engine": self._extract_sku}`，**没有 `mapping`、没有 `rules`**，不涉及模板渲染；`_extract_sku` 只直读 `seed.get("sku_id")`/`batch_id`/`seed_group_code`（`sku_detail.py:291,334,349,350`）。

**`events` 段（`sku_detail.py:215-222`）**：
- `before_request` → `self.set_cffi`（读 `site`、`cat3_name`）、`self.update_site`（读/写 `site`）；
- `after_request` → `self._is_success`（读 `sku_id`、`site`，写 Redis 用的 `self.batch_id`）；
- `before_pipline` → `self.record_qc`（只读 `items.first` 的输出字段，不读 seeds）。
- 没有 `before_pipline` 内联脚本、没有 `after_pipline`、没有 `factory`。

**`pipline`（`sku_detail.py:224-236`）**：`kafka`，`topic` 硬编码 `es_webscraping_ecommerce_joybuy_sku_info_weekly`，`row_keys: ["batch_id", "sku_id"]`，`mapping: True`。

### 建议字段 JSON 数组（可直接用于 `batchEditSeedField` 的 `fields`）

```json
[
  {"fieldName": "sku_id", "fieldAliasName": ""},
  {"fieldName": "site", "fieldAliasName": ""},
  {"fieldName": "batch_id", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "cat3_name", "fieldAliasName": ""}
]
```

### 逐项动作

| fieldName | fieldAliasName | 动作 | 原因与依据 |
| --- | --- | --- | --- |
| `sku_id` | `""` | **新增（硬缺口）** | `sku_detail.py:195` URL 模板 `{sku_id}`；`:334` 输出 `sku_id` 且是 `row_keys`（`:232`）之一。空配置下 `render_template(errors='fill')`（`lego/packages/make_request.py:18-22`）会把它渲染成空串，URL 变 `https://www.joybuy.<site>/dp/`，全部请求打不到详情页 |
| `site` | `""` | **新增（硬缺口）** | `sku_detail.py:195` URL 模板 `{site}`；`:100` 决定 cookie 站点；`:137-141` Referer 域名；`:163,177` Redis cookie key `joybuy:cookie:{site}`；`:354-360` `update_site` 校验 `site ∈ COUNTRY_DICT`（`fr`/`nl`/`de`/`co.uk`）。`site` 是表内列，值域就是域名后缀，与 `COUNTRY_DICT`（`sku_detail.py:22`）一致，**不需要别名** |
| `batch_id` | `""` | **新增（建议）** | `sku_detail.py:349` 输出 `seed.get("batch_id")`，`:232` `row_keys` 含 `batch_id`。`:190` 的 init mapping 只在缺值时补 `self.batch_id`，平台字段补上后首批种子本身就带值，不依赖 init 阶段注入 |
| `seed_group_code` | `""` | **新增（硬缺口）** | `sku_detail.py:34` `AUTO_TOPIC = True` + `:350` 输出 `seed_group_code` + `depends/packages/public.py:230` 的 `add_seed_group_code_2_items` 读 `items.request['seed_group_code']`。框架在 `seeds_group` 引擎下只注入 `$queue_id`（`depends/packages/make_seeds.py:1445`），`seed_group_code` 仅在 `from_doris` 时注入（`:1462-1463`），所以必须靠字段配置带出，否则输出里该字段为空、`AUTO_TOPIC` 拼出 `es_webscraping_sgc_None_prod` |
| `cat3_name` | `""` | **新增（可选）** | `sku_detail.py:137-141` 只用它拼 Referer 的搜索词，缺失时退回首页 Referer，**不是硬依赖**。表内列存在，补上可让 Referer 带品类上下文；若希望配置最小化可省略这一项 |

### 已核对但**不加**的字段

`ct`、`gen_uuid`、`etl_time`、`host_ip`、`modify_at`、`seed_group_name`：spider 全仓库 grep 无读取，属平台维护列（`ct` 在 `depends/packages/storage.py:242` 入库前被 `row.pop`）。`cat1_id`/`cat2_id`/`cat3_id`：`sku_detail.py` 不读（只有 `cat3_name` 被读）。`sku_name`/`price`/`currency`/`product_details` 等是**结果表字段**（`sku_detail.py:332-350` 的返回字典），不是种子字段。

---

## 2. 【JoyBuy】分类列表（seedId `2053022655187587073`，调度 `schedule_run_flag = 1`）

### 当前平台配置

```json
[
  {"fieldName": "cat1_id", "fieldAliasName": ""},
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "cat2_id", "fieldAliasName": ""},
  {"fieldName": "cat3_id", "fieldAliasName": ""},
  {"fieldName": "cat3_name", "fieldAliasName": ""},
  {"fieldName": "site", "fieldAliasName": ""}
]
```

### 代码依赖定位

spider：`spiders/product_list.py` 的 `ProductList` 类（`product_list.py:44-48`，`AUTO_TOPIC = True`、`BATCH_ID_ALIAS = "weekly"`）。对应依据：`msg_types` 里的 `webscraping_ecommerce_joybuy_category_list_weekly` 与 `webscraping_ecommerce_joybuy_category_list_standard_qc` 正好是该 spider 的产出 topic（`:444`）和 QC topic（`:496,:681`）。

| 种子字段 / 概念 | 代码位置 | 关键片段 | 是否已配置 | 是否表内列 |
| --- | --- | --- | --- | --- |
| `site` | `product_list.py:368` | `"url": "https://www.joybuy.{site}/s"`（**download 模板**） | 有 | 是 |
| `site` | `product_list.py:52,298,563,593` | `seeds.get("site", "de")`（cookie 站点、`_extract_products`、item `site`） | 有 | 是 |
| `site` | `product_list.py:477` | `REDIS_COOKIE_KEY.format(site=response.request.seeds.get("site"))` | 有 | 是 |
| `cat3_name` | `product_list.py:385` | `'k': "{cat3_name}"`（**download params 模板**） | 有 | 是 |
| `cat1_id` | `product_list.py:386` | `'l1': "{cat1_id}"`（**download params 模板**） | 有 | 是 |
| `cat2_id` | `product_list.py:387` | `'l2': "{cat2_id}"`（**download params 模板**） | 有 | 是 |
| `cat3_id` | `product_list.py:388` | `'l3': "{cat3_id}"`（**download params 模板**） | 有 | 是 |
| `page` | `product_list.py:389` | `'page': "{page}"`（**download params 模板**） | 无（init mapping 提供，`page` **不在表内**） | 否 |
| `cat3_name`/`cat1_id`/`cat2_id` | `product_list.py:343` | `Referer: .../s?k={quote(seeds.get('cat3_name'))}&l1={...cat1_id}&l2={...cat2_id}`（`set_cffi`） | 有 | 是 |
| `page` | `product_list.py:362,426,428` | init mapping `"page": {"default": 1}`；`turn_page` 的 `__pre_scripts__` 读 `items.request.seeds.get('page')`；`match: int(seeds.get('page', 1)) < items.first.get('page_count')` | 无 | 否 |
| `page` | `product_list.py:457,635` | QC `current_page: seed.get("page")` | 无 | 否 |
| `cat1_id`/`cat2_id`/`cat3_id`/`cat3_name` | `product_list.py:602-604,594` | 输出 `cat1_id_raw`/`cat2_id_raw`/`cat3_id_raw`/`keyword` | 有 | 是 |
| `cat1_id`/`cat2_id`/`cat3_id`/`cat3_name` | `product_list.py:455-467,633-650` | QC：`seed_id=cat3_id`、`cat1_id`、`cat2_id`、`cat3_id`、`cat3_name` | 有 | 是 |
| `batch_id` | `product_list.py:361` | init mapping `"batch_id": {"default": self.batch_id}`（兜底） | **无** | 是 |
| `batch_id` | `product_list.py:443,465,605,648` | `row_keys` 含 `batch_id`；`_is_success` QC `batch_id`；输出 `item["batch_id"]`；`record_qc` `batch_id` | **无** | 是 |
| `seed_group_code` | `product_list.py:47,456,606,634`、`depends/packages/public.py:230` | `AUTO_TOPIC=True`；QC `seed_group_code`；输出 `item["seed_group_code"]` | 有 | 是 |
| `swa_level` | `product_list.py:463,646` | QC `"swa_level": seed.get("swa_level")` | 无 | **否** |
| `$config` | — | 只有 1 套 download/parse，缺省 0 即可 | 无需 | 否 |

**`download` 段（`product_list.py:366-395`）**：GET `https://www.joybuy.{site}/s`，`params` 里有 5 处 `{field}` 模板（`cat3_name`/`cat1_id`/`cat2_id`/`cat3_id`/`page`，`:385-389`），其余是字面量（`sortType`、`logId` 被注释）；`headers` 全部字面量；无 `body`/`json`；无 `factory`/`fmt`/`int::`/`eval::`。

**`parse` 段（`product_list.py:436-438`）**：`{"engine": self._extract_products}`，**没有 `mapping`/`rules`**；`_extract_products` 直读 `seed.get(...)`（`product_list.py:532,592-606`）。

**`events` 段（`product_list.py:396-435`）**：
- `before_request` → `self.set_cffi`（`product_list.py:291-354`，读 `site`/`cat3_name`/`cat1_id`/`cat2_id`）；
- `after_request` → `self._is_success`（`product_list.py:451-525`，内层 `request_record` 读 `cat3_id`/`seed_group_code`/`page`/`cat1_id`/`cat2_id`/`swa_level`/`batch_id`/`cat3_name`/`site`）；
- `before_pipline` → `self.record_qc`（`product_list.py:618-683`，读 `cat3_id`/`seed_group_code`/`page`/`cat1_id`/`cat2_id`/`swa_level`/`batch_id`/`cat3_name`）；
- `after_pipline` → `scripts.turn_page`（`product_list.py:421-434`），`__pre_scripts__` 内联脚本读 `items.request.seeds.get('page')`，`match` 读 `seeds.get('page', 1)`，`__key__: "page"`。`turn_page` 用 `__next__ = {**seeds, 'page': __step__ + 1}` 翻页（`lego/packages/scripts.py:371-373`）。
- 没有 `factory`、没有 `__post_scripts__`。

**`pipline`（`product_list.py:439-448`）**：`kafka`，`topic` = `es_webscraping_ecommerce_joybuy_category_list_weekly`，`row_keys: ["batch_id", "site", "cat1_id_raw", "cat2_id_raw", "cat3_id_raw", "sku_id", "page"]`。

### 建议字段 JSON 数组（可直接用于 `batchEditSeedField` 的 `fields`）

```json
[
  {"fieldName": "cat1_id", "fieldAliasName": ""},
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "cat2_id", "fieldAliasName": ""},
  {"fieldName": "cat3_id", "fieldAliasName": ""},
  {"fieldName": "cat3_name", "fieldAliasName": ""},
  {"fieldName": "site", "fieldAliasName": ""},
  {"fieldName": "batch_id", "fieldAliasName": ""}
]
```

### 逐项动作

| fieldName | fieldAliasName | 动作 | 原因与依据 |
| --- | --- | --- | --- |
| `cat1_id` | `""` | 保留 | `product_list.py:386` download params `{cat1_id}`；`:343` Referer；`:602` 输出 `cat1_id_raw`；`:459,638` QC |
| `cat2_id` | `""` | 保留 | `product_list.py:387` download params `{cat2_id}`；`:343` Referer；`:603` 输出 `cat2_id_raw`；`:460,643` QC |
| `cat3_id` | `""` | 保留 | `product_list.py:388` download params `{cat3_id}`；`:604` 输出 `cat3_id_raw`；`:455,466,633,649` QC `seed_id`/`cat3_id` |
| `cat3_name` | `""` | 保留 | `product_list.py:385` download params `{cat3_name}`；`:343` Referer；`:594` 输出 `keyword`；`:467,650` QC；`:558` 错误页落盘文件名 |
| `site` | `""` | 保留 | `product_list.py:368` download URL 模板 `{site}`；`:52,298,563,593` cookie 站点与输出 `site`；`:443` `row_keys` 含 `site` |
| `seed_group_code` | `""` | 保留 | `product_list.py:47` `AUTO_TOPIC=True`；`:606` 输出；`:456,634` QC；`depends/packages/public.py:230`。框架不自动注入（`depends/packages/make_seeds.py:1445,1462-1463`） |
| `ct` | `""` | 保留 | 表内列存在（bigint）；spider 不读，`depends/packages/storage.py:242` 入库前 `row.pop("ct")`。现状无问题，不动 |
| `batch_id` | `""` | **新增（建议）** | `product_list.py:443` `row_keys` 含 `batch_id`；`:605` 输出 `item["batch_id"]`；`:465,648` QC。`product_list.py:361` 的 init mapping 有 `{"default": self.batch_id}` 兜底，但平台字段补上后首批种子即带值，且与 `row_keys` 一致。**注意**：补了以后平台下发的行值会优先于 `self.batch_id`，需确认两者同源（见待确认 3） |
| `page` | — | **不加（表内无此列）** | `product_list.py:389` 是硬模板，但 `ecommerce_joybuy_base_seed_fdc` 没有 `page` 列；初值由 `product_list.py:362` init mapping `{"page": {"default": 1}}` 提供，后续由 `turn_page` 写回（`product_list.py:421-434`）。**风险**：若 init mapping 未生效，`page` 会渲染成空串，且 `turn_page` 的 `__step__ = seeds.get('page', 0)` 会把下一页算成 `1`，可能与首轮重复（见待确认 4） |
| `swa_level` | — | **待确认，不加** | `product_list.py:463,646` 在 QC 里 `seed.get("swa_level")`，但种子表 14 列里没有该列；缺了只是 QC 字段为空（`seed.get` 返回 `None`，不影响请求/翻页）。需确认是否另有来源（调度侧 extras？），不能凭字段配置补 |

### 已核对但**不加**的字段

`sku_id`：是**输出字段**（`product_list.py:547,565` 从页面解析出的商品 ID，`:443` `row_keys` 里的 `sku_id` 来自输出 item，不是种子字段）。`gen_uuid`/`etl_time`/`host_ip`/`modify_at`/`seed_group_name`：平台维护列，spider 不读。`sku_name`/`price`/`currency`/`sold`/`brand_raw`/`cat1_id_raw` 等：输出字段（`product_list.py:547-610`），不要误当种子字段。

---

## 3. 【JoyBuy】sku评论数（seedId `2127590617323683842`）

### 当前平台配置

```json
[]
```

### 代码依赖定位

spider：`spiders/sku_comment.py` 的 `SkuComment` 类（`sku_comment.py:81-84`，`AUTO_TOPIC = True`、`BATCH_ID_ALIAS = "weekly"`）。对应依据：`msg_types` 的 `webscraping_ecommerce_joybuy_sku_comment_detail_weekly` 与该 spider 的 `path`（`sku_comment.py:210`）一致。

| 种子字段 / 概念 | 代码位置 | 关键片段 | 是否已配置 | 是否表内列 |
| --- | --- | --- | --- | --- |
| `site_code` | `sku_comment.py:98-103` | `site_code = request.seeds.get("site_code")`；`domain = SITE_CODE_TO_DOMAIN.get(site_code)`；`if not domain: return lego.STATUS.Success`（**脏种子静默丢弃**） | **无** | **否（表里只有 `site`）** |
| `site_code` | `sku_comment.py:150` | `"url": COMMENT_API_URL.format(domain="{site_code}")`（**download 模板**，随后被 `apply_site_address` 覆写） | 无 | 否 |
| `sku_id` | `sku_comment.py:154` | `"data": {"body": "{sku_id}"}`（**download 模板**，占位，随后被 `apply_site_address` 覆写） | **无** | 是 |
| `sku_id` | `sku_comment.py:105` | `make_body(request.seeds.get("sku_id"), site_code)` → 请求 body 的 `skuId` | 无 | 是 |
| `sku_id` | `sku_comment.py:198,211` | parse mapping `"sku_id": {"default": "{sku_id}"}`；`row_keys` 含 `sku_id` | 无 | 是 |
| `sku_name` | `sku_comment.py:199` | parse mapping `"sku_name": {"default": "{sku_name}"}` | **无** | **否** |
| `site_code` | `sku_comment.py:200,211` | parse mapping `"site_code": {"default": "{site_code}"}`；`row_keys` 含 `site_code` | 无 | 否 |
| `batch_id` | `sku_comment.py:201,211` | parse mapping `"batch_id": {"default": "{batch_id}"}`；`row_keys` 含 `batch_id` | **无** | 是 |
| `seed_group_code` | `sku_comment.py:82,202,240`、`depends/packages/public.py:230` | `AUTO_TOPIC = True`；parse mapping `"seed_group_code": {"default": "{seed_group_code}"}`；QC `seed_group_code` | **无** | 是 |
| `sku_id` / `site_code` | `sku_comment.py:225-226` | `_is_success` 失败日志读 `seeds.get('sku_id')`/`seeds.get('site_code')` | 无 | — |
| `sku_id`/`seed_group_code`/`batch_id`/`site_code` | `sku_comment.py:234-243` | `record_qc` 读 `items.request.seeds`（**当前未挂载**，`:178-180` 被注释） | 无 | — |
| `$config` | — | 只有 1 套 download/parse，缺省 0 即可 | 无需 | 否 |

**`download` 段（`sku_comment.py:148-169`）**：POST，`url` 模板里带 `{site_code}`（`:150`），`data: {"body": "{sku_id}"}`（`:154`），`headers` 全部字面量；`apply_site_address` 在 `before_request` 里重写 `request.url`（`:104`）、`request.data`（`:105`）和全部地址头（`:106-126`）。

**`parse` 段（`sku_comment.py:182-205`）**：`json` 引擎，`rules`（`:185-195`）无 `{field}`；`mapping`（`:197-203`）有 5 处模板：`sku_id`、`sku_name`、`site_code`、`batch_id`、`seed_group_code`。`mapping` 由 `lego/core/spider/deploy.py:410-415` 用 seeds 渲染，缺字段按 `errors="fill"` 变成空串。

**`events` 段（`sku_comment.py:170-181`）**：`before_request` → `self.set_cffi`、`self.apply_site_address`（读 `site_code`、`sku_id`）；`after_request` → `self._is_success`（读 `sku_id`、`site_code`）；`before_pipline` 只有被注释的 `record_qc`。无 `after_pipline`、无 `factory`。

**`init` 段（`sku_comment.py:134-145`）**：`"engine": "seeds_group"`，**没有 `mapping`**（不像 `sku_detail.py:186-193`、`product_list.py:357-365` 那样给 `batch_id` 兜底），`from_doris` 的 SQL 被注释（`:140-145`）。

**`pipline`（`sku_comment.py:206-214`）**：`kafka`，`path` = `es_webscraping_ecommerce_joybuy_sku_comment_detail_weekly`，`row_keys: ["batch_id", "sku_id", "site_code", "review_id"]`，`mapping: True`。

### 建议字段 JSON 数组（按当前种子表列，可直接用于 `batchEditSeedField` 的 `fields`）

```json
[
  {"fieldName": "sku_id", "fieldAliasName": ""},
  {"fieldName": "batch_id", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""}
]
```

> 这 3 个字段只能让种子带上 `sku_id`/`batch_id`/`seed_group_code`。**`site_code` 仍然缺失**，`apply_site_address` 会在第一颗种子就判非法站点并全部丢弃。落地前必须先解决待确认 1（`site` 与 `site_code` 的值域问题）。

### 逐项动作

| fieldName | fieldAliasName | 动作 | 原因与依据 |
| --- | --- | --- | --- |
| `sku_id` | `""` | **新增（硬缺口）** | `sku_comment.py:105` 请求 body 的 `skuId` 来自 `request.seeds.get("sku_id")`；`:154` `data` 模板 `{sku_id}`；`:198` mapping；`:211` `row_keys` |
| `batch_id` | `""` | **新增（硬缺口）** | `sku_comment.py:201` mapping `{batch_id}`、`:211` `row_keys` 含 `batch_id`、`:241` QC。该 spider 的 `init` **没有** mapping 兜底（`:134-139`），也不像其它两个分组有 `batch_id` 默认值，缺了会让 `row_keys` 的 `batch_id` 为空串 |
| `seed_group_code` | `""` | **新增（硬缺口）** | `sku_comment.py:82` `AUTO_TOPIC=True`、`:202` mapping、`:240` QC；`depends/packages/public.py:230` 读 `items.request['seed_group_code']`。框架只注入 `$queue_id`（`depends/packages/make_seeds.py:1445`） |
| `site_code` | — | **待确认，暂不加别名** | `sku_comment.py:98-103` 需要 `site_code ∈ {"DE-Site","NL-Site","FR-Site","UK-Site"}`（`:34-39`）。表里只有 `site`，而 `site` 在本项目其它 spider 里是域名后缀（`sku_detail.py:195`、`product_list.py:368`、`sku_detail.py:22` `COUNTRY_DICT`）。**把 `site` 别名成 `site_code` 会让 `SITE_CODE_TO_DOMAIN.get(...)` 返回 `None`，`apply_site_address` 返回 `lego.STATUS.Success`，所有种子被静默丢弃**——比空值更危险（空值同样是丢弃）。必须先确认 `site` 列的实际值域或评论分组的种子来源（见待确认 1） |
| `sku_name` | — | **待确认，不加** | `sku_comment.py:199` mapping `{sku_name}`；`ecommerce_joybuy_base_seed_fdc` 没有该列。缺了只会让输出 `sku_name` 为空串（`deploy.py:410-415` `errors="fill"`），不影响请求。spider 注释说明它预期取 `category_list_weekly` 同行的 `sku_name`（`sku_comment.py:13-14,196`） |

### 已核对但**不加**的字段

`cat1_id`/`cat2_id`/`cat3_id`/`cat3_name`：`sku_comment.py` 不读（类文档说的 `site` 实际读的是 `site_code`）。`ct`/`gen_uuid`/`etl_time`/`host_ip`/`modify_at`/`seed_group_name`：平台维护列，spider 不读。`review`/`review_local`/`product_rating`/`review_id`/`nickname`：是**结果表字段**（`sku_comment.py:188-193` 的 `rules` 输出），不是种子字段。

---

## 待确认事项（按优先级）

1. **sku评论数分组的 `site_code` 与 `site` 值域不匹配（最高优先级，阻塞该分组）**
   - 证据：`spiders/sku_comment.py:98-103` 用 `request.seeds.get("site_code")` 查 `SITE_CODE_TO_DOMAIN`（`:34-39`，键 `DE-Site`/`NL-Site`/`FR-Site`/`UK-Site`），查不到就 `return lego.STATUS.Success`（种子标记成功并丢弃，不重试）；`:150`、`:200` 也都用 `site_code`。而 `briefs/joybuy.json` 的种子表列只有 `site`，且同项目 `sku_detail.py:22,100,195`、`product_list.py:368,563` 都把 `site` 当域名后缀（`co.uk`/`fr`/`nl`/`de`，还可能出现 `Others`）用。
   - 三条路，必须选一条（本方案不擅自决定）：
     - (a) 确认 `ecommerce_joybuy_base_seed_fdc.site` 的实际值就是 `UK-Site` 这类（可能性低，与同表其它分组冲突），则给 `site` 配 `fieldAliasName: "site_code"`；
     - (b) 确认评论分组的种子来源其实是 `webscraping_ecommerce_joybuy_category_list_weekly`（`sku_comment.py:13-14` 文档、`:136-145` 被注释的 doris SQL 都这么写），则该分组的种子表/字段清单要按那张表重做（那张表有 `sku_id`、`sku_name`、`site_code`）；
     - (c) 改爬虫代码：`SITE_CODE_TO_DOMAIN` 兼容 `site` 值域，或读 `seeds.get("site_code") or seeds.get("site")`（本次任务不允许改代码，只能留给后续）。
   - 只做字段配置而不解决本条，该分组上线后会出现"全部种子 success、无任何产出"。

2. **sku评论数分组的 `sku_name` 不在种子表**
   - `sku_comment.py:199` mapping 要 `{sku_name}`，表里没有该列；输出 `sku_name` 会是空串。若业务要求该字段有值，同样取决于第 1 条里种子来源的确认结果（category_list 表有 `sku_name`）。

3. **`batch_id` 进平台字段配置后与 `self.batch_id` 是否同源**
   - `sku_detail.py:349`、`product_list.py:605`、`sku_comment.py:201` 都用 `seed.get("batch_id")` 写输出，`row_keys` 也含 `batch_id`；同时 `sku_detail.py:190`、`product_list.py:361` 的 init mapping 与 `depends/templates/v1.py:470-478` 的 `put_batch_id` 会用 `self.batch_id`（`weekly` 别名算出来的日期）兜底。字段配置补上 `batch_id` 后，平台种子表行值优先。**需确认种子表 `batch_id` 与调度批次同源**，否则输出 `batch_id` 与队列名里的批次可能不一致。

4. **分类列表分组的 `page` 首值从哪来**
   - `product_list.py:389` `'page': "{page}"` 是硬模板，但种子表没有 `page` 列；初值只能靠 `product_list.py:362` 的 init mapping `{"page": {"default": 1}}`。若 `seeds_group` 引擎下 init mapping 不生效（或表行覆盖 mapping 默认值），首轮 `page` 会渲染成空串，且 `turn_page` 的 `__step__ = seeds.get('page', 0)`（`lego/packages/scripts.py:371-373`）会算出下一页 = `1`，与首轮重复。**建议只读冒烟**：先按本方案提交分类列表的 8 个字段，跑一颗种子看实际请求 URL 的 `page` 参数；若为空串，则要么改代码给 `page` 兜底，要么评估常量别名模式（`fieldName "1" alias "page"`）是否可用（见第 6 条，未验证）。

5. **`swa_level` 与 `webscraping_ecommerce_lv_category_info_monthly`**
   - `product_list.py:463,646` 在 QC 里读 `seed.get("swa_level")`，但种子表 14 列没有该列，平台当前配置也没配。缺了只是 QC 字段为 `None`，不影响采集。需确认 `swa_level` 是否由调度侧 extras（`depends/packages/make_seeds.py:1452-1461` 的 `seed_group_item_extras`）注入，还是历史遗留。
   - `msg_types` 第 3 项 `webscraping_ecommerce_lv_category_info_monthly` 在整个仓库 grep 不到；不确定是下游平台表还是遗留配置，不影响本次字段清单。

6. **`batchEditSeedField` 的覆盖语义与非表列 `fieldName` 支持度**
   - 见 `acquisition/国内采集平台种子分组字段配置流程.md`「待确认」：目前只验证过单分组新增 `ct`、`seed_group_code`（别名空串）可回读；全量覆盖 vs 增量合并、空数组是否清空、非空别名、字段顺序都未验证。
   - 本方案给分组 1、3 的字段数组包含"新增多项"，且分组 1 原配置为空、分组 3 原配置为空。**建议先在分组 2 上做单变量提交（只加 `batch_id`）+ `getSeedFields` 回读**，确认覆盖语义无副作用，再给分组 1、3 提交；分组 3 还要等第 1 条结论。
   - 常量别名模式（`fieldName "0" alias "$config"`、`fieldName "1" alias "page"`）在 joybuy 的三个 spider 里都没有需求，本方案不推荐；若第 4 条需要，先单独确认平台是否接受非表列 `fieldName`。

7. **`spiders/category_list.py`、`utils/category_list.py` 与在线分组的关系**
   - 两个文件的类都叫 `ProductList`，但 `TOPIC = "es_webscraping_ecommerce_joybuy_product_list_monthly"`（`category_list.py:16`、`utils/category_list.py:16`），`init` 是静态 dict（`category_list.py:26-33`），`params` 用 `{keyword}/{l1}/{l2}/{page}`（`category_list.py:51-54`），与 3 个在线分组的 `msg_types` 都对不上，也没有任何 `msg_types` 指向 `product_list_monthly`。判定：**不是**本次要配的 spider（分类列表分组对应 `spiders/product_list.py`）。若平台实际调度的是这个旧文件，则字段清单要按它的 `{keyword}/{l1}/{l2}/{page}` 重做，需确认。

8. **`sku_detail` 的 `update_site` 与 `site` 值**
   - `sku_detail.py:353-360`：`if other_site := request.seeds.get("site") not in COUNTRY_DICT:`（运算符优先级使 `other_site` 是布尔值，但不影响 `site ∈ COUNTRY_DICT` 的判断）。`site` 不在 `{fr,nl,de,co.uk}` 时会把种子改写成 `site="de"` 再 `put_seeds`，相当于丢弃原种子换一颗。只要种子表 `site` 列值域是这 4 个（或 `Others`，`:100` 会归到 `de`），就不会触发。需确认种子表 `site` 没有空串/大小写差异。

---

## 附：核对方法与框架行为依据

- 未调用平台接口、未写数据库、未修改任何爬虫代码、未 commit/push；结论来自静态阅读工作区代码与 `briefs/joybuy.json`。
- 关键框架源码依据：
  - `D:/envs/lego_312/Lib/site-packages/lego/core/spider/deploy.py:216-232`：`make_request` 用 `seeds.get("$config", 0)` 选 `download` 段，调用 `make_request.config2request(config=..., base=__env__['seeds'], ...)`。
  - `D:/envs/lego_312/Lib/site-packages/lego/packages/make_request.py:5-25`：`config2request` 用 `render_template(..., errors='fill', null="convert")`。
  - `D:/envs/lego_312/Lib/site-packages/lego/core/spider/deploy.py:410-415`：parse 的 `mapping` 用 `universal.render_template(setting['mapping'], __env__['response'].request.seeds, errors="fill", null="convert")`。
  - `D:/envs/lego_312/Lib/site-packages/lego/utils/universal.py:218,224`：`params.format(**base)`；`errors == 'fill'` 时 `base.setdefault(e.args[0], "")`，缺字段渲染成空串。
  - `D:/envs/lego_312/Lib/site-packages/depends/packages/storage.py:185-196`：`AUTO_TOPIC` 为真且 `seed_group_code` 存在时 topic 为 `es_webscraping_sgc_{seed_group_code}_{env}`；`:225` `modify_at` 默认、`:242` `row.pop("ct")`、`:245` `host_ip`。
  - `D:/envs/lego_312/Lib/site-packages/depends/packages/public.py:230`：`add_seed_group_code_2_items` 读 `items.request['seed_group_code']`。
  - `D:/envs/lego_312/Lib/site-packages/depends/packages/make_seeds.py:1445`：`mapping['$queue_id'] = {"default": seeds_queue.queue_id}`；`:1462-1463`：`seed_group_code` 仅在 `from_doris` 引擎下注入。
  - `D:/envs/lego_312/Lib/site-packages/depends/templates/v1.py:470-478`：`put_batch_id` 在 `before_put_seeds` / `before_save_status` 给 seeds 打 `batch_id`。
  - `D:/envs/lego_312/Lib/site-packages/lego/packages/scripts.py:331-373`：`turn_page` 的 `__key__` 需存在于种子内，`__step__ = seeds.get(__key__, 0)`。
- 平台字段配置流程与已验证边界见 `acquisition/国内采集平台种子分组字段配置流程.md`；本文所有动作**均未在平台实测**。
