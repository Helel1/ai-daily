# Mercado 国内采集平台种子分组字段修改方案

最后核验：2026-12-16（基于本地工作区代码静态分析；未修改平台配置、未写数据库、未修改爬虫代码、未提交 git）

## 最终执行规则（2026-12-16 修订，覆盖下文旧建议）

1. **已经配置了的种子分组不再改动**：`acq_seed_field` 非空的分组保持现状，不新增、不删除、不改别名。
2. **待命种子池不配置 `batch_id`**：`standby_seed=1` 的分组不在平台字段配置里加 `batch_id`，统一放到代码中处理。

| # | 种子分组 | seedId | standby_seed | 当前配置 | 最终动作 |
| --- | --- | --- | --- | --- | --- |
| 1 | 【Lanjing】商品模块-品类列表 | `2117802924637212674` | 1 | 已配置 4 个字段 | **不修改** |
| 2 | 【Lanjing】行业模块-topbrand | `2128003632925782017` | 1 | 已配置 6 个字段 | **不修改** |
| 3 | 【Lanjing】行业模块-品类信息 | `2109916667630354434` | 1 | 已配置 3 个字段 | **不修改** |
| 4 | 【Lanjing】行业模块-行业趋势 | `2109947639068291073` | 1 | 已配置 6 个字段 | **不修改** |
| 5 | 【Mercado】SKU总销爬取-T+1 | `1912399248394670082` | 0 | 已配置 6 个字段 | **不修改** |
| 6 | 【Mercado】SKU总销爬取-常规 | `1912399248398864385` | 0 | 已配置 6 个字段 | **不修改** |
| 7 | 【Mercado】SKU评论人数补爬-T+1 | `1919944833758777346` | 0 | 已配置 7 个字段 | **不修改** |
| 8 | 【Mercado】SKU评论人数补爬-常规 | `1919944833762971650` | 0 | 已配置 7 个字段 | **不修改** |
| 9 | 【Mercado】SKU评论人数补爬-闲时 | `1912399489672007682` | 0 | 已配置 7 个字段 | **不修改** |
| 10 | 【Mercado】SKU评论详情爬取 | `1947836276531646465` | 0 | 已配置 9 个字段 | **不修改** |
| 11 | 【Mercado】SKU评论详情爬取-企业侧补爬 | `1976186044181762049` | 0 | 已配置 9 个字段 | **不修改** |
| 12 | 【Mercado】SKU详情推荐列表模块 | `2016441143801794561` | 0 | 已配置 7 个字段 | **不修改** |
| 13 | 【Mercado】品类信息 | `1919949880836083713` | 1 | 已配置 3 个字段 | **不修改** |
| 14 | 【Mercado】品类遍历 | `2082366000385626114` | 1 | 已配置 5 个字段 | **不修改** |
| 15 | 【Mercado】店铺信息周度更新 | `1919953096277610497` | 0 | 已配置 5 个字段 | **不修改** |
| 16 | 【Mercado】店铺信息月度更新 | `1919952939600252930` | 0 | 已配置 5 个字段 | **不修改** |
| 17 | 【Mercado】店铺遍历-T+1 | `1912398414017581057` | 0 | 已配置 8 个字段 | **不修改** |
| 18 | 【Mercado】店铺遍历-常规 | `1912398414013386753` | 0 | 已配置 8 个字段 | **不修改** |
| 19 | 【Mercado】站点拓展模块 | `2082365161310916609` | 1 | 已配置 2 个字段 | **不修改** |

> 2026-12-16 复查：Mercado 19 个种子分组现在全部已有 `acq_seed_field` 配置，按“已配置不修改”规则，**本项目本次不再提交任何字段修改**。待命种子池分组（#1、#14 等）现有配置中也未出现需要新增的 `batch_id`；后续如需调整 `batch_id`，按约定放到代码中处理。下文旧方案仅保留作为代码依据，不再作为执行清单。

## 结论

2026-12-16 复查数据库后，19 个在线种子分组**全部已配置 `acq_seed_field`**，按最终规则**全部不修改**。此前记录的 11 个空配置分组已被本次配置补齐；原“新增字段”“补 `batch_id`”“改别名”等建议均不再执行。

特别核对的重复别名：

- 3 个带 `sku_id` 别名 `site` / `site_id` 的配置（sku 评论详情、sku 评论详情-企业侧、店铺拓展-推荐接口），**别名方向是对的**：代码用 `sku_id[:3]` 作为站点码派生 `site` / `site_id`（`spiders/comment.py:148-149` 的 `init.mapping` factory、`spiders/shop/expand.py:487`），并不直接读种子表的 `site` / `site_id` 列。**但真实列 `site` 在这 3 个分组里全部漏配** —— 其中评论分组 `download.url` 有 `https://{site}noindex/...` 模板（`spiders/comment.py:158`），不配 `site` 该 URL 会渲染成 `https://noindex/catalog/reviews/...`。
- 对评论分组，`init.mapping` 还会用 `site: {'factory': lambda x: self.SITE_DOMAIN.get(x[:3])}`（`spiders/comment.py:148`）派生域名，所以 `site` 真实列在该分组里既被模板用、又被 init mapping 用，**不能只保留 `sku_id` 别名而漏掉真实 `site`**。
- 蓝鲸行业趋势 soldHis 的 `download.json` 写的是 `{site_id}` 模板（`spiders/bluewhale/sold_his.py:176`），而当前配置只有 `site`，属于 **待确认的模板名缺口**（见第 4 节与「待确认事项」）。

| 种子分组 / seedId | 当前配置 | 建议字段数 | 变更量 | 硬缺口 |
| --- | --- | --- | --- | --- |
| 蓝鲸插件-普通商品列表 `2117802924637212674` | 空 | 6 | 新增 6 | 有（曾以注释反例形式明确需要 `site`/`category_id`/`page_no`/`seed_group_code`） |
| 蓝鲸插件-行业趋势top100品牌 `2128003632925782017` | 6 | 7 | 保留 6 + 新增 `batch_id` | 无 |
| 蓝鲸插件-分类信息 `2109916667630354434` | 3 | 4 | 保留 3 + 新增 `batch_id` | 无 |
| 蓝鲸插件-行业趋势 `2109947639068291073` | 6 | 7 | 保留 6 + 新增 `batch_id` | `{site_id}` 模板名待确认 |
| sku详情T加1 `1912399248394670082` | 空 | 5 | 新增 5 | 有 |
| sku详情-隧道代理 `1912399248398864385` | 空 | 5 | 新增 5 | 有 |
| 商品评论评分T加1 `1919944833758777346` | 空 | 5 | 新增 5 | 有 |
| 商品评论评分 `1919944833762971650` | 空 | 5 | 新增 5 | 有 |
| 商品评论评分-闲时 `1912399489672007682` | 空 | 5 | 新增 5 | 有 |
| sku评论详情 `1947836276531646465` | 9（含重复别名） | 10 | 保留 7 + 新增 `site`（真实列）+ `frequency` 保留 + `batch_id` 保留 | 有（`site` 漏配） |
| sku评论详情-企业侧 `1976186044181762049` | 9（含重复别名） | 10 | 同上 | 有（`site` 漏配） |
| 店铺拓展-推荐接口 `2016441143801794561` | 7（含重复别名） | 9 | 保留 6 + 新增 `site` + `page_text` 待确认 | 有（`site` 漏配） |
| 站点的所有分类 `1919949880836083713` | 3 | 4 | 保留 3 + 新增 `batch_id` | 无 |
| 分类列表 `2082366000385626114` | 空 | 6 | 新增 6 | 有 |
| 获取新店铺字段(周度) `1919953096277610497` | 空 | 4 | 新增 4 | 有 |
| 获取旧店铺字段(月度) `1919952939600252930` | 空 | 4 | 新增 4 | 有 |
| 店铺列表T加1 `1912398414017581057` | 空 | 7 | 新增 7 | 有 |
| 店铺列表 `1912398414013386753` | 空 | 7 | 新增 7 | 有 |
| 拓展站点 `2082365161310916609` | 2 | 3 | 保留 2 + 新增 `batch_id` | 无 |

---

## 仓库核对

| 项目 | 值 |
| --- | --- |
| 本地仓库 | `D:/projects/Mercado` |
| 本地 origin | `https://1.14.197.109/webscraping/ecommerce/Mercado.git` |
| 平台 git_url | `https://10.0.0.184/webscraping/ecommerce/Mercado.git` |
| remote 核对结论 | **仅主机（1.14.197.109 vs 10.0.0.184）不同，仓库路径一致**（`/webscraping/ecommerce/Mercado.git`），视为同一仓库的不同访问入口，不构成阻塞 |
| 分支 | `master`，跟踪 `origin/master`，`git status -sb` 显示 `## master...origin/master [ahead 1]`（本地多 1 个未推送提交） |
| HEAD | `f54ce34e1c7dcc906cea2805b744487195b85546` `fix(mercado): 清除 SKU 详情残留的 http 字样并单独处理 Offer 域名` |
| working tree | 有未提交修改；**暂存区为空**（`git diff --cached` 无输出） |

未提交修改（分析一律以当前工作区为准）：

| 文件 | 状态 | 与本方案的关系 |
| --- | --- | --- |
| `spiders/bluewhale/sold_his.py` | M | 只改 `__main__` 里的 survey 示例和 `TOPIC`；不影响 `config` 的字段读取 |
| `spiders/bluewhale_sold_his.py` | D（删除） | 旧单文件版本被删除，行业趋势改由 `spiders/bluewhale/sold_his.py` 提供 |
| `spiders/category/categories.py` | M | `download` 增加 `"dormancy":[20,30]`；`__main__` survey 展开为 19 个站点；不影响 `config` 字段读取 |
| `spiders/category/category_list.py` | M | `Android` 的 `is_success` 改名 `_is_success` 并挂到 `after_request`；`survey_pipe=ppp`；**不新增/删除任何 seeds 字段读取** |
| `spiders/shop/base.py` | M | `before_put_seeds` 注释改为 `after_put_seeds` 并启用 `assemble_the_seeds`；`download.headers` 增加 `user-agent`。`assemble_the_seeds` 读 `j["shop_id"]`（`spiders/shop/base.py:126`）——**只经 `InfoNew`/`Base` 链生效，不影响 `Products`（店铺列表）** |
| `spiders/shop_list.py` | M | `download.headers` 打开 `'user-agent': '{ua}'` 和 `'x-app-version': '{mercado_version}'`（`spiders/shop_list.py:102,106`）；两者由 `set_ua`（`spiders/shop_list.py:375-381`）注入，见下文第 17/18 节 |
| `spiders/sku_detail.py` | M | `parse` 中 `all_features` 改为从 `unify_detail_content.bottom_sheet.components` 取；`__main__` 示例改 sku/proxy。不改变任何 seeds 字段读取，`sku_id` / `swa_level` / `try_count` / `seed_group_code` / `batch_id` 依赖不变 |

未跟踪目录（`.idea/`、`docs/`、`logs/`、`other_files/`、`spiders/MainThread/`、`utils/` 下临时脚本等）与种子字段无关。

### 种子表列（`ecommerce_mercadolibre_base_seed_fdc`，22 列，来自 `briefs/Mercado.json`）

```text
batch_id, seed_group_code, gen_uuid, shop_id, site, swa_level,
shop_label, sku_id, ct, frequency, is_rpa, comment, host_ip,
modify_at, url, country, comment_timestamp, shop_url, category_id,
num, cat_name, cat_name_cn
```

**没有** `page`、`page_no`、`page_size`、`offset`、`ua`、`mercado_version`、`try_count`、`proxy`、`page_text`、`create_time`、`is_make_up`、`$config`。任何带“不在表内”的标注都以这一行为准。

> 说明：`briefs/Mercado.json` 的 `table_columns` 注释列基本为空，表中只有 `gen_uuid`（“全字段拼接后计算得到的UUID”）和 `comment_timestamp`（“评论详情时间戳”）、`shop_url`（“店铺链接”）有注释。**`num` 无注释**，但从蓝鲸行业趋势 spider 使用看是“日期跨度天数”语义（`spiders/bluewhale/sold_his.py:34` 计算 `num` 送给 `stage/num`），是否在种子 SQL 里赋值待确认。

### 框架层公共依赖（对所有分组生效，后文不再逐条重复）

| 依赖 | 位置 | 说明 |
| --- | --- | --- |
| `AUTO_TOPIC=True` 用 `seed_group_code` 拼 topic | `depends/packages/storage.py:193-194` `get_topic`：`f"es_webscraping_sgc_{_seed_group_code}_{env}"` | **`seed_group_code` 为空的种子会被渲染成 `es_webscraping_sgc_None_prod`** |
| `add_seed_group_code_2_items` | `depends/packages/public.py:223-242` `items.request['seed_group_code']` | 从 seeds 转写 `seed_group_code` 到 Items |
| `put_batch_id` 兜底 | `depends/templates/v1.py:247,262,267,470-478` | 在 `before_put_seeds` / `before_save_status` 用 `self.batch_id` 给 seed `setdefault("batch_id", ...)`；所以 `batch_id` 不进平台字段配置也能有初值 |
| `$config` 取配置段 | `lego/core/spider/deploy.py:216-232,292` `load_config(index=seeds.get("$config", 0) or 0)` | 只有 `$config` 缺省即可；本仓库 download/parse 基本都是 1 套配置，**没有分组需要平台配 `$config` 常量别名** |
| mapping 缺字段填空串 | `lego/core/spider/deploy.py:410-415` 与 `lego/packages/make_request.py:5-25` → `lego/utils/universal.py:191-232`（`errors='fill'` 时 `base.setdefault(e.args[0], "")`） | 模板里出现但 seeds 缺失的 `{field}` 不会抛错，会**变成空字符串**，靠空串才暴露，需要字段配置补齐 |
| `parse` 只渲染一次 | `lego/core/spider/deploy.py:410-415` | `mapping` 用 `response.request.seeds` 渲染；`default` 里的 `{field}` 缺则变空串 |
| `int::` / `eval::` / `fmt` | `lego/utils/universal.py:203-232`（`re.search("!\S+?::")`、`template.split("::",1)` 后 `format(**base)`） | 本仓库只出现 `int::{shop_id}` 一处（`spiders/shop/expand.py:515`） |

### 全仓 seeds 读取总表（按模块，便于复核）

