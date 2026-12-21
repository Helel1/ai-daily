# Rakuten 国内采集平台种子分组字段修改方案

最后核验：2026-12-16（基于本地工作区代码静态分析；未修改平台配置、未写数据库、未改爬虫代码、未提交 git）

## 最终执行规则（2026-12-16 修订，覆盖下文旧建议）

1. **已经配置了的种子分组不再改动**：`acq_seed_field` 非空的分组保持现状，不新增、不删除、不改别名。
2. **待命种子池不配置 `batch_id`**：`standby_seed=1` 的分组不在平台字段配置里加 `batch_id`，统一放到代码中处理。

本项目 6 个在线种子分组当前 `acq_seed_field` 均为非空配置，按规则 **全部不修改**：

| 种子分组 | seedId | standby_seed | 当前配置 | 最终动作 |
| --- | --- | --- | --- | --- |
| 【Rakuten】sku库存模块 | `1966458482434101249` | 0 | 已配置 4 个字段 | **不修改** |
| 【Rakuten】品类信息 | `1966456213232619522` | 1 | 已配置 2 个字段 | **不修改** |
| 【Rakuten】商品榜单 | `1966458336439635970` | 1 | 已配置 3 个字段 | **不修改** |
| 【Rakuten】店铺撞库 | `1966457323807952897` | 1 | 已配置 3 个字段 | **不修改** |
| 【Rakuten】店铺遍历 | `1966457908540936193` | 0 | 已配置 4 个字段 | **不修改** |
| 【Rakuten】旗舰店拓展 | `1966457323803758593` | 1 | 已配置 2 个字段 | **不修改** |

> 下文旧方案中“补 `batch_id`”“处理 `seed_category_id`”等建议已废止，以本表为准。

## 结论

6 个在线种子分组的当前 `acq_seed_field` 均已非空，按最终规则 **全部不修改**。原分析中的 `batch_id` 补充、`$config` 确认和 `seed_category_id` 缺口均转为代码侧或后续单独评估，不在本次平台字段修改范围内。

| # | 种子分组 / seedId | seed_code | 调度 | spider | 当前字段数 | 建议字段数 | 变更量 | 是否表内缺口 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 【Rakuten】sku库存模块 `1966458482434101249` | `Rakuten_daily` | 0（停用） | `spiders.spu.info.APP` | 4 | 4 | **无**（已完整，原样保存） | 无 |
| 2 | 【Rakuten】品类信息 `1966456213232619522` | `Rakuten_monthly` | 1（启用） | `spiders.category.V1` | 2 | 3 | 新增 `batch_id`；`seed_category_id` 待确认 | **有 1 处（不在表列里）** |
| 3 | 【Rakuten】商品榜单 `1966458336439635970` | `Rakuten_daily` | 1（启用） | `spiders.rank.Daily` | 3 | 4 | 新增 `batch_id` | 无 |
| 4 | 【Rakuten】店铺撞库 `1966457323807952897` | `Rakuten_monthly` | 1（启用） | `spiders.shop.hit.V2` | 3 | 3（可选 +1） | 无必改；`batch_id` 可选 | 无 |
| 5 | 【Rakuten】店铺遍历 `1966457908540936193` | `Rakuten_weekly` | 0（停用） | `spiders.shop.traverse.V1` | 4 | 4（可选 +1） | 无必改；`category_id` 待确认 | 无 |
| 6 | 【Rakuten】旗舰店拓展 `1966457323803758593` | `Rakuten_monthly` | 1（启用） | `spiders.shop.official.V1` | 2 | 3 | 新增 `batch_id` | 无 |

最需要决策的两点：

1. **种子表只有 10 列**（`briefs/Rakuten.json` `table_columns`）：`batch_id, gen_uuid, seed_group_code, shop_id, item_url, category_id, host_ip, modify_at, ct, seed_group_code2`。**没有** `seed_category_id`、`page`、`start`、`offset`、`$config`、`tag_id`、`min_price`、`max_price`、`selected_tag_group_id` 等字段名。
2. **`category.py:74` 的 `url` 用 `{seed_category_id}` 模板渲染**（`spiders/category.py:66-75`），而 `seed_category_id` 不在表里 —— 这是唯一一个“代码硬要、平台配不了”的缺口。

---

## 仓库核对

| 项目 | 值 |
| --- | --- |
| 本地仓库 | `D:/projects/Rakuten` |
| 本地 origin | `https://1.14.197.109/webscraping/ecommerce/Rakuten.git`（fetch/push 同） |
| 平台 git_url | `https://10.0.0.184/webscraping/ecommerce/Rakuten.git` |
| remote 核对 | **仅主机别名不同，仓库路径完全一致**（`/webscraping/ecommerce/Rakuten.git`），视为同一仓库的两个访问入口，不构成阻塞 |
| 分支 | `master`，跟踪 `origin/master`（`git status -sb` → `## master...origin/master`，无 ahead/behind） |
| HEAD | `ab3b98add21d658385813d5567a53fad47557cf1` `feat: 结果表 URL 字段去协议和域名 (zentao#27315)`（2026-12-07） |
| working tree | **干净**：`git diff --cached` 无输出；只有 6 条未跟踪路径（见下表），无被修改/删除的跟踪文件 |

未跟踪路径（分析一律以当前工作区为准）：

| 路径 | 说明 | 与种子字段关系 |
| --- | --- | --- |
| `.idea/` | JetBrains 配置 | 无 |
| `logs/` | 本地运行日志 | 无 |
| `spiders/__pycache__/`、`spiders/shop/__pycache__/`、`utils/__pycache__/` | Python 缓存 | 无 |
| `spiders/shop/hit1.py` | 未纳入版本库的旧版撞库脚本副本（与 `hit.py` 差异为缺失 `remove_url_domains`、`V2` 用 `auto_increment` 而非 `seeds_group`）；不在任何种子分组映射的 spider 入口内 | **不参与本方案**。它 `init.engine=auto_increment`（不是 `seeds_group`），线上分组 4 实际跑的是 `hit.py` 的 `V2` |

> 综上：**本次不存在未提交的已跟踪文件修改**，不需要在方案里记录脏 diff。

### 种子表列（`ecommerce_rakuten_base_seed_fdc`，10 列，来自 `briefs/Rakuten.json`）

```text
batch_id(date), gen_uuid(varchar), seed_group_code(varchar), shop_id(varchar),
item_url(varchar), category_id(varchar), host_ip(varchar), modify_at(bigint),
ct(bigint), seed_group_code2(varchar)
```

**没有** `seed_category_id`、`page`、`start`、`offset`、`$config`、`tag_id`、`min_price`、`max_price`、`selected_tag_group_id`、`category_name`、`frequency`、`batch_id` 以外的任何调度/翻页字段。

### 6 个分组共用、必须全部保留的基础字段

| 字段 | 为什么必须有 | 依据 |
| --- | --- | --- |
| `seed_group_code` | 全部 spider 都 `AUTO_TOPIC = True`，结果 topic 用 `seed_group_code` 拼；`add_seed_group_code_2_items` 在 `before_pipline` 给 items 补 `seed_group_code` | `spiders/rank.py:18`、`spiders/category.py:22`、`spiders/shop/hit.py:114`（V2）、`spiders/shop/traverse.py:24`、`spiders/shop/official.py:15`、`spiders/spu/info.py:198`；`depends/packages/storage.py:193-194`；`depends/packages/public.py:230`（`items.request['seed_group_code']`） |
| `batch_id` | `row_keys` 里出现 `batch_id`（商品榜单/店铺遍历/旗舰店/SPU）；spider 初始化时 `mapping` 用 `self.batch_id`，但**工作进程阶段**读的是 seeds 里的 `batch_id` | 见各分组明细；`spiders/rank.py:139`、`spiders/shop/traverse.py:160`、`spiders/shop/official.py:136`、`spiders/spu/info.py:397,405` |
| `ct` | 平台通用时间列，spider 不读，保留现状即可 | — |

### 共用框架级依赖（非种子表字段）

| 依赖 | 位置 | 说明 |
| --- | --- | --- |
| `$config` 选择 download/parse 段 | `lego/core/spider/deploy.py:216-232`（`make_request`：`load_config(key="download", default={}, index=seeds.get("$config", 0))`）、`:291-296`（`parse`：`index=response.request["$config", 0]`） | `$config` **不是**种子表列；没有时默认 `0`，只对“只有 1 套 download/parse”的 spider 无影响 |
| `$queue_id` | `depends/packages/make_seeds.py:1445`（`mapping['$queue_id'] = {"default": seeds_queue.queue_id}`） | seeds_group init 阶段注入，不是平台字段 |
| `$config` 常量别名模式 | 任务 prompt 提到的 `fieldName "0" alias "$config"`、`fieldName "1" alias "page"` | **Rakuten 种子表里没有 `0`/`1` 这类列**，本方案**不推荐**用常量别名冒名顶替；`$config` 已在 init mapping 侧兜底（见各分组说明） |
| `hidden` 模板缺失 → 空串 | `lego/packages/make_request.py:18-24`（`errors='fill'`）、`lego/utils/universal.py:191-230`（`base.setdefault(e.args[0], "")`） | `{field}` 在 seeds 中不存在时渲染成空字符串，**不会报错但会把 URL/参数拼成空值**，因此缺口必须登记 |
| `parse.mapping` 缺字段同样变空串 | `lego/core/spider/deploy.py:410-415`（`render_template(setting['mapping'], response.request.seeds, errors="fill", null="convert")`） | 同上；且若 `mapping` 目标是产物字段（如 `category_id`）则只会写进 items，不影响 seeds |

---

## 范围汇总表

| # | 种子分组 | seedId | seed_code | 调度 | 当前字段 | 建议字段 | 变更 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 【Rakuten】sku库存模块 | `1966458482434101249` | `Rakuten_daily` | 0 | `item_url`,`ct`,`seed_group_code`,`batch_id` | 同上 + 保留 | 无动作（建议原样保存） |
| 2 | 【Rakuten】品类信息 | `1966456213232619522` | `Rakuten_monthly` | 1 | `ct`,`seed_group_code` | 当前 + `batch_id`（+ `seed_category_id` 待确认） | 新增 `batch_id`；`seed_category_id` 待确认 |
| 3 | 【Rakuten】商品榜单 | `1966458336439635970` | `Rakuten_daily` | 1 | `category_id`,`ct`,`seed_group_code` | 当前 + `batch_id` | 新增 `batch_id` |
| 4 | 【Rakuten】店铺撞库 | `1966457323807952897` | `Rakuten_monthly` | 1 | `shop_id`,`ct`,`seed_group_code` | 当前（+ 可选 `batch_id`） | 无必改；`batch_id` 可选 |
| 5 | 【Rakuten】店铺遍历 | `1966457908540936193` | `Rakuten_weekly` | 0 | `shop_id`,`ct`,`seed_group_code`,`batch_id` | 当前（+ 可选 `category_id` 待确认） | 无必改；`category_id` 待确认 |
| 6 | 【Rakuten】旗舰店拓展 | `1966457323803758593` | `Rakuten_monthly` | 1 | `ct`,`seed_group_code` | 当前 + `batch_id` | 新增 `batch_id` |

> 6 个分组**都没有任何“重复 fieldName 不同 alias”** 的条目；`briefs` 回传的 `current_fields` 里每个 fieldName 唯一，全部 `fieldAliasName` 为空字符串。

---

## 1. 【Rakuten】sku库存模块（seedId `1966458482434101249`）

- 调度：`schedule_run_flag = 0`（停用）
- seed_code：`Rakuten_daily`
- spider：`spiders/spu/info.py` 的 `APP` 类（`info.py:194-198`，`BATCH_ID_ALIAS = "daily"`、`AUTO_TOPIC = True`）
- 产出：`webscraping_ecommerce_rakuten_shop_ranking_daily`、`webscraping_ecommerce_rakuten_spu_detail_daily`、`webscraping_ecommerce_rakuten_spu_standard_qc`

### 当前平台配置

```json
[
  {"fieldName": "item_url", "fieldAliasName": ""},
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "batch_id", "fieldAliasName": ""}
]
```

### 代码依赖定位

| 种子字段 | 位置 | 关键片段 | 是否已配 |
| --- | --- | --- | --- |
| `item_url` | `spiders/spu/info.py:241-247` | `"init": [{"engine": "seeds_group", "mapping": {"item_url": {"factory": lambda x: "https://" + x if not x.startswith("https://") else x}}}]` | 已配 |
| `item_url` | `spiders/spu/info.py:269` | `"json"` 里 `"itemUrl": "{item_url}"`（**download 模板**） | 已配 |
| `item_url` | `spiders/spu/info.py:215-216` | `__pre_scripts__`: `item_url = seeds.get('item_url')`；`illegal = re.search(r'(/book/)|(/biccamera/)|(/stylife/)', item_url)` | 已配 |
| `item_url` | `spiders/spu/info.py:420-423` | `_record_qc`: `seed.get('item_url')`、`"seed_id": seed.get("item_url")` | 已配 |
| `batch_id` | `spiders/spu/info.py:397,405` | `pipline` 的 `row_keys: ["batch_id", "shop_id", "spu_id"]` / `["batch_id", "shop_id", "spu_id", "sku_id"]` | 已配 |
| `batch_id` | `spiders/spu/info.py:431` | `"batch_id": seed.get("batch_id")`（QC） | 已配 |
| `seed_group_code` | `spiders/spu/info.py:198`（`AUTO_TOPIC = True`） | `depends/packages/storage.py:193-194` 拼 `es_webscraping_sgc_{seed_group_code}_{prod}` | 已配 |
| `seed_group_code` | `spiders/spu/info.py:436` | `_record_qc`: `"seed_group_code": seed.get("seed_group_code")` | 已配 |
| `frequency` | `spiders/spu/info.py:427` | `"frequency": seed.get("frequency")`（只进 QC 日志） | 表内无此列；读不到就是 `None`，不阻塞 |
| `shop_id` / `spu_id` / `sku_id` | `spiders/spu/info.py:397,405` | 只出现在 `row_keys` 和 `rules`；是**产物字段**（parse 产出），不是种子字段 | 不要加 |