| 模块 | seeds 读取 | 说明 |
| --- | --- | --- |
| `templates/mercado.py:539` | `request.seeds.get("site")` | 共享模板 `update_headers`：`site` 不在 `SITE_LANGUAGE_MAPPING` 直接 `return True`（丢弃种子），并决定 `accept-language` |
| `templates/mercado.py:543` | `seed_group_code in ["1919953096277610497"]` | 判断新店铺分组做特殊分支 |
| `spiders/sku_detail.py` | `sku_id`、`swa_level`、`try_count`、`seed_group_code`、`batch_id` | 详见分组 5/6 |
| `spiders/sku_rate.py` | `sku_id`、`swa_level`、`seed_group_code`、`batch_id`、`try_count` | 详见分组 7/8/9 |
| `spiders/comment.py` | `sku_id`、`swa_level`、`frequency`、`comment_timestamp`、`offset`、`site`、`site_id`、`seed_group_code`、`batch_id`、`ct`（仅配置示例） | 详见分组 10/11 |
| `spiders/shop/expand.py` `Recommend` | `sku_id`、`shop_id`、`site_id`、`page`、`page_text`、`seed_group_code`、`batch_id` | 详见分组 12 |
| `spiders/category/categories.py` `CategoryNew` | `site`、`batch_id`、`site_id`（输出） | 详见分组 13 |
| `spiders/category/category_list.py` `Android` | `site`、`category_id`、`page`、`page_size`、`offset`、`swa_level`、`seed_group_code`、`batch_id`、`scrape_time`、`ua`、`mercado_version` | 详见分组 14 |
| `spiders/shop/info_new.py` `InfoNewV1` | `shop_id`、`site`、`page`、`offset`、`ua`、`mercado_version`、`seed_group_code`、`batch_id` | 详见分组 15/16 |
| `spiders/shop_list.py` `Products` | `shop_id`、`site`、`shop_url`、`comment`、`page`、`offset`、`page_size`、`seed_retry`、`incomplete_retry`、`count`、`ua`、`mercado_version`、`seed_group_code`、`batch_id` | 详见分组 17/18 |
| `spiders/bluewhale/items_search.py` | `site`、`category_id`、`page_no`、`seed_group_code`、`batch_id` | 详见分组 1 |
| `spiders/bluewhale/top_brand.py` | `site`、`category_id`、`cat_name`、`cat_name_cn`、`seed_group_code`、`batch_id` | 详见分组 2 |
| `spiders/bluewhale/sold_his.py` | `site`/`site_id`（模板名混用，待确认）、`category_id`、`num`、`cat_name`、`cat_name_cn`、`seed_group_code` | 详见分组 4 |
| `spiders/category/from_bluewhale.py` | `site`、`batch_id`、`seed_group_code` | 详见分组 3 |
| `spiders/site_info.py` | 不读 seeds（`batch_id` 仅来自 mapping 的 `self.batch_id`） | 详见分组 19 |
| `spiders/shop/base.py:119-127` `assemble_the_seeds` | `j["shop_id"]` | 只在 `after_put_seeds` 事件、且只在 `InfoNew`/`Base` 链（非 `Products`）上生效 |
| `spiders/shop/base.py:35` `download.url` | `{shop_id}` | `InfoNew` 链；`Info` 月度同理 |
| `spiders/shop/hit.py`、`spiders/sku_detail_test.py`、`spiders/search.py`、`spiders/sku_detail_old.py` 等 | 不参与 19 个分组 | 撞库为 `auto_increment`、监控不走种子分组；`search.py` 非在线分组 |

---

## 1. 【Lanjing】商品模块-品类列表 `Mercadolibre_monthly`（seedId `2117802924637212674`）

- 调度：`【mercado】蓝鲸插件-普通商品列表`，`schedule_run_flag = 1`（启用）
- 结果表：`webscraping_ecommerce_mercado_lanjing_category_list_monthly`
- spider：`spiders/bluewhale/items_search.py` → `ItemsSearch`（`items_search.py:160`，`BATCH_ID_ALIAS = "weekly"`、`AUTO_TOPIC = True`）

### 当前平台配置

```json
[]
```

### 代码依赖定位

| 种子字段 | 代码位置 | 关键片段 | 是否已配置 |
| --- | --- | --- | --- |
| `site` | `items_search.py:259` | `site_id=seeds.get("site") or DEFAULT_SITE_ID` | 无 |
| `category_id` | `items_search.py:260` | `category_id=seeds.get("category_id") or DEFAULT_CATEGORY_ID` | 无 |
| `page_no` | `items_search.py:261, 354` | `page_no=seeds.get("page_no") or 1`；`set_sort` 里 `int(items.request.seeds.get("page_no", 1))` | 无 |
| `page_no`（翻页写回） | `items_search.py:331-336` | `self.put_seeds(seeds={**seeds, "page_no": int(seeds.get("page_no", 0)) + 1})` | 无 |
| `page_no`（`turn_page` 的 `__key__`） | `items_search.py:510-523` | `"__key__": "page_no"`（`items_search.py:522`）、`"action": "yield"`（`items_search.py:520`） | 无 |
| `seed_group_code` | `items_search.py:143` | `"seed_group_code": response.request.seeds.get("seed_group_code")`（QC 日志，`items_search.py:143`）；`parse.mapping` `{"seed_group_code": {"default": "{seed_group_code}"}}`（`items_search.py:471`） | 无 |
| `batch_id` | `items_search.py:388-391` | `init.mapping` 用 `{"default": self.batch_id, "factory": self.batch_id}`（`items_search.py:388-391`）；`items_search.py:148` QC `"batch_id": self.batch_id` | 无 |

`download` 段（`items_search.py:392-433`）：`url` 是常量 `ITEMS_SEARCH_URL`，`json` 是 `build_items_search_payload()` 的常量结果，**没有 `{field}` 模板**；真正填参数在 `prepare_request`（`items_search.py:257-266`），读的就是上面表的 `site` / `category_id` / `page_no`，**并且 `site` / `category_id` 缺省会静默默认成 `MLB` / `MLB1055`**：如果种子表 `site` 没下发，整批分组都会变成巴西手机类目。这是本分组最隐蔽的错，所以虽然代码写得像“可选”，字段配置必须带上。
`parse` mapping（`items_search.py:463-472`）只有 `{batch_id}` / `{category_id}` / `{page_no}` / `{seed_group_code}`；`{category_id}` 输出到 `seed_category_id`。`rules` 里的 `sku_id/product_id/title/url/...` 是业务输出字段，不是种子字段。
`init` 里被注释掉的 `engine: [{...}]`（`items_search.py:362-381`）是**手工造种的等价样本**，明确写了 `site`、`category_id`、`page_no`、`batch_id`、`seed_group_code`：说明在线种子表就应该是这几列。另注释里的 `load_date` / `all_label` 在 `prepare_request` 里已被常量替代（`load_date` 改为运行时算 7 天前，`all_label` 注释掉），**不要把 `load_date`/`all_label` 加回字段配置**。

### 建议完整字段列表

```json
[
  {"fieldName": "site", "fieldAliasName": ""},
  {"fieldName": "category_id", "fieldAliasName": ""},
  {"fieldName": "page_no", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "batch_id", "fieldAliasName": ""},
  {"fieldName": "ct", "fieldAliasName": ""}
]
```

### 逐项修改动作

| fieldName | fieldAliasName | 动作 | 修改原因与代码依据 |
| --- | --- | --- | --- |
| `site` | `""` | 新增 | `items_search.py:259` 直接读；缺省变 `MLB`，会把其它站点种子全查成巴西。`items_search.py:396/399` 的构建函数还会校验 `category_id` 必须与 `site_id` 同站点前缀（`items_search.py:39-40`） |
| `category_id` | `""` | 新增 | `items_search.py:260` 直接读；缺省变 `MLB1055`。且 `parse.mapping` `items_search.py:461` 的 `{category_id}` 在缺失时会渲染成空串（`errors='fill'`） |
| `page_no` | `""` | 新增 | `items_search.py:261,354,514` 三个位置都读；`turn_page` 以 `page_no` 为 `__key__` 翻页。**不在 22 列内**（见待确认 1） |
| `seed_group_code` | `""` | 新增 | `items_search.py:143` QC 取值、`items_search.py:471` mapping + `AUTO_TOPIC=True`（`storage.py:193-194`） |
| `batch_id` | `""` | 新增 | `init.mapping` 有兜底（`items_search.py:388-391`），但 `batch_id` 也写进了 `parse.mapping`（`items_search.py:466`）和 `row_keys`（`items_search.py:479`）；补上避免平台下发批次与 `self.batch_id` 不一致时两套批号打架 |
| `ct` | `""` | 新增 | 平台通用排序列（其他分组配置也有），种子任务优先级用；spider 不读 |

### 已核对但不加的字段

`shop_id`/`sku_id`/`swa_level`/`frequency`/`comment_timestamp`/`shop_url`/`cat_name`/`cat_name_cn`/`country`/`url`/`num`/`gen_uuid`/`host_ip`/`modify_at`：`items_search.py` 不读；`load_date`/`all_label`：代码已常量化/注释（见上）。

---

## 2. 【Lanjing】行业模块-topbrand `Mercadolibre_monthly`（seedId `2128003632925782017`）

- 调度：`【mercado】蓝鲸插件-行业趋势top100品牌`，`schedule_run_flag = 1`
- 结果表：`webscraping_ecommerce_mercado_lanjing_topbrand_monthly`
- spider：`spiders/bluewhale/top_brand.py` → `BluewhaleTopBrand`（`top_brand.py:31`，`AUTO_TOPIC = True`）

### 当前平台配置

```json
[
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "site", "fieldAliasName": ""},
  {"fieldName": "category_id", "fieldAliasName": ""},
  {"fieldName": "cat_name_cn", "fieldAliasName": ""},
  {"fieldName": "cat_name", "fieldAliasName": ""}
]
```

### 代码依赖定位

| 种子字段 | 代码位置 | 关键片段 | 是否已配置 |
| --- | --- | --- | --- |
| `site` | `top_brand.py:75` | `build_top_brand_payload(seeds["site"], seeds["category_id"])` —— 用**下标**读取，缺了会 `KeyError` | 有 |
| `site` | `top_brand.py:126` | `"json": {"siteId": "{site}", "categoryId": "{category_id}", ...}` | 有 |
| `category_id` | `top_brand.py:75`、`top_brand.py:126`、`top_brand.py:171` | `prepare_request` 下标读 + download 模板 + `parse.mapping` `{"category_id": {"default": "{category_id}"}}` | 有 |
| `cat_name` | `top_brand.py:172` | `parse.mapping` `{"default": "{cat_name}"}` → 输出 `cat_name` | 有 |
| `cat_name_cn` | `top_brand.py:173` | `parse.mapping` `{"default": "{cat_name_cn}"}` → 输出 `cat_name_cn` | 有 |
| `seed_group_code` | `top_brand.py:174` | `parse.mapping` `{"default": "{seed_group_code}"}`；`top_brand.py:35` `AUTO_TOPIC` | 有 |
| `batch_id` | `top_brand.py:116` | `init.mapping` `{"batch_id": {"default": self.batch_id, "factory": self.batch_id}}`；`row_keys` 含 `batch_id`（`top_brand.py:183`） | 无 |

`download` 段只有 1 条（`top_brand.py:120-141`）：`url` 为常量 `TOP_LIST_URL`，`json` 是 `{siteId/categoryId/type/size}`，其中 `{site}`、`{category_id}` 是模板；`headers` 全字面量。
`parse` 段：`rules` 是业务输出字段（`category_name`/`brand_name`/...），不是种子字段；`mapping` 就上面 5 个。
`events`：`before_request` 是 `get_svg_text` / `prepare_request`（读 `seeds["site"]`、`seeds["category_id"]`），`after_request` 是 `decode_response`（不读 seeds 字段）、`is_success`。无 `factory`/`fmt`/`eval::`/`int::`。

### 建议完整字段列表

```json
[
  {"fieldName": "site", "fieldAliasName": ""},
  {"fieldName": "category_id", "fieldAliasName": ""},
  {"fieldName": "cat_name", "fieldAliasName": ""},
  {"fieldName": "cat_name_cn", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "batch_id", "fieldAliasName": ""}
]
```

### 逐项修改动作

| fieldName | fieldAliasName | 动作 | 修改原因与代码依据 |
| --- | --- | --- | --- |
| `site` | `""` | 保留 | `top_brand.py:75,126` |
| `category_id` | `""` | 保留 | `top_brand.py:75,126,171` |
| `cat_name` | `""` | 保留 | `top_brand.py:172` |
| `cat_name_cn` | `""` | 保留 | `top_brand.py:173` |
| `seed_group_code` | `""` | 保留 | `top_brand.py:174` + `AUTO_TOPIC` |
| `ct` | `""` | 保留 | 平台通用列；spider 不读，保持现状 |
| `batch_id` | `""` | 新增（加固） | `top_brand.py:116` 已有 init mapping 兜底；`row_keys` 含 `batch_id`（`top_brand.py:183`）。补进字段配置让平台下发批次与 `self.batch_id` 同源 |

### 已核对但不加的字段

`num`：soldHis 才用（`sold_his.py:105`），topList 不用；`shop_id`/`sku_id`/`swa_level`/`frequency`/`comment_timestamp`/`shop_url`/`city` 等：不读。`cat_name`/`cat_name_cn` 不属结果表业务字段而是种子透传字段（`top_brand.py:172-173`），保留是对的。

---

## 3. 【Lanjing】行业模块-品类信息 `Mercadolibre_monthly`（seedId `2109916667630354434`）

- 调度：`【mercado】蓝鲸插件-分类信息`，`schedule_run_flag = 1`
- 结果表：`webscraping_ecommerce_mercado_lanjing_category_info_monthly`
- spider：`spiders/category/from_bluewhale.py` → `CategoryInfo`（`from_bluewhale.py:14`，`AUTO_TOPIC = True`）

### 当前平台配置

```json
[
  {"fieldName": "site", "fieldAliasName": ""},
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""}
]
```

### 代码依赖定位

| 种子字段 | 代码位置 | 关键片段 | 是否已配置 |
| --- | --- | --- | --- |
| `site` | `from_bluewhale.py:79` | `URL_TEMPLATE = "https://xp-files.lingdongsz.com/json/category_{site}.min.json.gz"` | 有 |
| `site` | `from_bluewhale.py:87` | `parse.mapping` `{"site": {"default": "{site}"}}` | 有 |
| `batch_id` | `from_bluewhale.py:88` | `parse.mapping` `{"batch_id": {"default": "{batch_id}"}}` | 无 |
| `batch_id` | `from_bluewhale.py:74` | `init.mapping` `{"batch_id": {"default": self.batch_id}}` | 无 |
| `seed_group_code` | `from_bluewhale.py:89` | `parse.mapping` `{"seed_group_code": {"default": "{seed_group_code}"}}`；`row_keys` 含 `seed_group_code`（`from_bluewhale.py:110`） | 有 |

`download` 只有 1 条（`from_bluewhale.py:77-82`）：GET 常量模板 URL，无 headers 模板。
`parse` 是 `self.parse_leaf_categories` 函数引擎（`from_bluewhale.py:55-72`），`rules` 空，`mapping` 3 个字段（`site`/`batch_id`/`seed_group_code`）。
`events`：`after_request` → `prepare_response`，不读 seeds。

### 建议完整字段列表

```json
[
  {"fieldName": "site", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "batch_id", "fieldAliasName": ""}
]
```

### 逐项修改动作