`download`（`spiders/spu/info.py:249-320`）只有一处 `{item_url}` 模板（`info.py:269`），`headers` 全字面量，`params`/`body` 无模板（是 `json`），无 `fmt`/`eval::`/`int::`，无 `match`/`factory`。
`parse`（`spiders/spu/info.py:321-391`）的 `rules` 与 `mapping` 里没有 `{field}` 模板（`mapping` 只有 `item_url` 和 `category_list` 两个字面 factory）。
`events`（`spiders/spu/info.py:202-239`）：`after_request` → `_record_qc` + `is_success`（`__pre_scripts__` 读 `seeds.get('item_url')`），`before_request` → `token.set_token`（不读 seeds）。无 `before_pipline`/`after_pipline`。

`base`/继承：`APP(v1.BasicSpiderTemplates)`（`spiders/spu/info.py:194`）—— 基类 `depends/templates/v1.py:470-478` 的 `put_batch_id` 会在 `before_put_seeds` / `before_save_status` 给 seeds 打 `batch_id`，所以 `batch_id` 进 seeds 也有兜底。

### 建议字段 JSON 数组

```json
[
  {"fieldName": "item_url", "fieldAliasName": ""},
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "batch_id", "fieldAliasName": ""}
]
```

### 逐项动作

| fieldName | alias | 动作 | 原因与依据 |
| --- | --- | --- | --- |
| `item_url` | `""` | 保留 | `spiders/spu/info.py:269` download `json.params.itemUrl = "{item_url}"`；`info.py:215` `seeds.get('item_url')`；`info.py:423` QC `seed_id`；`info.py:245` init mapping 兜底 |
| `ct` | `""` | 保留 | 表列存在，平台通用列；spider 不读 |
| `seed_group_code` | `""` | 保留 | `AUTO_TOPIC = True`（`info.py:198`）+ `depends/packages/storage.py:193-194`；`info.py:436` QC |
| `batch_id` | `""` | 保留 | `row_keys`（`info.py:397,405`）+ `info.py:431` QC、`depends/templates/v1.py:470-478` `put_batch_id` 兜底 |
| `frequency` | — | 不加 | `info.py:427` 只写 QC，读不到为 `None`；表内无此列 |
| `shop_id` / `spu_id` / `sku_id` / `category_id` | — | 不加 | `row_keys` 与 `rules` 里的**产物字段**，不是种子字段 |
| `gen_uuid` / `host_ip` / `modify_at` / `seed_group_code2` | — | 不加 | 平台维护列；`seed_group_code2` 是空注释列，仓库无任何读取 |

---

## 2. 【Rakuten】品类信息（seedId `1966456213232619522`）

- 调度：`schedule_run_flag = 1`（启用）
- seed_code：`Rakuten_monthly`
- spider：`spiders/category.py` 的 `V1` 类（`spiders/category.py:19-22`，`AUTO_TOPIC = True`）
- 产出：`webscraping_ecommerce_rakuten_category_info_weekly`

### 当前平台配置

```json
[
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""}
]
```

### 代码依赖定位

| 种子字段 | 位置 | 关键片段 | 是否已配 | 是否表内列 |
| --- | --- | --- | --- | --- |
| `seed_category_id` | `spiders/category.py:74` | `"url": "https://www.rakuten.co.jp/category/{seed_category_id}/"`（**download 模板，硬缺口**） | **无** | **否** |
| `seed_category_id` | `spiders/category.py:246` | `self.put_seeds(seeds={**response.request.seeds, **item, "seed_category_id": item["category_id"]})`（继续爬子分类时注入） | 无 | 否 |
| `$config` | `spiders/category.py:30,36` | `"match": "items.request['$config'] == 0"`、`"match": "response.request['$config'] == 1"` | 无 | 否（`init.mapping` `{"$config": {"default": 0}}`，`category.py:51`） |
| `$config` | `spiders/category.py:51` | `"$config": {"default": 0}`（init mapping） | 无 | 否 |
| `batch_id` | `spiders/category.py:50` | `"batch_id": {"factory": lambda x: self.batch_id}`（init mapping） | **无** | 是（`date`，建议补） |
| `batch_id` | `spiders/category.py:170` | `"row_keys": ["batch_id", 'category_id']` | 无 | 是 |
| `seed_group_code` | `spiders/category.py:22`（`AUTO_TOPIC = True`） | topic 拼接 | 已配 | 是 |
| `category_id`（产物） | `spiders/category.py:232` | `record["category_id"] = node["id"]`（`extract_categories` 产物字段） | — | 是，但**本分组不读种子 `category_id`**；平台当前也未配（**不要盲加**，理由见下） |

`download`（`spiders/category.py:55-90`）：2 段（index 0 = `/category/` 无模板；index 1 = `/category/{seed_category_id}/`）。两段都只用 `headers`，无 `params`/`body`/`json`，无 `fmt`/`eval::`/`int::`，无 `match`/`factory`。
`parse`（`spiders/category.py:91-164`）：`engine: xpath` + 1 个 xpath mapping + `{"engine": self.extract_categories}`；`mapping` 里没有 `{field}` 模板（`category1_id`/`category2_id`/`seed_category_id` 都是规则内产物）。
`events`（`spiders/category.py:27-45`）：`before_pipline` → `next_step`（`match: "items.request['$config'] == 0"`）；`after_request` → `is_success`（`match: "response.request['$config'] == 1"`）。

**关于 `category_id` 不要加**：`spiders/category.py` 只在 `extract_categories`（`category.py:232`）里构造产物 `category_id`，不读 `seeds['category_id']`；它也不是 `row_keys` 的种子来源。种子表列里虽然有 `category_id`，但本分组没有“种子侧 `category_id`”的语义 —— **属于“表里有列、代码不读”，不推荐为它加字段**。

**`$config` 为什么不需要平台字段**：`category.py:51` 的 `init.mapping` 里 `"$config": {"default": 0}` 在 seeds 投进队列之前就写好了（`seeds_group` 引擎的 init mapping，见 `depends/packages/make_seeds.py:1444-1461`），而且首段（`$config=0`）之后 `next_step` 自增（`spiders/category.py:30-32`，`lego/packages/scripts.py:221-330` 的 `__key__` 默认 `'$config'`）。平台表无 `$config` 列 —— 走 init mapping 即可，不要用 `fieldName "0" alias "$config"` 这种常量别名硬塞。

### 建议字段 JSON 数组

**可直接提交版（只动表内列）**：

```json
[
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "batch_id", "fieldAliasName": ""}
]
```

**含待确认项的扩展版（需平台接受非表列 fieldName 后再用）**：

```json
[
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "batch_id", "fieldAliasName": ""},
  {"fieldName": "seed_category_id", "fieldAliasName": ""}
]
```

### 逐项动作

| fieldName | alias | 动作 | 原因与依据 |
| --- | --- | --- | --- |
| `ct` | `""` | 保留 | 表列存在；spider 不读，保持现状 |
| `seed_group_code` | `""` | 保留 | `AUTO_TOPIC = True`（`category.py:22`）；`depends/packages/storage.py:193-194` |
| `batch_id` | `""` | **新增** | `category.py:50` init mapping 有 `batch_id` 兜底，但 `category.py:170` 的 `row_keys` 要 `batch_id`；补字段让工作进程阶段也读到 seeds 的 `batch_id` |
| `seed_category_id` | `""` | **待确认，暂不提交** | 硬缺口：`spiders/category.py:74` 的 download `url` 直接渲染 `{seed_category_id}`。它**不在 10 列表内**（`briefs/Rakuten.json`）。现路径：`category.py:246` 子分类递归 `put_seeds` 时会注入 `seed_category_id`；**首轮种子若表行没有该值**，`errors='fill'`（`lego/packages/make_request.py:18-24`）会把 URL 渲染成 `https://www.rakuten.co.jp/category//` —— 首轮结果取决于种子表/init 侧有没有这个值。**不要盲目加进平台字段配置**，先按待确认 1 做单变量验证 |
| `$config` | — | 不加 | `category.py:51` init mapping 已 `{"$config": {"default": 0}}` 兜底；表内无该列；见上面“常量别名模式”说明 |
| `category_id` | — | 不加 | 本分组只在产物侧构造（`category.py:232`），不读种子侧 `category_id`；表列存在 ≠ 代码需要 |
| `gen_uuid` / `host_ip` / `modify_at` / `shop_id` / `item_url` / `seed_group_code2` | — | 不加 | 本分组不读；表内列存在但无用途 |

---

## 3. 【Rakuten】商品榜单（seedId `1966458336439635970`）

- 调度：`schedule_run_flag = 1`（启用）
- seed_code：`Rakuten_daily`
- spider：`spiders/rank.py` 的 `Daily` 类（`spiders/rank.py:16-18`，`AUTO_TOPIC = True`）
- 产出：`webscraping_ecommerce_rakuten_list_daily`、`webscraping_ecommerce_rakuten_spu_standard_qc`

### 当前平台配置

```json
[
  {"fieldName": "category_id", "fieldAliasName": ""},
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""}
]
```

### 代码依赖定位

| 种子字段 | 位置 | 关键片段 | 是否已配 |
| --- | --- | --- | --- |
| `category_id` | `spiders/rank.py:77` | `"gid": "{category_id}",  # 品类 ID`（**download params 模板**） | 已配 |
| `category_id` | `spiders/rank.py:124` | `"category_id": {"factory": int, "default": "{category_id}"}`（**parse mapping**） | 已配 |
| `category_id` | `spiders/rank.py:139` | `row_keys: ['shop_id','spu_id','batch_id','category_id']` | 已配 |
| `category_id` | `spiders/rank.py:150` | `"seed_id": seed.get("category_id")`（QC） | 已配 |
| `start` | `spiders/rank.py:78` | `"start": "{start}",  # 从第几条数据开始获取`（download 模板） | 表内无列；`rank.py:65` init mapping `"start": {"default": 1}` + `before_pipline` 的 `turn_page`（`rank.py:47-57`，`__key__: "start"`，`__next_step__: "+ len(items)"`） |
| `offset` | `spiders/rank.py:79` | `"offset": "{offset}"`（download 模板） | 表内无列；`rank.py:66` init mapping `"offset": {"default": 1000}` |
| `batch_id` | `spiders/rank.py:64` | `"batch_id": {"factory": lambda x: self.batch_id}`（init mapping） | **无**（表列有，但建议补；理由同分组 2） |
| `batch_id` | `spiders/rank.py:139,159` | `row_keys` 与 QC `seed.get("batch_id")` | 无 |
| `seed_group_code` | `spiders/rank.py:18`（`AUTO_TOPIC = True`） | topic 拼接 | 已配 |
| `seed_group_code` | `spiders/rank.py:164` | `"seed_group_code": seed.get("seed_group_code")`（QC） | 已配 |
| `$config` | — | 本 spider 只有 1 套 download + 1 套 parse，`$config` 恒为 0，**不需要** | — |
| `frequency` | `spiders/rank.py:155` | QC 里 `seed.get("frequency")` 只写日志 | 表内无列 |

`download`（`spiders/rank.py:70-94`）：1 段；`params` 里 3 个模板（`gid`=`{category_id}`、`start`=`{start}`、`offset`=`{offset}`），`headers` 全字面量，无 `body`/`json`。
`parse`（`spiders/rank.py:95-133`）：`engine: jsonp`；`rules` 无模板；`mapping` 里 `category_id` 用 `{"factory": int, "default": "{category_id}"}` ——**注意 `parse.mapping` 的 `{category_id}` 渲染源是 `response.request.seeds`**（`lego/core/spider/deploy.py:410-415`）；本分组 seeds 无 `category_id` 时会渲染成空串 → `int("")` 抛错，但 `process_dict_objects` 有全局 try/except 吞掉（`lego/utils/universal.py:1095-1099`）→ items 里的 `category_id` 可能保留出厂值。**既然平台已配 `category_id`，保持不动即可**。
`events`：`after_request` → `_record_qc` + `is_success`（`rank.py:27-45`）；`before_pipline` → `turn_page`（`rank.py:47-57`）。

**`$config` 不需要平台字段**：`rank.py` 只有 1 套 `download`/`parse`；`make_request` 缺省 `index=seeds.get("$config", 0)` 会取 0（`lego/core/spider/deploy.py:216-232,291-296`）。所以**不建议**加 `0`→`$config` 常量别名。

### 建议字段 JSON 数组