| fieldName | fieldAliasName | 动作 | 修改原因与代码依据 |
| --- | --- | --- | --- |
| `site` | `""` | 保留 | `from_bluewhale.py:79,87` |
| `seed_group_code` | `""` | 保留 | `from_bluewhale.py:89,110` + `AUTO_TOPIC` |
| `ct` | `""` | 保留 | 平台通用列；spider 不读 |
| `batch_id` | `""` | 新增（加固） | `from_bluewhale.py:88` 有模板 `{batch_id}`、`from_bluewhale.py:74` init mapping 兜底；`row_keys` 含 `batch_id`（`from_bluewhale.py:102`） |

### 已核对但不加的字段

`category_id`/`cat_name`/`cat_name_cn`/`num`/`shop_id`/`sku_id`/`swa_level` 等：`from_bluewhale.py` 不读。注意 `parse_leaf_categories` 输出 `cat_id`/`cat_name`/`cat_name_cn`/`cat1_id`... 是**输出字段**，不要当种子字段。

---

## 4. 【Lanjing】行业模块-行业趋势 `Mercadolibre_monthly`（seedId `2109947639068291073`）

- 调度：`【mercado】蓝鲸插件-行业趋势`，`schedule_run_flag = 1`
- 结果表：`webscraping_ecommerce_mercado_lanjing_industry_trend_monthly`
- spider：`spiders/bluewhale/sold_his.py` → `BluewhaleSoldHis`（`sold_his.py:59`，`AUTO_TOPIC = True`）
- 注意：顶层 `spiders/bluewhale_sold_his.py` 在工作区已删除（`git status` 显示 ` D`），平台入口需确认指向 `spiders.bluewhale.sold_his.BluewhaleSoldHis`。

### 当前平台配置

```json
[
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "site", "fieldAliasName": ""},
  {"fieldName": "category_id", "fieldAliasName": ""},
  {"fieldName": "cat_name", "fieldAliasName": ""},
  {"fieldName": "cat_name_cn", "fieldAliasName": ""}
]
```

### 代码依赖定位

| 种子字段 | 代码位置 | 关键片段 | 是否已配置 |
| --- | --- | --- | --- |
| `site` | `sold_his.py:103-105` | `seeds = request.seeds.copy()`；`build_sold_his_payload(seeds["site"], seeds["category_id"], seeds.get("num"))` —— **下标读 `site`、`category_id`** | 有（`site`） |
| `site` | `sold_his.py:201` | `parse.mapping` `{"site": {"default": "{site}"}}` | 有 |
| `site_id`（**模板名**） | `sold_his.py:176` | `"json": {"url": SOLD_HIS_PATH, "siteId": "{site_id}", "categoryId": "{category_id}"}` | **无独立 `site_id` 列，见下方“模板名冲突”** |
| `category_id` | `sold_his.py:105`、`sold_his.py:176`、`sold_his.py:202` | 函数参数 + download 模板 + parse mapping | 有 |
| `num` | `sold_his.py:105` | `build_sold_his_payload(... seeds.get("num"))`；`sold_his.py:25-38` 计算日期跨度 `num` | 无（表内有 `num` 列，语义为天数跨度） |
| `cat_name` | `sold_his.py:203` | `parse.mapping` `{"default": "{cat_name}"}` | 有 |
| `cat_name_cn` | `sold_his.py:204` | `parse.mapping` `{"default": "{cat_name_cn}"}` | 有 |
| `seed_group_code` | `sold_his.py:205` | `parse.mapping` `{"default": "{seed_group_code}"}`；`AUTO_TOPIC` | 有 |
| `batch_id` | `sold_his.py:161-165` | `init.mapping` `{"batch_id": {"default": self.batch_id, "factory": self.batch_id}}`；`row_keys` 含 `batch_id`（`sold_his.py:214`） | 无 |

### 模板名冲突（重要）

`sold_his.py` 内部自相矛盾：

- `prepare_request` 读 `seeds["site"]`（`sold_his.py:105`）——列 `site`，当前配置**有**。
- `download.json` 写 `"{site_id}"`（`sold_his.py:176`）——模板名 `site_id`，当前配置**没有**；而 `site_id` 也不在种子表 22 列里，所以**不能通过平台字段配置配出 `site_id`**。
- 后果：`config2request` 渲染时 `{site_id}` 触发 `errors='fill'` → 请求体 `siteId` 变空字符串（`lego/packages/make_request.py:5-25`、`lego/utils/universal.py:191-232`），但 `prepare_request` 随后会**整体覆盖** `request.json`（`sold_his.py:103-106` 用 `build_sold_his_payload` 重写），所以运行时实际发出的是 `seeds["site"]` 的值，**`{site_id}` 模板目前是死模板**。
- 因此字段配置**不必**为 `site_id` 造别名；只需要在「待确认」里记一笔：建议后续代码把 `sold_his.py:176` 的 `{site_id}` 改成 `{site}`，保持和 `top_brand.py:126` 一致。

### 建议完整字段列表

```json
[
  {"fieldName": "site", "fieldAliasName": ""},
  {"fieldName": "category_id", "fieldAliasName": ""},
  {"fieldName": "cat_name", "fieldAliasName": ""},
  {"fieldName": "cat_name_cn", "fieldAliasName": ""},
  {"fieldName": "num", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "batch_id", "fieldAliasName": ""},
  {"fieldName": "ct", "fieldAliasName": ""}
]
```

### 逐项修改动作

| fieldName | fieldAliasName | 动作 | 修改原因与代码依据 |
| --- | --- | --- | --- |
| `site` | `""` | 保留 | `sold_his.py:105,201` |
| `category_id` | `""` | 保留 | `sold_his.py:105,176,202` |
| `cat_name` | `""` | 保留 | `sold_his.py:203` |
| `cat_name_cn` | `""` | 保留 | `sold_his.py:204` |
| `seed_group_code` | `""` | 保留 | `sold_his.py:205` + `AUTO_TOPIC` |
| `ct` | `""` | 保留 | 平台通用列 |
| `num` | `""` | **新增（推荐）** | `sold_his.py:105` `seeds.get("num")`；有值就作为请求 `num`，无值则 `build_sold_his_payload` 用“2023-09-01 至今天数”兜底（`sold_his.py:31-34`）。表内有 `num` 列；如果线上种子的 `num` 为空，效果就是兜底值，不报错。**是否真要带出取决于种子 SQL 是否给 `num` 赋值，见待确认 3** |
| `batch_id` | `""` | 新增（加固） | `sold_his.py:161-165` 有兜底、`row_keys` 含 `batch_id`（`sold_his.py:214`） |

### 已核对但不加的字段

`site_id`：表内没有、模板也是死模板，**不为它造别名**；`shop_id`/`sku_id`/`swa_level`/`frequency`/`comment_timestamp`/`shop_url`/`country`/`url`/`gen_uuid`/`host_ip`/`modify_at`：不读。

---

## 5. 【Mercado】SKU总销爬取-T+1 `Mercadolibre_weekly`（seedId `1912399248394670082`）

- 调度：`【mercado】sku详情T加1`，`schedule_run_flag = 0`（由清洗触发）
- 结果表：`webscraping_ecommerce_mercado_sku_detail_weekly`、`..._sku_detail_standard_qc`、`..._sku_attrs_weekly`
- spider：`spiders/sku_detail.py` → `InfoV2`（`sku_detail.py:20`，`BATCH_ID_ALIAS = 'weekly'`、`AUTO_TOPIC = True`）

### 当前平台配置

```json
[]
```

### 代码依赖定位

| 种子字段 | 代码位置 | 关键片段 | 是否已配置 |
| --- | --- | --- | --- |
| `sku_id` | `sku_detail.py:100` | `'url': self.Url.sku_info` → `templates/mercado.py:224` `'https://frontend.mercadolibre.com/products/{sku_id}'` | 无 |
| `sku_id` | `sku_detail.py:205` | `site_id = request.params["site_id"] = request.seeds.get("sku_id")[:3]`（`_set_ua` 里取前缀当站点码） | 无 |
| `sku_id` | `sku_detail.py:75, 237, 271, 381` | 日志/`item_id`（`response.request.seeds['sku_id']` 下标读） | 无 |
| `swa_level` | `sku_detail.py:360, 383` | `mapping` `'swa_level': {'default': response.request.seeds.get("swa_level")}`；`item_id` 那行 `'swa_level': response.request.seeds['swa_level']`（**下标读**，缺 `swa_level` 会 `KeyError`） | 无 |
| `seed_group_code` | `sku_detail.py:158, 253, 361` | QC 日志 `"seed_group_code": response.request.seeds.get("seed_group_code")`；`is_offer = str(seed_group_code) == "2001214495657676801"`（`sku_detail.py:254`）；`mapping` `'seed_group_code': {'default': seed_group_code}`（`sku_detail.py:361`） | 无 |
| `batch_id` | `sku_detail.py:159` | QC 日志 `"batch_id": response.request.seeds.get("batch_id")`；output `batch_id` 用 `self.batch_id`（`sku_detail.py:357`） | 无 |
| `try_count` | `sku_detail.py:236,242,250,413` | `if response.request.seeds['try_count'] >= 5` —— **下标读**；`response.request.seeds['try_count'] += 1` 多次 | 无（`init.mapping` 给默认 0） |

`download` 段（`sku_detail.py:98-132`）：`url` 走 `Url.sku_info` 模板里的 `{sku_id}`；`headers['x-deeplink']` 也含 `{sku_id}`（`sku_detail.py:106`，启用的是 `items-core` 版本，被注释的是 `products` 版本见 `sku_detail.py:107`）。`headers` 里没有其它 `{field}`。无 `params` 模板、无 `body`/`json`。
`init.mapping`（`sku_detail.py:93-95`）：只有 `'try_count': {"default": 0}`。
`events.before_request`：`_set_ua`（读 `sku_id`，`sku_detail.py:205`）+ `set_tunnel_proxy`（不读 seeds）；`after_request`：`handle_418_and_qc`（读 `sku_id`/`swa_level`/`frequency`/`seed_group_code`/`batch_id`） + `is_success`（`__callback__` 用 `response.request.seeds.get("sku_id")`）。
`parse` 是自定义 `self.parse`（`sku_detail.py:234-421`），用 `response.request.seeds[...]` 读，见上表。

### 建议完整字段列表

```json
[
  {"fieldName": "sku_id", "fieldAliasName": ""},
  {"fieldName": "swa_level", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "batch_id", "fieldAliasName": ""},
  {"fieldName": "ct", "fieldAliasName": ""}
]
```

### 逐项修改动作

| fieldName | fieldAliasName | 动作 | 修改原因与代码依据 |
| --- | --- | --- | --- |
| `sku_id` | `""` | 新增 | `sku_detail.py:100` URL 模板 + `sku_detail.py:205` 取 `[:3]`；下标读（`sku_detail.py:237,381`）缺了直接崩 |
| `swa_level` | `""` | 新增 | `sku_detail.py:383` `response.request.seeds['swa_level']` 下标读；`sku_detail.py:360` mapping；`sku_detail.py:151` QC |
| `seed_group_code` | `""` | 新增 | `sku_detail.py:253` 取它判 `is_offer`（`sku_detail.py:254`）；`AUTO_TOPIC` 同时需要 |
| `batch_id` | `""` | 新增 | `sku_detail.py:159` QC；`row_keys` 含 `batch_id`（`sku_detail.py:138`、`sku_detail.py:405`） |
| `ct` | `""` | 新增 | 平台通用排序列；spider 不读 |

### 已核对但不加的字段

`try_count`：不在 22 列内；`init.mapping` 已有默认 0（`sku_detail.py:94`），**不需要平台字段**（如果平台不允许非表列也无关）——但要留意 `parse` 用下标读，若 seeds_group 引擎不叠加 init mapping，需代码侧改成 `.get("try_count", 0)`，属代码问题不是字段配置问题（记待确认 4）。
`proxy`：`handle_418_and_qc` 写 `proxy: clash` 再 `put_seeds` 回队列（`sku_detail.py:174-182`），属于运行时自造字段，不来自种子表，**不要配**。
`frequency`：只在 QC 日志读（`sku_detail.py:151`），工程上可配可不配；当前为空配置，建议随 `sku_id` 一起补更好看，但非硬依赖 —— 归到待确认 5，不写进保守建议。
`site`：本模块 `site` 用的是 `sku_id[:3]`（`sku_detail.py:205`），**不需要真实 `site` 列，也不要造别名**。

---

## 6. 【Mercado】SKU总销爬取-常规 `Mercadolibre_weekly`（seedId `1912399248398864385`）

- 调度：`【mercado】sku详情-隧道代理`，`schedule_run_flag = 1`
- 结果表：同分组 5
- spider：`spiders/sku_detail.py` → `InfoV2`（同一 `InfoV2`，只是调度参数不同：`tunnel_proxy`/`proxy_supplier`/`has_clash`）

### 当前平台配置

```json
[]
```

### 代码依赖定位

与分组 5 完全一致（同一 `InfoV2.config`，`sku_detail.py:20-421`）。差异只在调度参数：`__main__` 示例里 `seed_group_code = "1912399248398864385"`（`sku_detail.py:477`）、`proxy_supplier="iproyal"`、`has_clash=True`，这些都是 spider 实例参数而不是种子字段。`sku_detail.py:143-195` 的 `proxy` 相关逻辑（`handle_418_and_qc`、`_change_proxy`）读的是 `seed.get("proxy")`，同样不来自种子表。

### 建议完整字段列表

```json
[
  {"fieldName": "sku_id", "fieldAliasName": ""},
  {"fieldName": "swa_level", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "batch_id", "fieldAliasName": ""},
  {"fieldName": "ct", "fieldAliasName": ""}
]
```

### 逐项修改动作

| fieldName | fieldAliasName | 动作 | 修改原因与代码依据 |
| --- | --- | --- | --- |
| `sku_id` | `""` | 新增 | 同分组 5（`sku_detail.py:100,205,237,381`） |
| `swa_level` | `""` | 新增 | 同分组 5（`sku_detail.py:360,383`） |
| `seed_group_code` | `""` | 新增 | 同分组 5（`sku_detail.py:158,253,361`） |
| `batch_id` | `""` | 新增 | 同分组 5（`sku_detail.py:159`） |
| `ct` | `""` | 新增 | 平台通用排序列 |

### 已核对但不加的字段

同分组 5。

---

## 7. 【Mercado】SKU评论人数补爬-T+1 `Mercadolibre_weekly`（seedId `1919944833758777346`）

- 调度：`【Mercado】商品评论评分T加1`，`schedule_run_flag = 0`（清洗触发）
- 结果表：`webscraping_ecommerce_mercado_sku_detail_weekly`、`..._sku_detail_standard_qc`
- spider：`spiders/sku_rate.py` → `InfoV4`（`sku_rate.py:150`，`BATCH_ID_ALIAS = 'weekly'`、`AUTO_TOPIC = True`）

### 当前平台配置

```json
[]
```

### 代码依赖定位