```json
[
  {"fieldName": "category_id", "fieldAliasName": ""},
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "batch_id", "fieldAliasName": ""}
]
```

### 逐项动作

| fieldName | alias | 动作 | 原因与依据 |
| --- | --- | --- | --- |
| `category_id` | `""` | 保留 | `spiders/rank.py:77`（download `gid`）、`rank.py:124`（parse mapping）、`rank.py:139`（`row_keys`）、`rank.py:150`（QC） |
| `ct` | `""` | 保留 | 平台通用列 |
| `seed_group_code` | `""` | 保留 | `AUTO_TOPIC`（`rank.py:18`）+ `storage.py:193-194`；`rank.py:164` QC |
| `batch_id` | `""` | **新增** | `rank.py:139` `row_keys` 需要；`rank.py:64` init mapping 已有兜底，但工作进程读的是 seeds 里的 `batch_id`；`rank.py:159` QC 用 `seed.get("batch_id")` |
| `start` | — | 不加 | 表内无该列；`rank.py:65` init mapping + `turn_page`（`rank.py:47-57`）自给；首轮从 `default: 1` 起 |
| `offset` | — | 不加 | 表内无该列；`rank.py:66` init mapping 给 `default: 1000` |
| `$config` | — | 不加 | 单配置结构；缺省即 0（`deploy.py:216-232,291-296`） |
| `frequency` | — | 不加 | QC 只写日志；表内无列 |
| `shop_id`/`spu_id`/`spu_name`/`price`/... | — | 不加 | `rules` 产物字段，不是种子字段 |
| `gen_uuid`/`host_ip`/`modify_at`/`shop_id`/`item_url`/`seed_category_id`/`seed_group_code2` | — | 不加 | 本分组不读 |

---

## 4. 【Rakuten】店铺撞库（seedId `1966457323807952897`）

- 调度：`schedule_run_flag = 1`（启用）
- seed_code：`Rakuten_monthly`
- spider：`spiders/shop/hit.py` 的 `V2` 类（`hit.py:112-114`，`AUTO_TOPIC = True`）
  - 同文件还有 `V1`（`hit.py:22-105`），用 `init.engine: auto_increment`（不是 `seeds_group`），**不绑定任何种子分组字段配置**，不在本方案范围
  - 未跟踪的 `spiders/shop/hit1.py` 是 `V1`/`V2` 的旧版副本，`init.engine=auto_increment`，也不在范围
- 产出：`webscraping_ecommerce_rakuten_shop_info_monthly`、`webscraping_ecommerce_rakuten_shop_standard_qc`

### 当前平台配置

```json
[
  {"fieldName": "shop_id", "fieldAliasName": ""},
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""}
]
```

### 代码依赖定位

| 种子字段 | 位置 | 关键片段 | 是否已配 |
| --- | --- | --- | --- |
| `shop_id` | `spiders/shop/hit.py:155` | `"url": 'https://search.rakuten.co.jp/search/mall/?sid={shop_id}'`（download 模板） | 已配 |
| `shop_id` | `spiders/shop/hit.py:161` | `'referer': 'https://search.rakuten.co.jp/search/mall/?p=1&sid={shop_id}'`（download headers 模板） | 已配 |
| `shop_id` | `spiders/shop/hit.py:147-151` | `"mapping": {"batch_id": {"factory": lambda x: self.batch_id}}`（init mapping 只有 `batch_id`，没有 `shop_id`） | 已配 |
| `shop_id` | `spiders/shop/hit.py:235` | `_record_qc`: `"seed_id": seed.get("shop_id")` | 已配 |
| `batch_id` | `spiders/shop/hit.py:148` | `"batch_id": {"factory": lambda x: self.batch_id}`（init mapping） | 无（表列有，可选补） |
| `batch_id` | `spiders/shop/hit.py:203` | `row_keys: ["shop_id"]` **不含** `batch_id`；`hit.py:243` QC `seed.get("batch_id")` | 无 |
| `seed_group_code` | `spiders/shop/hit.py:114`（`AUTO_TOPIC = True`） | topic 拼接 | 已配 |
| `seed_group_code` | `spiders/shop/hit.py:248` | `"seed_group_code": seed.get("seed_group_code")`（QC） | 已配 |
| `frequency` | `spiders/shop/hit.py:239` | QC `seed.get("frequency")`（只写日志） | 表内无列 |

`download`（`hit.py:153-170`）：1 段，`url` 和 `referer` 各 1 处 `{shop_id}` 模板；`params`/`body`/`json` 无；`headers` 其余全字面量。
`parse`（`hit.py:172-197`）：`engine: json`；`rules` 无模板；`mapping` 只有 `shop_url`（`hit.py:194-196`）。
`events`（`hit.py:119-143`）：`before_request` → `self.set_real_ua`（读 redis，不读 seeds）；`after_request` → `is_success`（`__pre_scripts__` 里只有 `response.*`，不读 seeds）。无 `before_pipline`/`after_pipline`。

**`batch_id` 建议补但不阻塞**：`row_keys` 只有 `["shop_id"]`（`hit.py:203`），没有 `batch_id`；`hit.py:148` init mapping 已用 `self.batch_id` 兜底；`hit.py:243` 的 QC 才读 `seed.get("batch_id")`。所以 `batch_id` 属 QC 日志完整性的加固，不属硬缺口 —— **当前配置可原样保留**。

### 建议字段 JSON 数组

```json
[
  {"fieldName": "shop_id", "fieldAliasName": ""},
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "batch_id", "fieldAliasName": ""}
]
```

### 逐项动作

| fieldName | alias | 动作 | 原因与依据 |
| --- | --- | --- | --- |
| `shop_id` | `""` | 保留 | `hit.py:155,161`（download URL/headers 模板）、`hit.py:235` QC |
| `ct` | `""` | 保留 | 平台通用列 |
| `seed_group_code` | `""` | 保留 | `AUTO_TOPIC`（`hit.py:114`）；`hit.py:248` QC |
| `batch_id` | `""` | **新增（可选）** | `hit.py:148` init mapping 兜底、`hit.py:243` QC。非硬缺口；因 seed 分组表列里有 `batch_id`，补齐后 QC 的 `batch_id` 与 init mapping 一致 |
| `frequency` | — | 不加 | `hit.py:239` 只写日志；表内无列 |
| `shop_name`/`shop_url`/`shop_code`/... | — | 不加 | `rules` 产物字段（`hit.py:176-192`），不是种子字段 |
| `item_url`/`category_id`/`seed_category_id`/`gen_uuid`/`host_ip`/`modify_at`/`seed_group_code2` | — | 不加 | 本分组不读 |

---

## 5. 【Rakuten】店铺遍历（seedId `1966457908540936193`）

- 调度：`schedule_run_flag = 0`（停用）
- seed_code：`Rakuten_weekly`
- spider：`spiders/shop/traverse.py` 的 `V1` 类（`traverse.py:20-24`，`AUTO_TOPIC = True`）
- 产出：`webscraping_ecommerce_rakuten_spu_list_weekly`、`webscraping_ecommerce_rakuten_shop_standard_qc`

### 当前平台配置

```json
[
  {"fieldName": "shop_id", "fieldAliasName": ""},
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "batch_id", "fieldAliasName": ""}
]
```

### 代码依赖定位

| 种子字段 | 位置 | 关键片段 | 是否已配 |
| --- | --- | --- | --- |
| `shop_id` | `traverse.py:94,102` | `params` `"sid": "{shop_id}"`；`referer` `"...?p={page}&sid={shop_id}"` | 已配 |
| `category_id` | `traverse.py:91` | `"url": 'https://search.rakuten.co.jp/search/mall/-/{category_id}/{tag_id}/'`（路径模板） | **未配**（表列有）；`init.mapping` 是 `{"engine": "seeds_group"}` 空 mapping（`traverse.py:84-87`），`category_id` 只能来自种子表行 |
| `tag_id` | `traverse.py:91` | 同上 URL 模板 | 表内无此列；由 `is_split` 写入（`traverse.py:336`），首轮可能没有 |
| `page` | `traverse.py:93,102` | `params` `"p": "{page}"`；`referer` `{page}` | 表内无列；`turn_page` 默认 `__key__='page'` 且 `seeds.setdefault(__key__, 1)`（`traverse.py:75`） |
| `max_price` / `min_price` | `traverse.py:95-96` | `"max": "{max_price}"`、`"min": "{min_price}"` | 表内无列；首轮由 `is_split` 写入（`traverse.py:348-378`） |
| `batch_id` | `traverse.py:160` | `row_keys: ['shop_id','spu_id','batch_id']` | 已配 |
| `batch_id` | `traverse.py:186,229` | QC `"batch_id": self.batch_id`（**不是** `seed.get`；用 spider 自身的，与 seeds 无直接关系） | 已配 |
| `seed_group_code` | `traverse.py:24`（`AUTO_TOPIC = True`） | topic | 已配 |
| `seed_group_code` | `traverse.py:191,234` | QC `seed.get("seed_group_code")` | 已配 |
| `category_id` | `traverse.py:301` | `selected_category_id = seeds.get('category_id') or 0`（`is_split` 里按品类拆分的基准） | 未配 |
| `category_id` | `traverse.py:194,237` | QC `"cat_id": seed.get("category_id")` | 未配 |
| `frequency` | `traverse.py:182,226` | QC `seed.get("frequency")`（只写日志） | 表内无列 |
| `tag_id` / `selected_tag_group_id` / `min_price` / `max_price` | `traverse.py:192-196,235-239` | QC 里的 `seed.get(...)`，以及 `is_split` 的拆分起点 | 表内无列；由 `is_split`（`traverse.py:300-378`）在运行时写入 |
| `$config` | `traverse.py` 无 | 只有 1 套 download + 1 套 parse | — |

`download`（`traverse.py:89-113`）：1 段；`url` 含 `{category_id}`、`{tag_id}`；`params` 含 `{page}`、`{shop_id}`、`{max_price}`、`{min_price}`；`headers` 的 `referer` 含 `{page}`、`{shop_id}`。
`parse`（`traverse.py:115-154`）：`engine: json`；`rules` 无模板（`genres.$1.id` 等是**产物字段**）；`mapping` 只有 `shop_id`/`item_url`/`shop_url`/`spu_image_url`，无 `{field}` 模板。
`events`（`traverse.py:31-83`）：
- `before_request` → `self.set_real_ua`（不读 seeds）
- `after_request` → `after_request_record_qc`（读 `shop_id`/`seed_group_code`/`min_price`/`max_price`/`category_id`/`tag_id`/`page`，`traverse.py:166-212`）+ `is_success`（`__pre_scripts__` 全 `response.*`）+ `self.is_split`
- `before_pipline` → `before_pipline_record_qc`（`traverse.py:214-259`，同上读法）+ `turn_page`（内联脚本读 `page`、`seeds.setdefault(__key__, 1)`）
- `is_split`（`traverse.py:266-382`）：读 `category_id`/`selected_tag_group_id`/`tag_id`/`max_price`/`min_price`，写新 seeds 时 `**seeds` 全量拷贝（保留 `seed_group_code`/`batch_id` 等）

**`category_id` 并未配但表列存在**：这是本分组唯一“表列有、当前配置没配、代码会读”的字段。`traverse.py:91` 的 URL 直接拼 `{category_id}` → 缺失渲染为空串（`lego/packages/make_request.py:18-24`）→ URL 变 `/search/mall/-//{tag_id}/`。首轮能否正常取决于种子表行里 `category_id` 是否有值。**建议按“可选新增”在待确认 3 中确认后再加**；平台当前配置没有它，说明线上可能依赖种子表 `category_id` 列本身有值或调度已注入，需要看实际。**推荐保守：保持现状 + 在待确认里登记。**

**`$config` 不需要**：单 download/parse 结构，缺省即 0。

### 建议字段 JSON 数组

**保守版（与当前一致，直接可用）**：

```json
[
  {"fieldName": "shop_id", "fieldAliasName": ""},
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "batch_id", "fieldAliasName": ""}
]
```

**推荐版（补 `category_id`，表列内、低风险）**：

```json
[
  {"fieldName": "shop_id", "fieldAliasName": ""},
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "batch_id", "fieldAliasName": ""},
  {"fieldName": "category_id", "fieldAliasName": ""}
]
```

### 逐项动作

| fieldName | alias | 动作 | 原因与依据 |
| --- | --- | --- | --- |
| `shop_id` | `""` | 保留 | `traverse.py:94,102` download params/headers |
| `ct` | `""` | 保留 | 平台通用列 |
| `seed_group_code` | `""` | 保留 | `AUTO_TOPIC`（`traverse.py:24`）；`traverse.py:191,234` QC |
| `batch_id` | `""` | 保留 | `row_keys`（`traverse.py:160`）；`traverse.py:84-87` 的 `init` 没有 `batch_id` mapping（`"engine": "seeds_group"` 空 mapping）—— **所以它本就依赖种子表 `batch_id`** |
| `category_id` | `""` | **待确认，暂不提交** | 表列有；`traverse.py:91` URL 模板、`traverse.py:301` `is_split` 基准、`traverse.py:194,237` QC。但当前平台配置里没有、线上已停用（`run_flag=0`），推荐先确认“是不是靠种子表行带出”，确认后再加，不要盲改 |
| `tag_id` / `page` / `max_price` / `min_price` / `selected_tag_group_id` | — | 不加 | 表内无列；由 `traverse.py:75`（`page` setdefault）、`is_split`（`traverse.py:307-378`，写 `category_id`/`tag_id`/`max_price`/`min_price`/`selected_tag_group_id`）在运行时写入 |
| `$config` | — | 不加 | 单配置结构 |
| `frequency` | — | 不加 | QC 只写日志 |
| `spu_id`/`spu_name`/`item_url`/`shop_url`/`spu_image_url`/`genres.*`/... | — | 不加 | `rules` 产物字段（`traverse.py:116-150`） |
| `gen_uuid`/`host_ip`/`modify_at`/`item_url`/`seed_category_id`/`seed_group_code2` | — | 不加 | 本分组不读 |