| 种子字段 | 代码位置 | 关键片段 | 是否已配置 |
| --- | --- | --- | --- |
| `sku_id` | `sku_rate.py:240` | `"url": "{site}noindex/catalog/reviews/{sku_id}?noIndex=true&access=view_all&modal=true"` | 无 |
| `sku_id` | `sku_rate.py:290, 317` | `parse.mapping` `{"sku_id": {"default": "{sku_id}"}}`；`record_qc` `"seed_id": seed.get("sku_id")`（`sku_rate.py:317`） | 无 |
| `sku_id` | `sku_rate.py:331` | `"country": seed.get("sku_id")[:3]` | 无 |
| `site` | `sku_rate.py:240` | URL 模板（**缺省变空串**） | 无 |
| `site` | `sku_rate.py:214-234`（`init.mapping`） | `'site': {"factory": lambda x: {...站点域名映射...}[x]}` —— **需要有 `site` 才能映射成域名** | 无 |
| `swa_level` | `sku_rate.py:291` | `parse.mapping` `{"swa_level": {"default": "{swa_level}"}}` | 无 |
| `seed_group_code` | `sku_rate.py:292, 324` | `parse.mapping` `{"seed_group_code": {"default": "{seed_group_code}"}}`；`record_qc` | 无 |
| `batch_id` | `sku_rate.py:325` | `record_qc` `"batch_id": response.request.seeds.get("batch_id")`；`row_keys` 含 `batch_id`（`sku_rate.py:302`） | 无 |
| `try_count` | `sku_rate.py:213` | `init.mapping` `'try_count': {"default": 0}`；`record_qc` 无读 | 无（可选） |

`download` 段（`sku_rate.py:239-252`）：`url` 含 `{site}`、`{sku_id}` 两处模板；`headers` 全字面量（`user-agent` 是 `fake_useragent` 随机值、`viewport-width` 是随机数）；无 `params`/`body`/`json`。
`parse` 段（`sku_rate.py:272-295`）：`jsonp` 引擎；`rules` 是业务输出（`review_with_comment_count`/`review_count`/`rating`）；`mapping` 就是上面 3 个模板。
`events.before_request` 是空列表（`sku_rate.py:195-199` 没有 `before_request` 键）——**本模块不走 `templates/mercado.py:539` 的 `update_headers`，`site` 只在 URL 模板和 `init.mapping` 里用**。
`events.after_request` → `record_qc`（读 `sku_id`/`swa_level`/`frequency`/`seed_group_code`/`batch_id`）；`before_pipline` → `pip_items`（不读 seeds，只 print）。

### 建议完整字段列表

```json
[
  {"fieldName": "sku_id", "fieldAliasName": ""},
  {"fieldName": "site", "fieldAliasName": ""},
  {"fieldName": "swa_level", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "batch_id", "fieldAliasName": ""},
  {"fieldName": "ct", "fieldAliasName": ""}
]
```

### 逐项修改动作

| fieldName | fieldAliasName | 动作 | 修改原因与代码依据 |
| --- | --- | --- | --- |
| `sku_id` | `""` | 新增 | `sku_rate.py:240,290,317,331` |
| `site` | `""` | 新增 | `sku_rate.py:240` URL 模板 `{site}` + `sku_rate.py:214-234` `init.mapping` 需要原始 `site`（站点码如 `MLB`）映射成域名；**不是 `site_id`，也不是 `sku_id` 别名**，必须真实 `site` 列 |
| `swa_level` | `""` | 新增 | `sku_rate.py:291` |
| `seed_group_code` | `""` | 新增 | `sku_rate.py:292,324` + `AUTO_TOPIC` |
| `batch_id` | `""` | 新增 | `sku_rate.py:325`；`row_keys` 含 `batch_id` |
| `ct` | `""` | 新增 | 平台通用排序列 |

### 已核对但不加的字段

`frequency`：`record_qc` 读（`sku_rate.py:320`），但非硬依赖；归待确认 5。`try_count`：`init.mapping` 兜底（`sku_rate.py:213`），不在表内，不加。`site_id`：代码不读（`record_qc` 的 `country` 用 `sku_id[:3]`，`sku_rate.py:331`），**不要造 `site_id` 别名**。

---

## 8. 【Mercado】SKU评论人数补爬-常规 `Mercadolibre_weekly`（seedId `1919944833762971650`）

- 调度：`【Mercado】商品评论评分`，`schedule_run_flag = 0`
- 结果表：同分组 7
- spider：`spiders/sku_rate.py` → `InfoV4`

### 当前平台配置

```json
[]
```

### 代码依赖定位

与分组 7 完全一致（同一 `InfoV4.config`，`sku_rate.py:150-378`）。`__main__` 里的 `queue_name="ACQ_SEED:mercadolibre:1919944833762971650:..."`（`sku_rate.py:370`）只是被注释的调试示例。分组 ID 只作为 `TOPIC` / 队列名的一部分，不是 seed 字段。

### 建议完整字段列表

```json
[
  {"fieldName": "sku_id", "fieldAliasName": ""},
  {"fieldName": "site", "fieldAliasName": ""},
  {"fieldName": "swa_level", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "batch_id", "fieldAliasName": ""},
  {"fieldName": "ct", "fieldAliasName": ""}
]
```

### 逐项修改动作

| fieldName | fieldAliasName | 动作 | 修改原因与代码依据 |
| --- | --- | --- | --- |
| `sku_id` | `""` | 新增 | 同分组 7 |
| `site` | `""` | 新增 | 同分组 7 |
| `swa_level` | `""` | 新增 | 同分组 7 |
| `seed_group_code` | `""` | 新增 | 同分组 7 |
| `batch_id` | `""` | 新增 | 同分组 7 |
| `ct` | `""` | 新增 | 平台通用排序列 |

### 已核对但不加的字段

同分组 7。

---

## 9. 【Mercado】SKU评论人数补爬-闲时 `Mercadolibre_weekly`（seedId `1912399489672007682`）

- 调度：`【Mercado】商品评论评分-闲时`，`schedule_run_flag = 0`
- 结果表：同分组 7
- spider：`spiders/sku_rate.py` → `InfoV4`

### 当前平台配置

```json
[]
```

### 代码依赖定位

与分组 7/8 完全一致。`InfoV4.__init__` 读 `self.seed_level = self.from_settings("seed_level", "9999")`（`sku_rate.py:156-158`）是 spider 设置项，不是种子字段；调度传 `seed_level="leisure"`（见 `sku_rate.py:371` 注释）即区分闲时，与种子表字段无关。

### 建议完整字段列表

```json
[
  {"fieldName": "sku_id", "fieldAliasName": ""},
  {"fieldName": "site", "fieldAliasName": ""},
  {"fieldName": "swa_level", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "batch_id", "fieldAliasName": ""},
  {"fieldName": "ct", "fieldAliasName": ""}
]
```

### 逐项修改动作

| fieldName | fieldAliasName | 动作 | 修改原因与代码依据 |
| --- | --- | --- | --- |
| `sku_id` | `""` | 新增 | 同分组 7 |
| `site` | `""` | 新增 | 同分组 7 |
| `swa_level` | `""` | 新增 | 同分组 7 |
| `seed_group_code` | `""` | 新增 | 同分组 7 |
| `batch_id` | `""` | 新增 | 同分组 7 |
| `ct` | `""` | 新增 | 平台通用排序列 |

### 已核对但不加的字段

同分组 7。`seed_level` 不是种子字段。

---

## 10. 【Mercado】SKU评论详情爬取 `Mercadolibre_weekly`（seedId `1947836276531646465`）

- 调度：`【mercado】sku评论详情`，`schedule_run_flag = 0`
- 结果表：`webscraping_ecommerce_mercado_sku_comment_v2_weekly`、`..._sku_comment_standard_qc`
- spider：`spiders/comment.py` → `Comment`（`comment.py:20`，`BATCH_ID_ALIAS = 'weekly'`、`AUTO_TOPIC = True`）

### 当前平台配置

```json
[
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "batch_id", "fieldAliasName": ""},
  {"fieldName": "sku_id", "fieldAliasName": ""},
  {"fieldName": "swa_level", "fieldAliasName": ""},
  {"fieldName": "frequency", "fieldAliasName": ""},
  {"fieldName": "comment_timestamp", "fieldAliasName": ""},
  {"fieldName": "sku_id", "fieldAliasName": "site"},
  {"fieldName": "sku_id", "fieldAliasName": "site_id"}
]
```

### 代码依赖定位

| 种子字段 | 代码位置 | 关键片段 | 是否已配置 |
| --- | --- | --- | --- |
| `sku_id` | `comment.py:158, 187, 213` | `url: 'https://{site}noindex/catalog/reviews/{sku_id}/search'`；`params.objectId: '{sku_id}'`；`parse.mapping` `{"sku_id": {"default": "{sku_id}"}}` | 有 |
| `sku_id`（派生 `site_id`） | `comment.py:148-150` | `"site_id": {'factory': lambda x: x[:3]}`（`comment.py:149`，`init.mapping`，x 是 `sku_id`） | 有（通过 `sku_id` 别名 `site_id` 也覆盖，因为 `site_id` 别名就是 `sku_id` 的值，**`x[:3]` 仍成立**） |
| `sku_id`（派生 `site`） | `comment.py:148` | `"site": {'factory': lambda x: self.SITE_DOMAIN.get(x[:3])}`（`comment.py:148`，`init.mapping`） | 有（但**真实 `site` 列本身漏配**） |
| `site` | `comment.py:158` | `url: 'https://{site}noindex/catalog/reviews/{sku_id}/search'` —— **download 模板直接吃 `{site}`** | **无真实 `site`** |
| `site` | `comment.py:148` | `init.mapping` 覆盖派生；若 seeds 带真实 `site`，会被 `init.mapping` 的 `factory` 覆盖还是相反见待确认 6 | 无 |
| `site_id` | `comment.py:182, 188, 273, 248` | `headers['x-meli-trace-site']: '{site_id}'`、`params.siteId: '{site_id}'`、`if request['site_id'] == 'MLC'`（`set_ua`）、`record_qc` `"country": seed.get("site_id")` | 无真实 `site_id` 列；靠 `sku_id` 别名 `site_id` + `init.mapping` 兜底 |
| `swa_level` | `comment.py:235` | `record_qc` `'swa_level': seed.get("swa_level")` | 有 |
| `frequency` | `comment.py:239` | `'frequency': seed.get("frequency")` | 有 |
| `comment_timestamp` | `comment.py:46` | `dead_line = seeds.get("comment_timestamp")`（翻页截止时间） | 有 |
| `seed_group_code` | `comment.py:243` | `record_qc` `"seed_group_code": response.request.seeds.get("seed_group_code")`；`AUTO_TOPIC` | 有 |
| `batch_id` | `comment.py:233, 222` | `record_qc` `"batch_id": seed.get("batch_id")`；`row_keys` 含 `batch_id`；另 `ACQ:Mercado:...comment:no_comment_record:{self.batch_id}` redis key 用 `self.batch_id`（`comment.py:107`） | 有 |
| `offset` | `comment.py:45, 69, 98` | `if seeds.get("offset") < 300`；`seeds['offset'] = seeds['offset'] + 30`；`"response.request.seeds.get('offset') > 300"` | 无（`init.mapping` `'offset': {'default': 0}`，`comment.py:148`） |
| `ct` | 无 `seeds` 读取 | 平台通用列；`comment.py:322` 的 survey 里可见 `ct` | 有 |

`download` 段（`comment.py:153-204`）：`url` 含 `{site}`、`{sku_id}`；`headers` 含 `{site_id}`（`comment.py:182`）；`params` 含 `{sku_id}`、`{site_id}`、`{offset}`（`comment.py:187,188,191`）。
`parse` 段（`comment.py:207-215`）：`json` 引擎；`rules` 的 `review_id`/`rating`/`text`/`date` 是业务输出；`mapping` 只有 `"sku_id": {"default": "{sku_id}"}`。
`events`：`before_request` → `set_ua`（`comment.py:266-274`，读 `request['site_id']` 判断 MLC）；`after_request` → `record_qc` + `is_success`（`__callback__` 用 `seeds.get('offset')`、`request.seeds`）；`after_pipline` → `my_next_page`（`comment.py:44-73`，读 `offset`、`comment_timestamp`，写 `offset`）。
`__main__` 里 `survey`（`comment.py:315-325`）给出的种子形态是：`$queue_id`、`batch_id`、`ct`、`frequency`、`offset`、`seed_group_code`、`site`（域名形态）、`site_id`（`MLB`）、`sku_id`、`swa_level` —— 再次说明 **`site` 和 `site_id` 是真实需要的字段**。

### 关于重复 fieldName 与 `site` 漏配的判断

当前配置有 3 条 `sku_id`：原字段 + alias `site` + alias `site_id`。

- **alias `site_id` 是必要的兜底**：`init.mapping` 的 `site_id` factory 是 `lambda x: x[:3]`（`comment.py:149`），它**接的是 `sku_id`**（`x` 就是 `sku_id` 的值），所以 `sku_id` 别名到 `site_id` 之后，`init.mapping` 的 factory 仍是 `sku_id[:3]`，语义正确。
- **alias `site` 是多余的，但真实 `site` 列必须补**：`init.mapping` 的 `site` factory 也是 `lambda x: ...get(x[:3])`（`comment.py:148`），它同样接 `sku_id`。所以 `sku_id` 别名到 `site` 会让 `seeds["site"]` 在 `init.mapping` 之后变成 `SITE_DOMAIN[sku_id[:3]]`（域名形态），而 `download.url` 模板 `https://{site}noindex/...`（`comment.py:158`）**正好需要域名形态**——这条链路目前没坏，靠的是 alias `site` + init mapping 的叠加。
- 但如果真实 `site` 列（种子表有的 `MLB` 站点码）被平台带出，`init.mapping` 的 `factory` 会把它**覆盖**成域名形态（这也不影响 `download.url`），而 `record_qc` 的 `country: seed.get("site_id")` 走的是 `site_id`，不受影响。
- 结论：**不必删除两条别名**（删除可能破坏 `init.mapping` 的语序），但**必须补真实 `site` 列**，因为：(a) `download.url` 直接吃 `{site}`，缺了渲染成 `https://noindex/...`；(b) `init.mapping` 的 `site` 依赖 `sku_id` 派生，要是以后 `init.mapping` 改回“直接用 seeds.site”就断了；(c) 与 `category_list.py` / `shop_list.py` 的 `site_id: {'default': '{site}'}` 风格保持一致，减少跨模块的隐式别名依赖。

### 建议完整字段列表

```json
[
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "batch_id", "fieldAliasName": ""},
  {"fieldName": "sku_id", "fieldAliasName": ""},
  {"fieldName": "site", "fieldAliasName": ""},
  {"fieldName": "swa_level", "fieldAliasName": ""},
  {"fieldName": "frequency", "fieldAliasName": ""},
  {"fieldName": "comment_timestamp", "fieldAliasName": ""},
  {"fieldName": "sku_id", "fieldAliasName": "site"},
  {"fieldName": "sku_id", "fieldAliasName": "site_id"}
]
```