---

## 6. 【Rakuten】旗舰店拓展（seedId `1966457323803758593`）

- 调度：`schedule_run_flag = 1`（启用）
- seed_code：`Rakuten_monthly`
- spider：`spiders/shop/official.py` 的 `V1` 类（`official.py:12-15`，`AUTO_TOPIC = True`）
- 产出：`webscraping_ecommerce_rakuten_official_store_weekly`

### 当前平台配置

```json
[
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""}
]
```

### 代码依赖定位

| 种子字段 | 位置 | 关键片段 | 是否已配 |
| --- | --- | --- | --- |
| `$config` | `spiders/shop/official.py:28-31` | `"match": ['seeds["$config"] in [0,1]']`、`"__key__": "$config"`（`turn_page` 用 `$config` 当步骤键） | 无（`init.mapping` `{"$config": {"default": 0}}`，`official.py:40`） |
| `$config` | `spiders/shop/official.py:40` | `"$config": {"default": 0}`（init mapping） | 无 |
| `$config` | `spiders/shop/official.py:156` | `__main__` 里 `survey={"$config": 2}` —— 仅本地调试入口 | — |
| `batch_id` | `spiders/shop/official.py:39` | `"batch_id": {"factory": lambda x: self.batch_id}`（init mapping） | **无** |
| `batch_id` | `spiders/shop/official.py:136` | `"row_keys": ["batch_id", 'banner_link']` | 无 |
| `seed_group_code` | `spiders/shop/official.py:15`（`AUTO_TOPIC = True`） | topic | 已配 |
| `banner_link`/`brand_name` | `official.py:86-132` | `rules`，**产物字段**（不是种子） | — |

`download`（`official.py:43-85`）：1 段，`url`/`headers` 全字面量，**无任何 `{field}` 模板**；`params`/`body`/`json` 无。
`parse`（`official.py:86-132`）：3 个 xpath 段；`rules` 无模板；`mapping` 只有 `banner_link` factory（`official.py:99-101,115-117,127-129`）。
`events`（`official.py:19-34`）：`after_request` → `self._is_success`（不读 seeds）；`before_pipline` → `self.remove_invalid_store`（`official.py:143-146`，**不读 seeds**，只读 `items['banner_link']`）+ `turn_page`（`match`/`__key__` 都读 `$config`）。
`pipline`（`official.py:132-140`）：`eskafka`，`row_keys: ["batch_id", 'banner_link']`，`mapping: True`。

**`$config` 实际影响**：`official.py:29-30` 的 `turn_page` 用 `$config` 作 `__key__`：`match: seeds["$config"] in [0,1]`。`$config=0` 时翻页到 1；`$config=1` 时翻页到 2（`in [0,1]`）；`$config=2` 不再翻页。每段 download 都一样（只有 1 段，`index = seeds.get("$config", 0)` 对超出长度的索引取模，`lego/core/spider/deploy.py:72-75` `config[index % len(config)]`）。**所以 `$config` 在本 spider 只是“走几轮的计数器”，不区分配置段**。

**`$config` 该不该平台化**：`official.py:40` 的 `init.mapping` 已有 `{"$config": {"default": 0}}` 兜底 —— 首轮 `$config=0` → `turn_page` → 1 → 2 自动走完 3 轮。平台字段配置加 `$config` 不是硬需求。**但**：表内无 `$config` 列，若用 `fieldName "0" alias "$config"` 这种常量别名，等于“永远给 `$config` 塞常量 0”，反而会**卡死翻页状态**（每轮 seeds 的 `$config` 都是 0，`turn_page` 每次都把它变 1 但下一轮被常量覆盖）—— **坚决不推荐**。保持现状。

### 建议字段 JSON 数组

**当前可用版**：

```json
[
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "batch_id", "fieldAliasName": ""}
]
```

### 逐项动作

| fieldName | alias | 动作 | 原因与依据 |
| --- | --- | --- | --- |
| `ct` | `""` | 保留 | 平台通用列 |
| `seed_group_code` | `""` | 保留 | `AUTO_TOPIC`（`official.py:15`）+ `storage.py:193-194` |
| `batch_id` | `""` | **新增** | `official.py:136` `row_keys` 要 `batch_id`；`official.py:39` init mapping 已有兜底，但工作进程读 seeds 里 `batch_id` |
| `$config` | — | **不加** | `official.py:40` init mapping 已 `{"$config": {"default": 0}}`；`turn_page` 用 `$config` 当步骤键做 0→1→2 三轮计数（`official.py:29-31`）；**用常量别名 `0`→`$config` 反而会把计数卡死**，绝不能用 |
| `banner_link` / `brand_name` | — | 不加 | `rules` 产物字段 |
| `gen_uuid`/`host_ip`/`modify_at`/`shop_id`/`item_url`/`category_id`/`seed_category_id`/`seed_group_code2` | — | 不加 | 本分组不读 |

---

## 待确认事项（按优先级）

1. **`seed_category_id` 能不能写进 `batchEditSeedField`（最高优先级，影响分组 2）**
   - 依据：`spiders/category.py:74` 的 download `url` 用 `{seed_category_id}` 渲染，而 `ecommerce_rakuten_base_seed_fdc` 10 列里没有它（`briefs/Rakuten.json` `table_columns`）。
   - 现路径：子分类递归时 `category.py:246` `put_seeds(... "seed_category_id": item["category_id"])` 注入；**首轮种子**取决于种子表/init 侧有没有这个值；若无，`errors='fill'` 会渲染成 `https://www.rakuten.co.jp/category//`（`lego/packages/make_request.py:18-24`）。
   - 操作：对分组 2 做单变量试探（先只加 `{"fieldName": "seed_category_id", "fieldAliasName": ""}`），`batchEditSeedField` 后立刻 `getSeedFields` 回读：确认平台是拒绝、静默丢弃，还是接受并让 `seed_category_id` 进入 seeds。**未验证前不要提交含 `seed_category_id` 的字段列表**。
   - 另一条路：平台不接受非表列 → 代码侧兜底（但本次任务不改爬虫代码，只记为后续建议：`url` 里 `{seed_category_id}` 改成 `{category_id}` 兜底，或首轮改走 `init` 的 `sql` 取种子）。