### 逐项修改动作

| fieldName | fieldAliasName | 动作 | 修改原因与代码依据 |
| --- | --- | --- | --- |
| `ct` | `""` | 保留 | 平台通用列；`comment.py:322` 示例可见 |
| `seed_group_code` | `""` | 保留 | `comment.py:243` + `AUTO_TOPIC` |
| `batch_id` | `""` | 保留 | `comment.py:233,222`；`comment.py:107` redis key |
| `sku_id` | `""` | 保留 | `comment.py:158,187,213` |
| `swa_level` | `""` | 保留 | `comment.py:235` |
| `frequency` | `""` | 保留 | `comment.py:239` |
| `comment_timestamp` | `""` | 保留 | `comment.py:46` 翻页截止时间 |
| `sku_id` | `"site"` | **保留（不删）** | `comment.py:148` `init.mapping` 的 `site` factory 接 `sku_id`；且 `comment.py:158` URL 需要域名形态。删掉会改变 `init.mapping` 语序 |
| `sku_id` | `"site_id"` | **保留（不删）** | `comment.py:149` `site_id` factory 接 `sku_id`；`comment.py:182,188,273` 用 `site_id` |
| `site` | `""` | **新增** | 真实列；`comment.py:158` download 模板 + `comment.py:148` init mapping 输入；**这是当前最该补的一项** |

### 已核对但不加的字段

`offset`：`init.mapping` 给 0（`comment.py:148`）+ `my_next_page` 翻页写回（`comment.py:69`）；不在 22 列内，不加（见待确认 7）。`comment`：不读。`shop_id`/`shop_url`/`country`/`url`/`cat_name`/`cat_name_cn`/`num`/`shop_label`/`is_rpa`/`gen_uuid`/`host_ip`/`modify_at`：不读。

---

## 11. 【Mercado】SKU评论详情爬取-企业侧补爬 `Mercadolibre_weekly`（seedId `1976186044181762049`）

- 调度：`【mercado】sku评论详情-企业侧`，`schedule_run_flag = 1`
- 结果表：同分组 10
- spider：`spiders/comment.py` → `Comment`

### 当前平台配置

```json
[
  {"fieldName": "sku_id", "fieldAliasName": ""},
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "batch_id", "fieldAliasName": ""},
  {"fieldName": "swa_level", "fieldAliasName": ""},
  {"fieldName": "sku_id", "fieldAliasName": "site"},
  {"fieldName": "sku_id", "fieldAliasName": "site_id"},
  {"fieldName": "comment_timestamp", "fieldAliasName": ""},
  {"fieldName": "frequency", "fieldAliasName": ""}
]
```

### 代码依赖定位

与分组 10 完全一致（同一 `Comment.config`，`comment.py:76-275`）。`__main__` 的 `survey` 里 `seed_group_code = "1976186044181762049"`（`comment.py:316`）、`site: "produto.mercadolivre.com.br/"`、`site_id: "MLB"`（`comment.py:321-323`）再次证明 `site` / `site_id` 都需要。

### 关于重复 fieldName 与 `site` 漏配的判断

与分组 10 相同：`sku_id` 的两条别名都保留（`init.mapping` 的 factory 接 `sku_id`），真实 `site` 列**必须补**。

### 建议完整字段列表

```json
[
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "batch_id", "fieldAliasName": ""},
  {"fieldName": "sku_id", "fieldAliasName": ""},
  {"fieldName": "site", "fieldAliasName": ""},
  {"fieldName": "swa_level", "fieldAliasName": ""},
  {"fieldName": "frequency", "fieldAliasName": ""},
  {"fieldName": "comment_timestamp", "fieldAliasName": ""},
  {"fieldName": "sku_id", "fieldAliasName": "site"},
  {"fieldName": "sku_id", "fieldAliasName": "site_id"}
]
```

### 逐项修改动作

| fieldName | fieldAliasName | 动作 | 修改原因与代码依据 |
| --- | --- | --- | --- |
| `ct` | `""` | 保留 | 平台通用列 |
| `seed_group_code` | `""` | 保留 | `comment.py:243` + `AUTO_TOPIC` |
| `batch_id` | `""` | 保留 | `comment.py:233,222,107` |
| `sku_id` | `""` | 保留 | `comment.py:158,187,213` |
| `swa_level` | `""` | 保留 | `comment.py:235` |
| `frequency` | `""` | 保留 | `comment.py:239` |
| `comment_timestamp` | `""` | 保留 | `comment.py:46` |
| `sku_id` | `"site"` | 保留 | 同分组 10 |
| `sku_id` | `"site_id"` | 保留 | 同分组 10 |
| `site` | `""` | **新增** | 同分组 10（`comment.py:158,148`） |

### 已核对但不加的字段

同分组 10。

---

## 12. 【Mercado】SKU详情推荐列表模块 `Mercadolibre_weekly`（seedId `2016441143801794561`）

- 调度：`【mercado】店铺拓展-推荐接口`，`schedule_run_flag = 1`
- 结果表：`webscraping_ecommerce_mercado_sku_recommend_list_weekly`、`webscraping_mercado_recommend_qc`
- spider：`spiders/shop/expand.py` → `Recommend`（`expand.py:456`，`TOPIC = "es_webscraping_sgc_2016441143801794561_prod"`、`AUTO_TOPIC = True`）

### 当前平台配置

```json
[
  {"fieldName": "shop_id", "fieldAliasName": ""},
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "sku_id", "fieldAliasName": ""},
  {"fieldName": "swa_level", "fieldAliasName": ""},
  {"fieldName": "batch_id", "fieldAliasName": ""},
  {"fieldName": "sku_id", "fieldAliasName": "site_id"}
]
```

### 代码依赖定位

| 种子字段 | 代码位置 | 关键片段 | 是否已配置 |
| --- | --- | --- | --- |
| `site_id`（派生） | `expand.py:487` | `init.mapping` `'site_id': {'factory': lambda x: x[:3]}`（x 是 `sku_id`） | 有（`sku_id` 别名 `site_id` 兜底） |
| `site_id` | `expand.py:494` | `"url": "https://frontend.mercadolibre.com/frontend/sites/{site_id}/marketplace-feed"` | 同上 |
| `shop_id` | `expand.py:515` | `"seller_id": "int::{shop_id}"`（**download json 模板，含 `int::` 转换**） | 有 |
| `shop_id` | `expand.py:586, 626` | `"shop_id": seed.get("shop_id")` / `seed.get("shop_id")`（`set_qc` 用 `**seed` 全量展开，`expand.py:586`） | 有 |
| `sku_id` | `expand.py:509` | `"item_id": "{sku_id}"`（download json 模板） | 有 |
| `sku_id` | `expand.py:587` | `set_qc` `"seed_id": seed.get("sku_id")` | 有 |
| `page` | `expand.py:486` | `init.mapping` `'page': {'default': 0}`（`expand.py:486`）；`expand.py:498` `rcount: '{page}'`；`expand.py:470,473` `turn_page` `seeds.get('page') < 5` 与 `__next__` 写 `page` | 无（init mapping 兜底） |
| `page_text` | `expand.py:497` | `params.feed_id: '{page_text}'` | **无**（`__next__` 写回，见下） |
| `seed_group_code` | `expand.py:590, 618-630` | `set_qc` `seed_group_code`（`expand.py:590`）、`_is_success` `**response.request.seeds` 展开（`expand.py:623`） | 有 |
| `batch_id` | `expand.py:572` | `row_keys` 含 `batch_id`（`expand.py:572`）；`_is_success` 用 `response.request.seeds` | 有 |

`download` 段（`expand.py:492-547`）：
- `url` 的 `{site_id}` 模板（`expand.py:494`）；
- `params` 的 `'{page_text}'`、`'{page}'`（`expand.py:497-498`）；
- `json` 的 `"{sku_id}"`、`"int::{shop_id}"`（`expand.py:509,515`）（**这是本仓库唯一的 `int::` 用法**，`lego/utils/universal.py:203-232`：`template.split("::",1)` 后 `int(...)` 转换；`shop_id` 缺了会变成 `int::` 被 `int("")` 抛错还是填空取决于框架，**保守起见必须有 `shop_id`**）；
- `headers['user-agent']: '{ua}'`、`'x-app-version': '{mercado_version}'`（`expand.py:536,540` —— 源码是 `'user-agent': '{ua}'`，不过 `ua`/`mercado_version` 不在种子表 22 列，属于 `set_ua` 的 `before_put_seeds` 注入，见下）。
`init.mapping`（`expand.py:485-488`）：`page`（default 0，`expand.py:486`）、`site_id`（`sku_id[:3]`，`expand.py:487`）。
`before_put_seeds` → `self.set_ua`（`expand.py:449-452` 挂载、`expand.py:596-601` 实现），遍历 `seeds` 列表写 `i["ua"]` / `i["mercado_version"]`，之后 download 渲染 `{ua}`/`{mercado_version}`；本分组不依赖种子表的 `ua` 列（表里也没有）。
`parse.mapping`（`expand.py:561-565`）：`'params'`（factory 去协议头，业务输出）、`'page': {'default': '{page}'}`（`expand.py:564`）。
`events.before_pipline` → `set_qc`（读 `sku_id`/`site_id`/`seed_group_code`/`page`/`shop_id`，`expand.py:580-594`）；`scripts.turn_page` 的 `match: "len(items)>0 and seeds.get('page') <5"`（`expand.py:470`）、`__post_scripts__` 写 `page_text`、`page`（`expand.py:473`）。

### 关于重复 fieldName 与 `site` 漏配的判断

当前配置有 `sku_id` + alias `site_id`。`expand.py:487` 的 `site_id` factory 是 `lambda x: x[:3]`，接 **`sku_id`**，所以 alias 方向正确。但 `download.url` 模板是 `{site_id}`（`expand.py:494`），如果平台字段带出真实 `site_id` 列就更好——不过**种子表没有 `site_id` 列**，只有 `site` 列。所以：

- 别名 `site_id` 是**必备兜底**（没它 `{site_id}` 模板渲染为空 → URL 变 `.../sites//marketplace-feed`）；
- **真实 `site` 列当前漏配**，必须补：一是和 `sku_id` 别名并存不冲突（`site` 与 `site_id` 是两个名字），二是 `expand.py:487` 的 `init.mapping` 用的是 `sku_id` 输入，**补真实 `site` 列不会影响该 factory**；三是 `set_qc` / `_is_success` 的 `**response.request.seeds` 会把真实 `site` 也带进 QC 输出，便于排查。
- **不要删 alias `site_id`**，反而必须保留，因为种子表无 `site_id` 列、真实 `site` 列的取值是 `MLB`/`MLM` 站点码（与 `site_id` 同值），但模板要的是 `site_id` 这个名字。

### 建议完整字段列表

```json
[
  {"fieldName": "shop_id", "fieldAliasName": ""},
  {"fieldName": "sku_id", "fieldAliasName": ""},
  {"fieldName": "sku_id", "fieldAliasName": "site_id"},
  {"fieldName": "site", "fieldAliasName": ""},
  {"fieldName": "swa_level", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "batch_id", "fieldAliasName": ""},
  {"fieldName": "ct", "fieldAliasName": ""}
]
```

### 逐项修改动作

| fieldName | fieldAliasName | 动作 | 修改原因与代码依据 |
| --- | --- | --- | --- |
| `shop_id` | `""` | 保留 | `expand.py:515` `int::{shop_id}`、`expand.py:586`（`**seed` 展开） |
| `sku_id` | `""` | 保留 | `expand.py:509` 模板、`expand.py:587` QC |
| `sku_id` | `"site_id"` | 保留（不删） | `expand.py:487` factory 接 `sku_id`；`expand.py:494` URL `{site_id}` 模板 |
| `site` | `""` | **新增** | 真实列；不冲突（与 `site_id` 别名不同名）；`set_qc`/`_is_success` 的 `**seeds` 会带出；`expand.py:487` factory 不受影响 |
| `swa_level` | `""` | 保留 | `set_qc` 的 `**seed` 展开会把 `swa_level` 透传（`expand.py:586`） |
| `seed_group_code` | `""` | 保留 | `expand.py:590,623` + `AUTO_TOPIC` |
| `batch_id` | `""` | 保留 | `row_keys` 含 `batch_id`（`expand.py:572`）；`_is_success` 用到 |
| `ct` | `""` | 保留 | 平台通用列 |
| `page_text` | `""` | **待确认，暂不提交** | `expand.py:497` `params.feed_id: '{page_text}'`；但 `page_text` 是 `turn_page` 的 `__next__` 写回的运行时字段（`expand.py:473`），**不在 22 列内**，平台不能配出来；首轮 `/feed_id` 会渲染成空串，需确认是否影响首轮（`feed_id=` 空串可能被接口拒绝） —— 见待确认 8 |

### 已核对但不加的字段

`page`：`init.mapping` 给 0（`expand.py:486`），非表列，不加。`ua`/`mercado_version`：`set_ua`（`expand.py:596-601`）注入，表里也没有，不配。`site_id`：表里没有，用 `sku_id` 别名兜底，不要额外造 `fieldName: "sku_id" alias "site_id"` 以外的条目。

---

## 13. 【Mercado】品类信息 `Mercadolibre_monthly`（seedId `1919949880836083713`）

- 调度：`【mercado】站点的所有分类`，`schedule_run_flag = 1`
- 结果表：`webscraping_ecommerce_mercado_category_info_monthly`（平台 `msg_types` 登记的是旧表名，代码已写 `webscraping_ecommerce_mercado_category_info_v2_monthly`，见 `spiders/category/categories.py:283`，属结果表差异不是种子字段问题）
- spider：`spiders/category/categories.py` → `CategoryNew`（`categories.py:221`，`AUTO_TOPIC = True`）；`Category` 旧类无在线分组引用

### 当前平台配置

```json
[
  {"fieldName": "site", "fieldAliasName": ""},
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""}
]
```

### 代码依赖定位

| 种子字段 | 代码位置 | 关键片段 | 是否已配置 |
| --- | --- | --- | --- |
| `site` | `categories.py:252` | `'url': "https://api.mercadolibre.com/sites/{site}/categories/all"` | 有 |
| `site` | `categories.py:277` | `parse.mapping` `"site_id": {"default": "{site}"}`（模板） | 有 |
| `batch_id` | `categories.py:246` | `init.mapping` `"batch_id": {"default": self.batch_id}` | 无 |
| `seed_group_code` | `categories.py:284` | `row_keys` 含 `site_id`/`cat_id`/`batch_id`，不直接引用 `seed_group_code`；但 `AUTO_TOPIC = True`（`categories.py:222`）需要它 | 有 |

`download`（`categories.py:250-262`）：只有 `url` 模板 `{site}`（`categories.py:252`）；`headers` 是字面量 `Authorization: Bearer $ACCESS_TOKEN`；新增的 `dormancy` 与字段无关。
`parse`（`categories.py:265-281`）：`json` 引擎；`rules` 输出 `cat_id`/`cat_name`/`total`/...（业务字段）；`mapping` 只有 `currency` factory 和 `site_id: {'default': '{site}'}`（`categories.py:277`）。
`events.after_request` → `is_success`（不读 seeds）；无 `before_request`。

### 建议完整字段列表

```json
[
  {"fieldName": "site", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "batch_id", "fieldAliasName": ""}
]
```

### 逐项修改动作

| fieldName | fieldAliasName | 动作 | 修改原因与代码依据 |
| --- | --- | --- | --- |
| `site` | `""` | 保留 | `categories.py:252,277` |
| `seed_group_code` | `""` | 保留 | `AUTO_TOPIC`（`categories.py:222`）；`categories.py:209` 是旧类 `Category`，本分组以 `CategoryNew` 为准 |
| `ct` | `""` | 保留 | 平台通用列 |
| `batch_id` | `""` | 新增（加固） | `categories.py:246` init mapping 兜底；`row_keys` 含 `batch_id`（`categories.py:284`）。若平台按字段配置下发 `batch_id`，需确认与 `self.batch_id` 同源（见待确认 9） |

### 已核对但不加的字段

`category_id`/`cat_name`/`cat_name_cn`/`num`/`shop_id`/`sku_id`/`swa_level`/`frequency`：`categories.py` 不读。`site_id`：表里没有，它是 `site` 的模板输出（`categories.py:277`），不要造 `site` → `site_id` 别名（`{site}` 本身已经是站点码）。

---

## 14. 【Mercado】品类遍历 `Mercadolibre_weekly`（seedId `2082366000385626114`）

- 调度：`【mercado】分类列表`，`schedule_run_flag = 1`
- 结果表：`webscraping_ecommerce_mercado_category_list_v2_weekly`
- spider：`spiders/category/category_list.py` → `Android`（`category_list.py:163`，`BATCH_ID_ALIAS = "weekly"`、`AUTO_TOPIC = True`）；`CategorySkuList` 不在线

### 当前平台配置

```json
[]
```

### 代码依赖定位

| 种子字段 | 代码位置 | 关键片段 | 是否已配置 |
| --- | --- | --- | --- |
| `site` | `category_list.py:310` | `'url': 'https://frontend.mercadolibre.com/sites/{site}/search'` | 无 |
| `site` | `category_list.py:420` | `parse.mapping` `"site_id": {"default": '{site}'}`（模板） | 无 |
| `category_id` | `category_list.py:320` | `params.category: '{category_id}'` | 无 |
| `category_id` | `category_list.py:421` | `parse.mapping` `"seed_category_id": {"default": '{category_id}'}` | 无 |
| `category_id` | `category_list.py:246, 273` | `record_qc` `'seed_id': seed.get("category_id") or seed.get("keyword")` | 无 |
| `page` | `category_list.py:299, 286, 422, 479` | `init.mapping` `"page": {"default": 1}`；`record_qc` 判 `page != 1`；`mapping` `{"page": {"default": '{page}'}}`；`turn_page` 写 `"page": response.request.seeds.get("page")+1` | 无（init mapping 兜底） |
| `page_size` | `category_list.py:301` | `init.mapping` `"page_size": {"default": 20}` | 无 |
| `offset` | `category_list.py:316, 303` | `params.offset: '{offset}'`；`init.mapping` `"offset": {"default": 0}` | 无（init mapping 兜底） |
| `swa_level` | `category_list.py:423` | `parse.mapping` `"swa_level": {"default": '{swa_level}'}` | 无 |
| `seed_group_code` | `category_list.py:248, 278, 425` | `record_qc`、`parse.mapping` `{"seed_group_code": {'default': '{seed_group_code}'}}`、`AUTO_TOPIC` | 无 |
| `batch_id` | `category_list.py:300, 426` | `init.mapping` `"batch_id": {"factory": lambda: self.batch_id}`；`parse.mapping` `'batch_id': {'default': self.batch_id}` | 无 |
| `scrape_time` | `category_list.py:419, 243, 270` | `parse.mapping` `"scrape_time": {"default": '{scrape_time}'}`；`record_qc` `seed.get('scrape_time')` | **无（不在 22 列内）** |
| `ua` / `mercado_version` | `category_list.py:342, 345` | `'user-agent': '{ua}'`、`'x-app-version': '{mercado_version}'` | **无（不在 22 列内）** |
| `seed_retry` | `category_list.py:302, 263` | `init.mapping` `"seed_retry": {"default": 0}`；`record_qc` 读 | 无（init mapping 兜底） |

`download` 段（`category_list.py:308-348`）：`url` `{site}`（`category_list.py:310`）；`params` 的 `'{offset}'`、`'{category_id}'`（`category_list.py:316,320`）；`headers` 的 `'{ua}'`、`'{mercado_version}'`（`category_list.py:342,345`）。
`parse` 段（`category_list.py:350-429`）：`json` 引擎；`rules` 是业务输出（`total`/`site_id`/`sku_id`/`price`/...）；`mapping` 见上表。
`init.mapping`（`category_list.py:298-304`）：`page`/`batch_id`/`page_size`/`seed_retry`/`offset` 的默认值。
`events.before_request` → `update_headers`（`templates/mercado.py:509-587`：读 `request.seeds.get("site")`，若 `site` 不在 `SITE_LANGUAGE_MAPPING` 直接 `return True` 丢种子；`seed_group_code in ["1919953096277610497"]` 只是另一分支） + `set_tunnel_proxy`；`after_request` → `record_qc` + `_is_success`；`after_pipline` → `turn_page`（`category_list.py:465-483`，`__post_scripts__` 写 `offset`、`page`）。
`__main__` 的 survey（`category_list.py:504-509`）明确写了 `batch_id`/`site`/`category_id`/`offset`/`page`/`seed_group_code`。

### 建议完整字段列表

```json
[
  {"fieldName": "site", "fieldAliasName": ""},
  {"fieldName": "category_id", "fieldAliasName": ""},
  {"fieldName": "swa_level", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "batch_id", "fieldAliasName": ""},
  {"fieldName": "ct", "fieldAliasName": ""}
]
```

### 逐项修改动作

| fieldName | fieldAliasName | 动作 | 修改原因与代码依据 |
| --- | --- | --- | --- |
| `site` | `""` | 新增 | `category_list.py:310,420`；`update_headers` 用 `seeds.site` 校验站点，缺了直接丢种子（`templates/mercado.py:539-542`） |
| `category_id` | `""` | 新增 | `category_list.py:320,421,246` |
| `swa_level` | `""` | 新增 | `category_list.py:423` mapping |
| `seed_group_code` | `""` | 新增 | `category_list.py:248,278,425` + `AUTO_TOPIC` |
| `batch_id` | `""` | 新增 | `category_list.py:300,426`、`row_keys` 含 `batch_id`（`category_list.py:437`） |
| `ct` | `""` | 新增 | 平台通用排序列 |

### 已核对但不加的字段

`page`/`page_size`/`offset`/`seed_retry`：均 `init.mapping` 兜底（`category_list.py:299-303`）+ `turn_page` 运行时写；不在 22 列内，不加（见待确认 7）。
`scrape_time`：`parse.mapping` 有 `{scrape_time}` 模板但表里没有这列，平台配不了；由于 `parse.mapping` 只是把空串写到输出 `scrape_time` 字段，不阻塞抓取；但 `record_qc` 的 `seed.get('scrape_time')` 会一直是 `None`。**这是代码层缺口**：要么在 spider 里用 `self.batch_id`/当前时间兜底，要么忽略，不属字段配置能修的范围（见待确认 10）。
`ua`/`mercado_version`：`update_headers` 每次请求随机生成（`templates/mercado.py:556-575` 的 `random_ua`），表里没有，**不加**。
`seed_category_id`：`parse.mapping` 输出字段，不是种子表字段，不加。
`keyword`：`record_qc` 的 `seed.get("category_id") or seed.get("keyword")` 的 fallback，表里没有 `keyword`，忽略。

---

## 15. 【Mercado】店铺信息周度更新 `Mercadolibre_Weekly`（seedId `1919953096277610497`）

- 调度：`【mercado】获取新店铺字段(周度)`，`schedule_run_flag = 0`（清洗触发）
- 结果表：`webscraping_ecommerce_mercado_shop_info_tmp`、`..._sku_stock_daily_qc_record`
- spider：`spiders/shop/info_new.py` → `InfoNewV1`（`info_new.py:42`），继承 `Products`（`spiders/shop_list.py`）
- **注意** `seed_code` 是 `Mercadolibre_Weekly`（大写 W），与其它分组的小写 `Mercadolibre_weekly` 不同；代码里 `BATCH_ID_ALIAS = 'weekly'` 是小写（`info_new.py:48`）。`seed_code` 只影响平台批次命名空间，不是种子字段。

### 当前平台配置

```json
[]
```

### 代码依赖定位

`InfoNewV1` 覆盖了 `init`、`events`、`parse` 和 `pipline`，只有 `download` 继承自 `Products`（`info_new.py:49-56` `sconfig = super().config` + `{**sconfig, ...}`，覆盖 `init`/`events`/`parse`/`pipline`，但 `download` 保留 `Products` 的）。

**继承自 `Products` 的部分（`spiders/shop_list.py`）**：
| 种子字段 | 代码位置 | 关键片段 | 是否已配置 |
| --- | --- | --- | --- |
| `site` | `shop_list.py:87` → `templates/mercado.py:225` | `app_shop_products = "https://frontend.mercadolibre.com/sites/{site}/search?vertical=CORE&...&seller_id={shop_id}&..."` —— **URL 走 `Url.app_shop_products`，含 `{site}`、`{shop_id}`、`{offset}`、`{page_size}`** | 无 |
| `shop_id` | 同上一行 | URL 模板 `seller_id={shop_id}` | 无 |
| `shop_url` | `shop_list.py:571-580` `set_site` | `if not site: ... extract_tld_manual(request.seeds.get("shop_url")) ... 没有site和shop_url直接删除！！` | 无 |
| `page`/`page_size`/`offset`/`seed_retry` | `shop_list.py:76-82` | `init.mapping` 默认值 | 无（init mapping 兜底） |
| `ua`/`mercado_version` | `shop_list.py:102, 106`（工作区未提交的打开） | `'user-agent': '{ua}'`、`'x-app-version': '{mercado_version}'` | 无（`set_ua` 注入） |
| `seed_group_code` | `shop_list.py:174` | `parse.mapping` `'seed_group_code': {'default': '{seed_group_code}'}` | 无（但 `parse` 被 `InfoNewV1` 覆盖，见下） |
| `batch_id` | `shop_list.py:72` | `'batch_id': {'factory': lambda x: self.batch_id}` | 无 |

`InfoNewV1.init`（`info_new.py:52-63`）：`seeds_group`，mapping 只有 `page`/`page_size`/`seed_retry`/`offset`。**没有 `site`/`shop_id` 的默认值**，所以 `site`/`shop_id` 完全要靠种子表带出。
`InfoNewV1.parse`（`info_new.py:114-151`）：覆盖了 `Products` 的 `parse`，`mapping` 是 `{'seed_group_code': {'default': '{seed_group_code}'}, 'batch_id': {'default': self.batch_id}, 'shop_id': {'default': "{shop_id}"}, 'shop_url': {"factory": strip_scheme}}`（`info_new.py:142-147`）。所以 `shop_id` 在 mapping 里也有 `{shop_id}` 模板。
`InfoNewV1.events`（`info_new.py:62-113`）：`before_put_seeds` → `set_ua`（`info_new.py:64`，继承 `Products.set_ua` 写 `ua`/`mercado_version` 到 seed）；`after_request` → `_record_qc`（`info_new.py:162-250`，读 `seed.get("ua")`/`seed.get("mercado_version")`/`seed_group_code`，`info_new.py:215-217`）、`is_500`（读 `seed`）、`is_success`（`total_sku == 0` 时删种子）；`before_request` → `update_headers`（`templates/mercado.py:509`：`site` 必须有效）+ `set_tunnel_proxy`。
`InfoNewV1.pipline`（`info_new.py:153-159`）：`path = 'es_' + self.TOPIC1`，`TOPIC1 = "webscraping_ecommerce_mercado_shop_info_tmp"`；`row_keys: ["shop_id"]`（`info_new.py:156`）。

**特别提醒**：`templates/mercado.py:543` 的 `update_headers` 在 `seed_group_code in ["1919953096277610497"]` 时走特殊分支，说明代码**显式依赖 `seed_group_code` 字段**（此值就是新店铺周度分组的 ID）；如果平台不带 `seed_group_code`，这个特殊分支失效，也会影响 `AUTO_TOPIC`（得用 `TOPIC1` 结果表名但 `InfoNewV1` 未设 `TOPIC`）。

### 建议完整字段列表

```json
[
  {"fieldName": "shop_id", "fieldAliasName": ""},
  {"fieldName": "site", "fieldAliasName": ""},
  {"fieldName": "shop_url", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "batch_id", "fieldAliasName": ""},
  {"fieldName": "ct", "fieldAliasName": ""}
]
```

### 逐项修改动作

| fieldName | fieldAliasName | 动作 | 修改原因与代码依据 |
| --- | --- | --- | --- |
| `shop_id` | `""` | 新增 | `info_new.py:145` `'shop_id': {'default': "{shop_id}"}`；`spiders/shop_list.py:87` URL `seller_id={shop_id}`；`row_keys: ["shop_id"]`（`info_new.py:156`） |
| `site` | `""` | 新增 | `spiders/shop_list.py:87` URL `{site}`；`templates/mercado.py:539` `update_headers` 校验 `site` 不在映射里直接丢种子；`set_site` 用 `seeds.site` 判重拼域名（`shop_list.py:570-573`） |
| `shop_url` | `""` | 新增 | `shop_list.py:573-578`：没有 `site` 时用 `shop_url` 解析 TLD 反推 `site`；同是 `set_site` 的入参 |
| `seed_group_code` | `""` | 新增 | `info_new.py:143` mapping + `AUTO_TOPIC` + `templates/mercado.py:543` 专属分支 + `_record_qc`（`info_new.py:217,244`） |
| `batch_id` | `""` | 新增 | `info_new.py:144` mapping、`init` 里无 `batch_id` 兜底（`info_new.py:54-59`），`parse` 用 `self.batch_id` |
| `ct` | `""` | 新增 | 平台通用排序列 |

### 已核对但不加的字段

`page`/`page_size`/`offset`/`seed_retry`：`info_new.py:55-58` init mapping 兜底，不在 22 列，不加。`ua`/`mercado_version`：`set_ua` 注入（`info_new.py:64` 继承 `Products.set_ua`，实现见 `spiders/shop_list.py:375-381`），表里没有，不加。`swa_level`：`_record_qc` 通过 `**response.request.seeds` 透传（`info_new.py:213,240`），不属硬依赖。`gen_uuid`/`host_ip`/`modify_at`：平台维护列。`comment`：不读。