2. **`category_id` 是否该给分组 5（店铺遍历）补上**
   - 依据：`traverse.py:91` URL 模板 `{category_id}`、`traverse.py:301` `is_split` 的 `seeds.get('category_id') or 0`、`traverse.py:237` QC。当前平台配置里没有，但表列有 `category_id`。
   - 分组 5 已停用（`run_flag=0`），线上轨迹可能只能靠历史数据佐证。若确认种子表行里 `category_id` 有值（首轮靠种子表带出），加字段不影响；若为空，则是潜在缺口（`is_split` 的品类拆分 `get_category_options(..., 0)` 会拿不到子品类，`traverse.py:301-317`）。
   - 建议：启用分组前，用 `getSeedFields` + 抽样种子行确认真实值，再决定是否补字段。

3. **`batch_id` 进平台字段配置后与 `self.batch_id` 的一致性**
   - 6 个分组里 `rank.py:159`、`spu/info.py:431`、`hit.py:243` 都从 `seed.get("batch_id")` 取；`traverse.py:186,229` 用 `self.batch_id`；`category.py:50`、`official.py:39`、`rank.py:64`、`hit.py:148` 的 init mapping 用 `self.batch_id`。
   - `batch_id` 进平台配置后，平台下发值会进 seeds，可能与 init mapping 的 `self.batch_id` 不同源；需要确认平台种子表 `batch_id` 与调度 `self.batch_id` 同源，否则会出现 QC 与 `row_keys` 不一致。
   - 建议：先把 `batch_id` 加进分组 1/2/3/6（4 个分组 `row_keys`/`init` 明确要），分组 4 可选、分组 5 已配不动；加完做一次 `getSeedFields` 回读 + 抽样跑一条 seeds 看 `batch_id` 值。

4. **`$config` 常量别名模式是否被平台接受（分组 3/6 只说不加，不推荐）**
   - 表内没有 `$config` 列；`official.py:40`、`category.py:51` 都已用 init mapping 兜底。若强行用 `fieldName "0" alias "$config"`，分组 6 的 `turn_page`（`official.py:29-31`，`$config` 当步骤计数器）会被常量化卡死。
   - 结论：**Rakuten 不推荐任何 `$config` 常量别名**。如果其它项目（Roblox 等）已确认平台支持常量别名模式，也不适用于 Rakuten 的 `$config` 语义（它是可变步进键，不是常量）。

5. **`frequency` 要不要补**
   - 5 个 spider 的 QC 都读 `seed.get("frequency")`（`rank.py:155`、`hit.py:239`、`traverse.py:182,226`、`spu/info.py:427`），但种子表 10 列里没有 `frequency`，仓库/框架也没有其它非 QC 读取（框架层无 `frequency` 读取，见上文 grep）。
   - 目前读不到 = `None` 写进 QC，不阻塞。若需要 QC 里 `frequency` 有值，得在种子表/调度侧加列，属数据侧改变，**不在本次字段配置范围**。

6. **`batchEditSeedField` 是覆盖还是合并、删字段是否生效**
   - 见 `acquisition/国内采集平台种子分组字段配置流程.md`「待确认」：只验证过单分组新增 2 个字段可回读；多分组批量、非空别名、字段顺序、删除字段均未验证。
   - 本方案对每个分组给出的 `fields` 数组都按**全量**给出（=当前 + 新增），请按“全量覆盖”预期提交，且**逐分组、单变量、`getSeedFields` 回读**后再推广到下一个分组。

7. **`seed_group_code2` 列是否为平台内部用途**
   - 表列注释为空（`briefs/Rakuten.json`：`"comment": ""`），仓库 6 个 spider 都不读；不在本方案任何字段列表里。若平台把它用作内部关联，字段配置里也不需要带（它不在 `current_fields` 里）。

---

## 附：核对方法与框架行为依据

- 未调用平台接口、未写数据库、未改任何爬虫代码、未 commit/push；结论来自阅读工作区代码、`briefs/Rakuten.json` 和本地 lego 框架源码。
- 关键框架源码依据：
  - `D:/envs/lego_312/Lib/site-packages/lego/core/spider/deploy.py:216-232`：`make_request` 用 `seeds.get("$config", 0)` 选 `download` 段；`:278-289` 调 `make_request.config2request(config={k:v ...}, base=__env__['seeds'], render=__env__['__render__'])`。
  - `D:/envs/lego_312/Lib/site-packages/lego/core/spider/deploy.py:70-75`：`load_config` 的 `index=index % len(config)`（越界 `$config` 会取模）。
  - `D:/envs/lego_312/Lib/site-packages/lego/packages/make_request.py:5-25`：`config2request` 用 `render_template(..., errors='fill', null="convert")`。
  - `D:/envs/lego_312/Lib/site-packages/lego/core/spider/deploy.py:410-415`：parse 的 `mapping` 用 `universal.render_template(setting['mapping'], response.request.seeds, errors="fill", null="convert")`。
  - `D:/envs/lego_312/Lib/site-packages/lego/utils/universal.py:191-230`：`template.format(**base)`；`errors == 'fill'` 时 `base.setdefault(e.args[0], "")` → 缺字段渲染成空字符串。
  - `D:/envs/lego_312/Lib/site-packages/depends/packages/storage.py:185-197`：`get_topic(_seed_group_code)` 在 `$AUTO_TOPIC` 为真时拼 `es_webscraping_sgc_{seed_group_code}_{env}`。
  - `D:/envs/lego_312/Lib/site-packages/depends/packages/public.py:223-242`：`add_seed_group_code_2_items` 从 `items.request['seed_group_code']` 取值并 `setdefault`。
  - `D:/envs/lego_312/Lib/site-packages/depends/packages/make_seeds.py:1444-1461`：`from_seeds_group` 在 init 阶段注入 `$queue_id` / `target_seed_group_code` / `seed_group_item_extras` 到 mapping（与平台字段配置是两条链路）。
  - `D:/envs/lego_312/Lib/site-packages/depends/templates/v1.py:470-478`：`put_batch_id` 在 `before_put_seeds` / `before_save_status` 给 seeds 打 `batch_id`。
  - `D:/envs/lego_312/Lib/site-packages/lego/packages/scripts.py:221-330`（`next_step`，`__key__='$config'` 默认）和 `:331-430`（`turn_page`，`__key__='page'` 默认，内部 `__step__ = seeds.get(__key__, 0)` 写 `__next__`）。
- 平台字段配置流程与已验证边界见 `acquisition/国内采集平台种子分组字段配置流程.md`；本文新增的动作**均未在平台实测**。