### `Base.assemble_the_seeds` 与本分组的关系

工作区未提交 diff 把 `spiders/shop/base.py` 的 `before_put_seeds`（注释）改成 `after_put_seeds` 并启用 `assemble_the_seeds`（`spiders/shop/base.py:21-25, 119-127`）。但 `InfoNewV1` 继承的是 `Products`，**不是 `Base`**（`info_new.py:42` `class InfoNewV1(Products)`），所以 `assemble_the_seeds` 不会在本分组生效。`shop/info.py`（`Info(Base)`，月度）也不在线于本 brief。**本分组无需为 `assemble_the_seeds` 的 `["shop_id"]` 读做准备**。

---

## 16. 【Mercado】店铺信息月度更新 `Mercadolibre_monthly`（seedId `1919952939600252930`）

- 调度：`【mercado】获取旧店铺字段(月度)`，`schedule_run_flag = 1`
- 结果表：同分组 15
- spider：`spiders/shop/info_new.py` → `InfoNewV1`（与分组 15 同一个类；`__main__` 里 `TOPIC` 用 `1919952939600252930`，`info_new.py:279`）

### 当前平台配置

```json
[]
```

### 代码依赖定位

与分组 15 完全一致（同一 `InfoNewV1.config`）。差异仅在调度名和 `seed_code`（月度 `Mercadolibre_monthly`）。`__main__` 的 survey（`info_new.py:267-271`）给出：`$queue_id`、`batch_id`、`ct`、`frequency`、`gen_uuid`、`mercado_version`、`offset`、`page`、`page_size`、`seed_group_code`、`seed_retry`、`shop_id`、`site`、`swa_level`、`ua` —— 含 `shop_id`、`site`、`batch_id`。

### 建议完整字段列表

```json
[
  {"fieldName": "shop_id", "fieldAliasName": ""},
  {"fieldName": "site", "fieldAliasName": ""},
  {"fieldName": "shop_url", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "batch_id", "fieldAliasName": ""},
  {"fieldName": "ct", "fieldAliasName": ""}
]
```

### 逐项修改动作

| fieldName | fieldAliasName | 动作 | 修改原因与代码依据 |
| --- | --- | --- | --- |
| `shop_id` | `""` | 新增 | 同分组 15 |
| `site` | `""` | 新增 | 同分组 15 |
| `shop_url` | `""` | 新增 | 同分组 15 |
| `seed_group_code` | `""` | 新增 | 同分组 15 |
| `batch_id` | `""` | 新增 | 同分组 15 |
| `ct` | `""` | 新增 | 平台通用排序列 |

### 已核对但不加的字段

同分组 15。

---

## 17. 【Mercado】店铺遍历-T+1 `Mercadolibre_weekly`（seedId `1912398414017581057`）

- 调度：`【mercado】店铺列表T加1`，`schedule_run_flag = 1`
- 结果表：`webscraping_ecommerce_mercado_sku_stock_daily`、`..._sku_stock_daily_qc_record`、`..._sku_stock_weekly`、`..._id_mapping_weekly`
- spider：`spiders/shop_list.py` → `Products`（`shop_list.py:55`，`BATCH_ID_ALIAS = "weekly"`、`AUTO_TOPIC = True`）

### 当前平台配置

```json
[]
```

### 代码依赖定位

| 种子字段 | 代码位置 | 关键片段 | 是否已配置 |
| --- | --- | --- | --- |
| `shop_id` | `shop_list.py:87` → `templates/mercado.py:225` | `app_shop_products` URL `...&seller_id={shop_id}&...`；`shop_list.py:176` `parse.mapping` `"shop_id": {"default": '{shop_id}'}` | 无 |
| `shop_id` | `shop_list.py:176` | `parse.mapping` `"shop_id": {"default": '{shop_id}'}` | 无 |
| `shop_id` | `shop_list.py:326-327` | `record_negative_prices`：`seeds = dict(response.request.seeds)`；`batch, shop, page = (seeds.get(name) for name in ('batch_id','shop_id','page'))` | 无 |
| `site` | `templates/mercado.py:225` | URL 模板 `.../sites/{site}/search?...` | 无 |
| `site` | `shop_list.py:175` | `parse.mapping` `"site_id": {"default": '{site}'}` | 无 |
| `site` | `shop_list.py:383-411` | `set_site` 读 `request.seeds.get("site")`；缺失时用 `shop_url` 反推，或直接 `return True` 丢种子 | 无 |
| `site` | `shop_list.py:370-373` | `del_site` 读 `request.seeds.get("site") == "MCU"` 则丢种子 | 无 |
| `shop_url` | `shop_list.py:397-398` | `if request.seeds.get("shop_url"): _domain = extract_tld_manual(...)` | 无 |
| `comment` | `shop_list.py:224, 232` | `comment = request.seeds.get('comment')`；`comment not in ["投资侧店铺","推荐列表活跃店铺"]` 控制翻页 | 无 |
| `page` | `shop_list.py:76, 229, 177` | `init.mapping` `"page": {"default": 1}`；翻页 `__post_scripts__`（`shop_list.py:229`）；`mapping` `{"page": {"default": '{page}'}}`（`shop_list.py:177`） | 无（init mapping 兜底） |
| `offset` | `shop_list.py:81, 229, 327` | `init.mapping` `"offset": {"default": 0}`；翻页 `__post_scripts__`（`shop_list.py:229`）；`record_negative_prices`（`shop_list.py:327`） | 无（init mapping 兜底） |
| `page_size` | `shop_list.py:78` | `init.mapping` `"page_size": {"default": 20}` | 无 |
| `seed_retry` | `shop_list.py:78, 539-561, 229` | `init.mapping` `"seed_retry": {"default": 0}`；`record_qc` 读 `seed.get('seed_retry', -1)`（`shop_list.py:539,553,554`）；`turn_page` 写 `seed_retry: 0`（`shop_list.py:229`） | 无（init mapping 兜底） |
| `incomplete_retry` | `shop_list.py:219, 229` | `seeds.get('incomplete_retry', 0)`；`__post_scripts__` 写回 | 无（运行时自造） |
| `swa_level` | `shop_list.py:178` | `parse.mapping` `"swa_level": {"default": '{swa_level}'}` | 无 |
| `seed_group_code` | `shop_list.py:183, 487, 526` | `parse.mapping` `'seed_group_code': {'default': '{seed_group_code}'}`；`record_qc`（`shop_list.py:487,526`）；`AUTO_TOPIC` | 无 |
| `batch_id` | `shop_list.py:80, 184, 327` | `init.mapping` `'batch_id': {'factory': lambda x: self.batch_id}`；`parse.mapping` `'batch_id': {'default': self.batch_id}`；`record_negative_prices`（`shop_list.py:327`） | 无 |
| `scrape_time` | `shop_list.py:79, 174` | `init.mapping` `"scrape_time": {"default": f"{datetime.datetime.now():%Y-%m-%d-00}"}`；`parse.mapping` `{"scrape_time": {"default": '{scrape_time}'}}` | **无（不在 22 列内）** |
| `count` | `shop_list.py:413-421` | `is_500` 读 `seed.get('count', 0)`，累加后 `put_seeds` 写回 | 无（运行时自造） |
| `ua` / `mercado_version` | `shop_list.py:102, 106`（工作区未提交打开） | `'user-agent': '{ua}'`、`'x-app-version': '{mercado_version}'` | 无（`set_ua`（`shop_list.py:375-381`）注入） |

`download` 段（`shop_list.py:86-125`）：`url` 是 `self.Url.app_shop_products`（`shop_list.py:87`，含 `{site}`、`{shop_id}`、`{offset}`、`{page_size}` —— `templates/mercado.py:225`）；`headers` 的 `'{ua}'`、`'{mercado_version}'`（`shop_list.py:102,106`，**本工作区未提交修改**，之前是注释掉的）。`params` 那块目前整体被注释（`shop_list.py:108-124`），URL 参数走 `Url.app_shop_products` 模板。
`parse.mapping`（`shop_list.py:168-185`）：`shop_ratings`/`shop_tags`/`scrape_time`/`site_id`/`shop_id`/`page`/`swa_level`/`sku_url`/`shop_url`/`params`/`seed_group_code`/`batch_id`，其中模板类 7 个（`scrape_time`/`site_id`/`shop_id`/`page`/`swa_level`/`seed_group_code`/`batch_id`）。
`init.mapping`（`shop_list.py:76-82`）：`page`/`page_size`/`seed_retry`/`scrape_time`/`batch_id`/`offset`。
`events`：`before_request` → `del_site`（`shop_list.py:370-373`）、`set_site`（`shop_list.py:383-411`）、`update_headers`（`templates/mercado.py:509`，读 `site`/`ua_change_num`/`seed_group_code`）、`set_tunnel_proxy`；`after_request` → `record_qc`（读 `**response.request.seeds` 展平）、`is_500`（读 `count`，`shop_list.py:413-421`）、`is_success`（`__pre_scripts__` 用 `response.get(...)`）；`after_pipline` → `turn_page`（`shop_list.py:212-236`，`__pre_scripts__` 读 `seeds.get('incomplete_retry',0)`、`seeds.get('page')`、`request.seeds.get('comment')`，`__post_scripts__` 写 `offset`/`page`/`seed_retry`/`incomplete_retry`），以及 `lambda items: logger.success(items['price'])`（只读业务输出字段 `price`）。
`pipline`（`shop_list.py:187-196`）：`eskafka`，`path: "webscraping_ecommerce_mercado_sku_stock_weekly"`（`shop_list.py:190`），`row_keys: ['sku_id','scrape_time','swa_level']`（`shop_list.py:192`）。

### 建议完整字段列表

```json
[
  {"fieldName": "shop_id", "fieldAliasName": ""},
  {"fieldName": "site", "fieldAliasName": ""},
  {"fieldName": "shop_url", "fieldAliasName": ""},
  {"fieldName": "comment", "fieldAliasName": ""},
  {"fieldName": "swa_level", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "batch_id", "fieldAliasName": ""},
  {"fieldName": "ct", "fieldAliasName": ""}
]
```

### 逐项修改动作

| fieldName | fieldAliasName | 动作 | 修改原因与代码依据 |
| --- | --- | --- | --- |
| `shop_id` | `""` | 新增 | `templates/mercado.py:225` `seller_id={shop_id}`；`shop_list.py:176, 327` |
| `site` | `""` | 新增 | `templates/mercado.py:225` URL `{site}`；`shop_list.py:175` mapping → `site_id`；`set_site`/`del_site` 判读（`shop_list.py:371,384`） |
| `shop_url` | `""` | 新增 | `shop_list.py:383-409` `set_site` 用 `shop_url` 反推 `site`；种子表有该列（`shop_url` 注释“店铺链接”） |
| `comment` | `""` | 新增 | `shop_list.py:224,232` 读 `request.seeds.get('comment')` 决定是否翻页；表中有 `comment` 列，且需为 `"投资侧店铺"`/`"推荐列表活跃店铺"` 之一才不翻页 |
| `swa_level` | `""` | 新增 | `shop_list.py:178` mapping + `row_keys`（`shop_list.py:192`） |
| `seed_group_code` | `""` | 新增 | `shop_list.py:183` mapping + `record_qc`（`shop_list.py:487,526`）+ `AUTO_TOPIC` |
| `batch_id` | `""` | 新增 | `shop_list.py:80, 184` + `record_negative_prices`（`shop_list.py:327`） |
| `ct` | `""` | 新增 | 平台通用排序列 |

### 已核对但不加的字段

`page`/`page_size`/`offset`/`seed_retry`/`scrape_time`：`init.mapping` 兜底（`shop_list.py:76-82` 包括 `scrape_time` 的 `datetime.now` 生成），不在 22 列，不加（见待确认 7/10）。
`incomplete_retry`/`count`：`turn_page`/`is_500` 运行时自造，不来自表，不加。
`ua`/`mercado_version`：`set_ua` 注入（`shop_list.py:375-381`），表里没有，不加。
`sku_id`/`cat_name`/`cat_name_cn`/`num`/`frequency`/`comment_timestamp`/`country`/`url`/`gen_uuid`/`host_ip`/`modify_at`/`shop_label`/`is_rpa`：不读。

---

## 18. 【Mercado】店铺遍历-常规 `Mercadolibre_weekly`（seedId `1912398414013386753`）

- 调度：`【mercado】店铺列表`，`schedule_run_flag = 1`
- 结果表：同分组 17
- spider：`spiders/shop_list.py` → `Products`

### 当前平台配置

```json
[]
```

### 代码依赖定位

与分组 17 完全一致（同一 `Products.config`）。`__main__` 的 `survey`（`shop_list.py:681-702`）给出的种子是：`batch_id`、`seed_group_code`、`gen_uuid`、`shop_id`、`site`、`page`、`swa_level`、`shop_label`、`sku_id`、`ct`、`frequency`、`is_rpa`、`comment`、`host_ip`、`modify_at`、`url`、`country`、`comment_timestamp`、`shop_url` —— 基本就是 22 列全集；其中本分组真正读的是 `shop_id`、`site`、`shop_url`、`comment`、`swa_level`、`seed_group_code`、`batch_id`。

### 建议完整字段列表

```json
[
  {"fieldName": "shop_id", "fieldAliasName": ""},
  {"fieldName": "site", "fieldAliasName": ""},
  {"fieldName": "shop_url", "fieldAliasName": ""},
  {"fieldName": "comment", "fieldAliasName": ""},
  {"fieldName": "swa_level", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "batch_id", "fieldAliasName": ""},
  {"fieldName": "ct", "fieldAliasName": ""}
]
```

### 逐项修改动作

| fieldName | fieldAliasName | 动作 | 修改原因与代码依据 |
| --- | --- | --- | --- |
| `shop_id` | `""` | 新增 | 同分组 17 |
| `site` | `""` | 新增 | 同分组 17 |
| `shop_url` | `""` | 新增 | 同分组 17 |
| `comment` | `""` | 新增 | 同分组 17 |
| `swa_level` | `""` | 新增 | 同分组 17 |
| `seed_group_code` | `""` | 新增 | 同分组 17 |
| `batch_id` | `""` | 新增 | 同分组 17 |
| `ct` | `""` | 新增 | 平台通用排序列 |

### 已核对但不加的字段

同分组 17。

---

## 19. 【Mercado】站点拓展模块 `Mercadolibre_monthly`（seedId `2082365161310916609`）

- 调度：`【mercado】拓展站点`，`schedule_run_flag = 1`
- 结果表：`webscraping_ecommerce_mercado_site_info_monthly`
- spider：`spiders/site_info.py` → `SiteInfoSpider`（`site_info.py:24`，`BATCH_ID_ALIAS = "monthly"`（`site_info.py:27`）、`AUTO_TOPIC = True`（`site_info.py:28`））

### 当前平台配置

```json
[
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""}
]
```

### 代码依赖定位

| 种子字段 | 代码位置 | 关键片段 | 是否已配置 |
| --- | --- | --- | --- |
| （无） | `site_info.py:92` | `"url": "https://mercadolibre.com/"` 常量 | — |
| （无） | `site_info.py:32-75` | `parse` 是 `xpath` 引擎，`rules` 全部是页面字段（`hreflang`/`alternate_domain`/`country_code`/...）；`mapping` 只处理 `site_domain`/`canonical_url` 的 `factory`，**无 `{field}` 模板** | — |
| `batch_id` | `site_info.py:83-86` | `init.mapping` `"batch_id": {"default": self.batch_id, "factory": lambda x: self.batch_id}` | 无 |
| `seed_group_code` | `site_info.py:28` `AUTO_TOPIC = True`；`site_info.py:119` `path: "es_webscraping_ecommerce_mercado_site_info_monthly"` | `parse`/`download` 不读 `seed_group_code`；`pipline` 是 `eskafka` 静态 path；**但 `AUTO_TOPIC` 与平台 `TOPIC` 可能并存**——本模块 `pipline` 的 `path` 是硬编码，不依赖 `AUTO_TOPIC`；`seed_group_code` 仍被 `add_seed_group_code_2_items` 转写（`public.py:230`） | 有 |
| `ct` | 无 `seeds` 读取 | 平台通用列 | 有 |

`events.after_request` → `is_success`（`response.status_code == 200`，不读 seeds）；`before_pipline` → `update_items`（`site_info.py:125-141`，只处理页面输出）；`pipline` 直接 `eskafka`。
`init.mapping` 是唯一映射（`site_info.py:81-88`）。**本分组不读任何种子表的业务字段**。

### 建议完整字段列表

```json
[
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "batch_id", "fieldAliasName": ""}
]
```

### 逐项修改动作

| fieldName | fieldAliasName | 动作 | 修改原因与代码依据 |
| --- | --- | --- | --- |
| `seed_group_code` | `""` | 保留 | `AUTO_TOPIC = True`（`site_info.py:28`）+ `add_seed_group_code_2_items`（`public.py:230`） |
| `ct` | `""` | 保留 | 平台通用列 |
| `batch_id` | `""` | 新增（加固） | `site_info.py:83-86` init mapping 兜底；`pipline` 静态 `path` 不依赖它，但 `eskafka` 流水线 `mapping` 缺省可能把 `batch_id` 写空；`__main__` 的 `survey`（`site_info.py:151`）也带 `batch_id` |

### 已核对但不加的字段

`site`/`category_id`/`cat_name`/`cat_name_cn`/`num`/`shop_id`/`sku_id`/`swa_level`：`site_info.py` 不读。`country_code`/`site_domain` 等是**输出字段**（xpath 解析结果），不是种子字段。

---

## 待确认事项（按优先级）

1. **`page_no`（蓝鲸商品列表）不在种子表 22 列内（高）**
   - 依据：`spiders/bluewhale/items_search.py:261, 354, 522` 读/写 `page_no`，`init.mapping` 无 `page_no` 默认值，`items_search.py:260` 的 `category_id` 缺省变 `MLB1055` 也是同样问题；但 `briefs/Mercado.json` 的 22 列无 `page_no`。
   - 影响：如果不允许，蓝鲸商品列表翻页（`turn_page` `__key__: page_no`）拿不到页面号，虽然 `seeds.get("page_no") or 1` 有默认 1，**首次请求能跑，但 turn_page 回写的 `page_no` 会变成空**。若平台只允许表内列，需走 seeds_group 注入或改 spider。
   - 操作：单分组试探（只加 `page_no`），`batchEditSeedField` 后 `getSeedFields` 回读看是否拒绝/丢弃。
   - 注意：`spiders/bluewhale/items_search.py:354` 的 `set_sort` 也读 `page_no`，影响排序序号 `sort`；`items_search.py:468` 的 `parse.mapping` `page_no` 也吃 `{page_no}`。

2. **真实 `site` 列在 3 个带 `sku_id` 别名的分组里漏配（高）**
   - 依据：`spiders/comment.py:158`、`spiders/comment.py:148`、`spiders/comment.py:149`；`spiders/shop/expand.py:487, 494`。
   - 当前配置的 `sku_id` 别名（`site`/`site_id`）**不能替代真实 `site` 列**：`download.url` 的 `{site}` 模板要真实 `site`（种子表有）。
   - 本方案已在分组 10/11/12 的字段清单里**补了 `site`（无别名）**，并**保留了 `sku_id` 的两条别名**（不删，因为 `init.mapping` 的 `factory` 接 `sku_id`）。
   - 需负责人确认：补 `site` 之后，`init.mapping` 的 `site` factory（`comment.py:148`）会把它覆盖成域名形态，`download.url` 仍正确，但要确认没有其它地方拿 `seeds["site"]` 当站点码用（`comment.py` 无，`expand.py` 无）。

3. **`num` 是否在种子 SQL 里赋值（蓝鲸行业趋势）（中）**
   - 依据：`spiders/bluewhale/sold_his.py:105` `seeds.get("num")`；`sold_his.py:25-38` 无 `num` 时兜底算“2023-09-01 至今天数”。
   - 表里有 `num` 列但无注释，无法从 brief 判断在线种子是否给值。如果给值，`num` 进字段配置能带出；如果不给，加了也只是空值走兜底。**是否加 `num` 需要平台侧看种子 SQL 或 `getSeedFields` 之后回读实际值**。
   - `spiders/bluewhale/sold_his.py:176` 的 `{site_id}` 是死模板（运行时被 `prepare_request` 整体覆盖 `request.json`），**不需要为它造 `site_id` 别名**；建议后续改代码把 `{site_id}` 改成 `{site}`。

4. **`try_count` 下标读（sku 详情、评分补爬）（中）**
   - 依据：`spiders/sku_detail.py:236` `response.request.seeds['try_count']`、`spiders/sku_rate.py:100` `response.request.seeds['try_count']`。
   - `try_count` 由 `init.mapping` 的 `{'default': 0}` 提供（`sku_detail.py:94`、`sku_rate.py:213`），**不在 22 列内**，无法通过平台字段配置补。需要确认 seeds_group 引擎是否把 init mapping 与表行合并后再进队列；若不合并，需改代码成 `.get("try_count", 0)`。
   - 本方案**不为 `try_count` 加平台字段**（加了也配不出来）。

5. **`frequency` 是否纳入 sku 详情/评分补爬的字段配置（低）**
   - 依据：`sku_detail.py:151` `handle_418_and_qc` 的 `'frequency': seed.get("frequency")`；`sku_rate.py:320` 的 `record_qc` 同。
   - 只进 QC 日志，不控制翻页，不影响抓取。当前这些分组配置为空；若要配，按表内列 `frequency` 补上即可（非硬需求）。本方案保守不加，避免扩张。

6. **`site` 别名与真实 `site` 列并存时的覆盖顺序（中）**
   - 依据：`comment.py:148-149` `init.mapping` 有 `site`/`site_id` factory；`lego/core/spider/deploy.py:410-415` mapping 渲染；seeds_group 引擎的 `from_doris(..., mapping=init_mapping)` 是**在导出/消费 Kafka 阶段**套用，理论上是 `mapping` 覆盖表行同名列。
   - 需要确认 seeds_group 里 `mapping` 与表行合并的先后：若 mapping 覆盖表行，`seeds["site"]` 会被 `SITE_DOMAIN.get(sku_id[:3])` 覆盖成域名，`download.url` 正确；若表行覆盖 mapping，则 `seeds["site"]` 是站点码 `MLB`，`download.url` 也会变 `https://MLBnoindex/...`（**错误**）。这条不确定会直接影响是否要保留 `sku_id` alias `site`。**属框架行为问题，需实测或在 `depends/packages/make_seeds.py:1380-1435` 里确认 mapping 合并逻辑**。
   - 本方案建议：保留现有 alias，同时补真实 `site`；若实测确认 mapping 总是覆盖表行，则 `site` 真实列只对 `record_qc` 和 `**seeds` 输出有意义，不影响 `download.url`。

7. **`offset` / `page` / `page_size` / `scrape_time` / `page_text` 等运行时字段（中）**
   - `offset`：`comment.py:148`、`category_list.py:303`、`shop_list.py:81` 的 `init.mapping` 兜底；`category_list.py:316` `'{offset}'` 模板、`comment.py:191` `'{offset}'` 模板、`shop_list.py:327` `record_negative_prices` 读。
   - `page`：`category_list.py:299`、`shop_list.py:77`、`expand.py:486` 的 `init.mapping` 兜底。
   - `scrape_time`：`shop_list.py:79` init mapping 生成；`category_list.py:419` `parse.mapping` `'{scrape_time}'` 模板，但 `category_list.py` 的 `init.mapping` 没有 `scrape_time`（见待确认 10）。
   - `page_text`：`expand.py:496` `params.feed_id: '{page_text}'`，`expand.py:479` `__next__` 写，表里没有。
   - 这些都不在 22 列内，平台字段配置无法补，需确认首轮/翻页行为；本方案**均不加**。

8. **`page_text` 首轮空串是否影响 feed_id（中）**
   - `expand.py:497` `feed_id` 首轮是空串（`page_text` 不在 22 列），需要确认接口是否接受空 `feed_id`；若拒绝，要么代码侧改成 `page_text or "..."`，要么接受首轮失败由重试收敛。**属代码问题，不是字段配置能修的**。

9. **`batch_id` 进字段配置后与 `self.batch_id` 的一致性（中）**
   - 多个模块的 `parse.mapping` 是 `{'batch_id': {'default': self.batch_id}}`（如 `category_list.py:426`、`shop_list.py:184`、`info_new.py:144`、`items_search.py:466`），也有模块的 `record_qc` 用 `self.batch_id`（`comment.py:107`）。`batch_id` 进平台字段配置后，平台下发值会覆盖 `self.batch_id` 写入的映射。如果种子表 `batch_id` 与调度 `self.batch_id` 不同源，两个值会打架。
   - 操作：确认平台种子表的 `batch_id` 是否就是调度批次（`docs/Mercado_OPS.md:72` 记 `seed_batch_id` 与调度 `batch_id` 在待命种子池场景**可能不一致**）。**若存在不一致，建议不给这些分组配 `batch_id`，让 `init.mapping` 用 `self.batch_id` 兜底更安全**。

10. **`scrape_time` 模板缺 init mapping（中）**
    - 依据：`spiders/category/category_list.py:419` `parse.mapping` 有 `"scrape_time": {"default": '{scrape_time}'}`，但 `category_list.py:298-304` 的 `init.mapping` 没有 `scrape_time` 默认值（`Products` 的 `init.mapping` 有，`category_list.Android` 没有）。
    - 后果：`{scrape_time}` 渲染成空串；`category_list.py:243,270` 的 `record_qc` `seed.get('scrape_time')` 一直是 `None`；结果表对应列可能为空。**属代码/种子字段问题**——可将 `scrape_time` 列（表里没有）从 parse mapping 去掉，或在 `init.mapping` 里补 `{'scrape_time': {'default': ...}}`。**不是平台字段配置能修的**。

11. **`batchEditSeedField` 是覆盖还是合并、删字段是否生效（高）**
    - 见 `acquisition/国内采集平台种子分组字段配置流程.md`「待确认」：只验证过单分组新增 2 个字段，多分组批量、非空别名、字段顺序、删除字段都没验证。
    - 本方案所有“新增/改别名”都要**先单分组、单变量、`getSeedFields` 回读**确认再推广；重复 `fieldName` 不同 alias 的组合（`sku_id` 三条）**没有任何已确认的批量提交样例**，提交前先在一个评论分组上验证。

12. **`spiders/category/categories.py` 旧类 `Category` 与 `CategoryNew` 的同名字段**
    - `Category`（`categories.py:9`）也有 `site`/`batch_id`/`seed_group_code` 依赖，但不在 19 个在线分组；若以后有旧分组要改，按同样清单处理。

13. **`spiders/shop/base.py` 未提交改动对 `InfoNew`/`InfoNewV1` 的潜在影响**
    - 工作区把 `before_put_seeds` 改为 `after_put_seeds` 的 `assemble_the_seeds`（`spiders/shop/base.py:21-25`），但 `InfoNewV1` 继承 `Products`，不继承 `Base`（`info_new.py:42`），当前不受影响。`spiders/shop/info.py` 的 `Info(Base)` 不在线于本 brief，若未来启用会受影响（它需要 `shop_id` 输入 `assemble_the_seeds`，而 `Info` 的 `init` 是 `seeds_group` 无 mapping）。
    - 本方案不对 `Base`/`Info` 做事，记一笔备查。

---

## 附：核对方法与框架行为依据

- 未调用平台接口、未写数据库、未修改任何爬虫代码、未 commit/push；结论来自阅读工作区代码与 `briefs/Mercado.json`。
- 关键框架源码依据：
  - `D:/envs/lego_312/Lib/site-packages/lego/core/spider/deploy.py:216-232`：`make_request` 用 `seeds.get("$config", 0)` 选 `download` 段，调用 `make_request.config2request(config={k:v ...}, base=__env__['seeds'], render=__env__['__render__'])`。
  - `D:/envs/lego_312/Lib/site-packages/lego/packages/make_request.py:5-25`：`config2request` 用 `render_template(..., errors='fill', null="convert")`。
  - `D:/envs/lego_312/Lib/site-packages/lego/core/spider/deploy.py:410-415`：`parse` 的 `mapping` 用 `universal.render_template(setting['mapping'], __env__['response'].request.seeds, errors="fill", null="convert")`。
  - `D:/envs/lego_312/Lib/site-packages/lego/utils/universal.py:191-232`：`template.format(**base)`；`errors == 'fill'` 时 `base.setdefault(e.args[0], "")`，缺字段渲染成空字符串；`::` 前缀按函数处理（本仓库只出现 `int::{shop_id}`）。
  - `D:/envs/lego_312/Lib/site-packages/depends/packages/storage.py:183-194`：`get_topic(_seed_group_code)` 在 `$AUTO_TOPIC` 为真时用 `seed_group_code` 拼 `es_webscraping_sgc_{_seed_group_code}_{env}`。
  - `D:/envs/lego_312/Lib/site-packages/depends/packages/public.py:223-242`：`add_seed_group_code_2_items` 从 `items.request['seed_group_code']` 取值并 `setdefault`。
  - `D:/envs/lego_312/Lib/site-packages/depends/templates/v1.py:470-478`：`put_batch_id` 在 `before_put_seeds` / `before_save_status` 给 seeds 打 `batch_id`。
  - `D:/envs/lego_312/Lib/site-packages/depends/packages/make_seeds.py:1225-1450`：`from_seeds_group` 把 `mapping` 并入 `init_kwargs`、对 `from_doris` 默认注入 `seed_group_code`（`seeds_queue.queue_id`）和 `is_make_up`。
- 平台字段配置流程与已验证边界见 `acquisition/国内采集平台种子分组字段配置流程.md`；本文新增的动作**均未在平台实测**。
