# fenqile 海外采集平台种子分组字段修改方案

最后核验：2026-12-16（仅本地代码静态分析；未修改爬虫代码、未写数据库、未调用平台接口、未提交 git）

## 最终执行规则（2026-12-16）

1. **已经配置了的种子分组不再改动**：`acq_seed_field`（`current_fields`）非空的分组保持现状，不新增、不删除、不改别名。
2. **待命种子池不配置 `batch_id`**：`standby_seed=1` 的分组不在平台字段配置里加 `batch_id`，统一放到代码中处理。
3. **`ct` 非特殊情况必须配置**：新增字段方案默认包含 `ct`；仅当种子表无 `ct` 列或平台/代码有明确特殊说明时才省略。
3. **只分析绑定种子分组的未下线调度对应 spider**：`spiders/sku/info.py` 无调度绑定，不纳入本次字段分析。
4. **只输出方案、不执行写入**：`海外采集平台种子分组字段配置流程.md` 已验证的链路（`getSeedFields` → `tableInfo` → `batchEditSeedField`）只抓包验证过 **JD 项目** 的 `【JD】日度sku拓展` 分组，fenqile 分组的读写链路未验证；且本次 5 个分组均已配置，本就不需要写入。

| 种子分组 | seedId | standby_seed | 绑定调度（run_flag） | spider | 当前配置 | 最终动作 |
| --- | --- | --- | --- | --- | --- | --- |
| 【Fenqile】店铺列表 | `1965270292125831170` | 0 | 【Fenqile】Shop.List（0） | `spiders/shop.py` `List` | 已配置 3 个字段 | **不修改** |
| 【Fenqile】sku评论 | `1983797890908803073` | 0 | 【Fenqile】Sku.Comment（0） | `spiders/sku/comment.py` `Comment` | 已配置 3 个字段 | **不修改** |
| 【Fenqile】sku详情页 | `1965270696087638018` | 0 | 【Fenqile】Sku.Detail（0） | `spiders/sku/detail.py` `Detail` | 已配置 3 个字段 | **不修改** |
| 【Fenqile】sku销量 | `1983797890900414465` | 0 | 【Fenqile】Sku.Volume（0） | `spiders/sku/volume.py` `Volume` | 已配置 3 个字段 | **不修改** |
| 【Fenqile】排行榜列表页 | `1965270015839506433` | 1 | 【Fenqile】SkuList.Rank（1） | `spiders/rank.py` `Rank` | 已配置 7 个字段 | **不修改**（待命池，不加 `batch_id`） |

> 5 个分组的 `online_status` 均为 1，`current_fields` 均非空；本方案不提出任何新增/删除/改别名字段。

## 仓库核对

| 项目 | 值 |
| --- | --- |
| 输入 JSON 指定仓库 | `D:/project_clean/fenqile`（与本地实际目录一致） |
| 本地 remote `origin` | `https://192.168.0.11/webscraping/ecommerce/fenqile.git`（fetch/push 同址） |
| 平台 `git_url` | 输入 JSON 未提供，无法比对主机别名；仅确认仓库路径为 `/webscraping/ecommerce/fenqile.git` |
| 当前分支 | `master`，跟踪 `origin/master`，`git status -sb` 为 `## master...origin/master`，无 ahead/behind |
| HEAD | `90d1278587e20025306410abfcf96ec972ff546a` `init`（`origin/master` 同一提交） |
| 其它分支 | 仅 `remotes/origin/master`、`remotes/origin/HEAD -> origin/master` |
| 工作区 | **干净**，`git status` 为 `nothing to commit, working tree clean`；暂存区为空（`git diff --cached` 无输出） |
| 代码范围 | `spiders/`、`templates/`、`utils/`（`utils/__init__.py` 为空文件）；`requirements.txt` 仅 53 字节，`.gitignore` 3311 字节 |

仓库内文件清单：

```text
spiders/__init__.py, spiders/rank.py, spiders/shop.py,
spiders/sku/__init__.py, spiders/sku/comment.py, spiders/sku/detail.py,
spiders/sku/info.py, spiders/sku/volume.py,
templates/__init__.py, templates/v1.py, utils/__init__.py
```

## 范围汇总表

输入 JSON：`.tmp_overseas_plan/fenqile.json`，`seed_count = 5`，5 个分组全部覆盖。

| # | seedId | 分组名 | seed_code | standby_seed | online_status | 输出表（msg_types） | 调度 | version_address | connector_tag | 当前字段数 |
|---:|---|---|---|---:|---:|---|---|---|---|---:|
| 1 | `1965270292125831170` | 【Fenqile】店铺列表 | `Fenqile_weekly` | 0 | 1 | `webscraping_ecommerce_fenqile_shop_list_weekly` | 【Fenqile】Shop.List（`1809136687826718722`，flag 0） | `spiders.shop.List` | `Shop_List` | 3 |
| 2 | `1983797890908803073` | 【Fenqile】sku评论 | `Fenqile_weekly` | 0 | 1 | `webscraping_ecommerce_fenqile_sku_info_weekly` | 【Fenqile】Sku.Comment（`1892103235448721409`，flag 0） | `spiders.sku.comment.Comment` | `sku_Comment` | 3 |
| 3 | `1965270696087638018` | 【Fenqile】sku详情页 | `Fenqile_weekly` | 0 | 1 | `webscraping_ecommerce_fenqile_sku_info_weekly` | 【Fenqile】Sku.Detail（`1810153641370832898`，flag 0） | `spiders.sku.detail.Detail` | `sku_Detail` | 3 |
| 4 | `1983797890900414465` | 【Fenqile】sku销量 | `Fenqile_weekly` | 0 | 1 | `webscraping_ecommerce_fenqile_sku_info_weekly` | 【Fenqile】Sku.Volume（`1810212752481439745`，flag 0） | `spiders.sku.volume.Volume` | `sku_Volume` | 3 |
| 5 | `1965270015839506433` | 【Fenqile】排行榜列表页 | `Fenqile_weekly` | 1 | 1 | `webscraping_ecommerce_fenqile_top_sku_weekly` | 【Fenqile】SkuList.Rank（`1808332280739336194`，flag 1） | `spiders.rank.Rank` | `SkuList_Rank` | 7 |

调度与 spider 覆盖情况：

| version_address | 文件/类 | 是否存在 | 是否被本 JSON 中分组绑定 |
| --- | --- | --- | --- |
| `spiders.shop.List` | `spiders/shop.py:7` `List` | 是 | 是（分组 1） |
| `spiders.sku.comment.Comment` | `spiders/sku/comment.py:10` `Comment` | 是 | 是（分组 2） |
| `spiders.sku.detail.Detail` | `spiders/sku/detail.py:10` `Detail` | 是 | 是（分组 3） |
| `spiders.sku.volume.Volume` | `spiders/sku/volume.py:10` `Volume` | 是 | 是（分组 4） |
| `spiders.rank.Rank` | `spiders/rank.py:9` `Rank` | 是 | 是（分组 5） |
| （无调度绑定） | `spiders/sku/info.py:9` `Info` | 是 | **否**，按规则 3 不纳入字段分析 |

- `schedule_run_flag = 0` 的 4 个调度在同类方案中均按“未启用/非定时触发”记录，不属于“已下线”；5 个分组均按其绑定 spider 完成代码核对。
- 输出表名与代码中的 topic 常量一致：`templates/v1.py:28-30`（`top_sku_list` / `shop_list` / `sku_info`），三份 sku 分组共用 `webscraping_ecommerce_fenqile_sku_info_weekly`。
- 种子表列元数据（`tableInfo` 的候选字段）**未包含在输入 JSON 中**，本次也未查询平台或数据库；下文对“是否种子表列”的判断仅来自代码与注释，标注为待确认，不据此新增字段。

### 框架级共同依赖（5 个分组共用）

| 依赖 | 位置 | 说明 |
| --- | --- | --- |
| `download` 模板渲染 | `lego/core/spider/deploy.py:216-232`（`:220` `index=seeds.get("$config", 0)`）；`lego/packages/make_request.py:18-25` `config2request` 用 `render_template(..., errors='fill', null="convert")` | 模板 `{field}` 取自种子；缺字段会被填成空字符串，不报错 |
| `parse.mapping` 模板渲染 | `lego/core/spider/deploy.py:408-415`：`render_template(setting['mapping'], __env__['response'].request.seeds, errors="fill", null="convert")` | mapping 中的 `{field}` 同样取自**种子**，不是 parse 结果 |
| `request["x"]` 直读种子 | `lego/libs/network/request.py:501-511` `__getitem__` 返回 `self.seeds.get(item, default)` | 代码中 `request["page"]`、`request["search_id"]`、`response.request["$config"]` 都是读种子 |
| `init.mapping` 默认值 | `lego/core/spider/deploy.py:180-211`；`depends/packages/make_seeds.py:1443-1446`（`$queue_id` 注入） | `seeds_group` 引擎的 `mapping` 会给种子补默认值，可覆盖不需要来自平台的运行时字段 |
| `seeds_group` 引擎 | `lego/packages/make_seeds.py:767-791`（`load_engine` 找 `spider.from_seeds_group`）→ `depends/templates/v1.py:173-183` → `depends/packages/make_seeds.py:1225` | 种子由平台下发到任务队列，spider 再消费 |
| `seed_group_code` | `depends/templates/v1.py:316-321` `before_pipline` → `depends/packages/public.py:223-231`（`items.request['seed_group_code']`）；`depends/packages/storage.py:185-196`（`AUTO_TOPIC` 拼 `es_webscraping_sgc_{seed_group_code}_{env}`） | 5 个 spider 均 `AUTO_TOPIC = True`，平台字段配置里必须保留 `seed_group_code` |
| `batch_id` | `depends/templates/v1.py:455-478`（`get_batch_id` 用 `BATCH_ID_ALIAS`，`put_batch_id` 挂 `before_put_seeds`/`before_save_status`，`setdefault`）；5 个 spider 均 `BATCH_ID_ALIAS = 'weekly'` | 框架会自行生成并注入 `batch_id`；平台字段配置里不需要为此新增（待命池按规则 2 明确不加） |
| `ct` | 平台维护列（5 个分组均已配置） | 无 spider 读取，属平台维护/审计列，保持现状 |

## 分组详情

### 1. 【Fenqile】店铺列表

- seedId：`1965270292125831170`；seed_code：`Fenqile_weekly`；`standby_seed = 0`；`online_status = 1`
- 调度：`【Fenqile】Shop.List`（`1809136687826718722`，`schedule_run_flag = 0`，`version_address = spiders.shop.List`，`connector_tag = Shop_List`）
- 对应代码：`spiders/shop.py:7` `class List(Spider)`
- 输出表：`webscraping_ecommerce_fenqile_shop_list_weekly`（对应 `templates/v1.py:29` `Index.shop_list`）

#### 当前配置

```json
[
  {"fieldName": "shop_id", "fieldAliasName": ""},
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""}
]
```

#### 建议 fields JSON

**不需要**（`current_fields` 非空，按规则 1 保持现状）。

#### 逐项动作

| 字段 | 代码中的性质 | 动作 | 说明 |
| --- | --- | --- | --- |
| `shop_id` | 种子业务字段 | **不修改** | 唯一被 download 模板使用的业务字段（`merch_id`） |
| `ct` | 平台维护列 | **不修改** | spider 不读取 |
| `seed_group_code` | 平台/框架字段 | **不修改** | `AUTO_TOPIC = True` 拼 topic 与 `before_pipline` 注入 items 需要 |
| `page` | 运行时字段（init mapping 默认） | **不新增** | `init.mapping` 默认 `1`，`turn_page` 写回 |
| `offset` | 运行时字段（init mapping 默认） | **不新增** | `init.mapping` 默认 `0`，`turn_page` 写回 |
| `search_id` | 运行时字段（翻页产出） | **不新增** | 首屏不存在，由 `turn_page` 从响应写入下一页种子；download 中该模板已注释 |
| `batch_id` | 框架字段 | **不新增** | `BATCH_ID_ALIAS = 'weekly'`，由 `put_batch_id` 注入 |

#### 修改原因

当前 3 个字段已覆盖 spider 对种子的全部外部依赖：`{shop_id}` 来自字段配置，`page`/`offset`/`search_id` 全部由 `init.mapping` 与 `turn_page` 在运行时补齐，`batch_id` 由基类注入。无需增删改。

#### 代码依据

- `spiders/shop.py:9-11`：`BATCH_ID_ALIAS = 'weekly'`、`AUTO_TOPIC = True`。
- `spiders/shop.py:61-77`：`init` 使用 `seeds_group`，`mapping` 为 `page: {default: 1}`、`offset: {default: 0}`（已注释的 doris 分支曾写 `select shop_id FROM webscraping_seed.ecommerce_fenqile_shop_seed_weekly_fdc WHERE shop_id is not null`，说明 `shop_id` 是历史种子业务字段）。
- `spiders/shop.py:99-118`：`download.json.data` 中 `"merch_id": "{shop_id}"`（`:107`）、`"page": "int::{page}"`（`:110`）、`"offset": "int::{offset}"`（`:113`），`# "search_id": "{search_id}"` 已注释（`:114`）。
- `spiders/shop.py:45-58`：`after_pipline` 用 `scripts.turn_page`，`current_page=items.request['page']`（`:50`），`__next__ = {**items.request.seeds,'page': current_page + 1, 'offset': current_page*20, 'search_id': ...}`（`:53`）。
- `spiders/shop.py:16-20` 与 `spiders/shop.py:180-189`：`before_request` 调用 `set_search_id`，`if request["page"] == 1: return`（`:182`）、`if request["search_id"]: request.json["data"]["search_id"] = request["search_id"]`（`:185-186`）；`request[...]` 读的是种子（`lego/libs/network/request.py:501-511`）。
- `spiders/shop.py:158-171`：pipeline 先 `self.my_pipline`（继承自 `templates/v1.py:95-98`），再 `eskafka`，`row_keys = ["batch_id", 'shop_id', "sku_id"]`（`:166`）。
- `templates/v1.py:26-31`：`Index.shop_list = "webscraping_ecommerce_fenqile_shop_list_weekly"`（`:29`）。

#### 待确认事项

- `search_id` 作为翻页运行时字段未进入平台字段配置，只在 `turn_page` 产出的种子中存在；第 2 页起 `set_search_id` 若取不到 `search_id` 只打日志并返回（`spiders/shop.py:187-189`），不阻塞请求但会丢失搜索上下文——属代码行为，不是字段配置缺口。
- `page`/`offset` 是否为种子表列未核验（输入 JSON 无表元数据，未查库）；本次不新增，仅记录其依赖来源是 `init.mapping`。

### 2. 【Fenqile】sku评论

- seedId：`1983797890908803073`；seed_code：`Fenqile_weekly`；`standby_seed = 0`；`online_status = 1`
- 调度：`【Fenqile】Sku.Comment`（`1892103235448721409`，`schedule_run_flag = 0`，`version_address = spiders.sku.comment.Comment`，`connector_tag = sku_Comment`）
- 对应代码：`spiders/sku/comment.py:10` `class Comment(Spider)`
- 输出表：`webscraping_ecommerce_fenqile_sku_info_weekly`（对应 `templates/v1.py:30` `Index.sku_info`）

#### 当前配置

```json
[
  {"fieldName": "sku_id", "fieldAliasName": ""},
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""}
]
```

#### 建议 fields JSON

**不需要**（`current_fields` 非空，按规则 1 保持现状）。

#### 逐项动作

| 字段 | 代码中的性质 | 动作 | 说明 |
| --- | --- | --- | --- |
| `sku_id` | 种子业务字段 | **不修改** | download 模板与 parse mapping 都使用 `{sku_id}` |
| `ct` | 平台维护列 | **不修改** | spider 不读取 |
| `seed_group_code` | 平台/框架字段 | **不修改** | `AUTO_TOPIC = True` 需要 |
| `shop_id` | 种子业务字段（可选） | **不新增** | 仅出现在注释掉的 `parse.mapping`（`:68`），未启用 |
| `batch_id` | 框架字段 | **不新增** | `BATCH_ID_ALIAS = "weekly"`，由 `put_batch_id` 注入 |

#### 修改原因

`Comment` 只有一个 `download`、一个 `parse` 配置段，无 `turn_page`、无 `init.mapping` 默认值；种子依赖只有 `{sku_id}` 一项，已配置。`parse.mapping` 的 `sku_id` 默认值也取种子 `{sku_id}`，同样已覆盖。

#### 代码依据

- `spiders/sku/comment.py:11-13`：`BATCH_ID_ALIAS = "weekly"`、`AUTO_TOPIC = True`。
- `spiders/sku/comment.py:18-26`：`init` 仅 `{"engine": "seeds_group"}`，**无 `mapping`**（已注释的 doris 分支查 `web_scraping.webscraping_ecommerce_fenqile_sku_info_weekly` 取 `sku_id`）。
- `spiders/sku/comment.py:45-56`：`download.json.data` 中 `"sku_id": "{sku_id}"`（`:51`）；`offset` 固定 `0`，无翻页。
- `spiders/sku/comment.py:59-70`：`parse.rules` 取 `data.comment_num` / `data.auto_evaluate_num`；`mapping` 为 `"sku_id": {"default": "{sku_id}"}`（`:67`），`# "shop_id": {"default": "{shop_id}"}` 已注释（`:68`）。
- `spiders/sku/comment.py:72-83`：pipeline 为 `self.my_pipline`（继承 `templates/v1.py:95-98`）与 `eskafka`，`row_keys = ["batch_id", "sku_id"]`（`:79`），`topic = self.Index.sku_info`。
- `spiders/sku/comment.py:5`：`from depends.templates.v1 import BasicSpiderTemplates` 未使用（仅代码整洁问题，与字段无关）。

#### 待确认事项

- 无字段配置待确认项；`shop_id` 若要启用注释中的 mapping 才需要，当前不启用，不新增。

### 3. 【Fenqile】sku详情页

- seedId：`1965270696087638018`；seed_code：`Fenqile_weekly`；`standby_seed = 0`；`online_status = 1`
- 调度：`【Fenqile】Sku.Detail`（`1810153641370832898`，`schedule_run_flag = 0`，`version_address = spiders.sku.detail.Detail`，`connector_tag = sku_Detail`）
- 对应代码：`spiders/sku/detail.py:10` `class Detail(Spider)`
- 输出表：`webscraping_ecommerce_fenqile_sku_info_weekly`（对应 `templates/v1.py:30` `Index.sku_info`）

#### 当前配置

```json
[
  {"fieldName": "sku_id", "fieldAliasName": ""},
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""}
]
```

#### 建议 fields JSON

**不需要**（`current_fields` 非空，按规则 1 保持现状）。

#### 逐项动作

| 字段 | 代码中的性质 | 动作 | 说明 |
| --- | --- | --- | --- |
| `sku_id` | 种子业务字段 | **不修改** | download 模板与 parse mapping 都使用 `{sku_id}` |
| `ct` | 平台维护列 | **不修改** | spider 不读取 |
| `seed_group_code` | 平台/框架字段 | **不修改** | `AUTO_TOPIC = True` 需要 |
| `batch_id` | 框架字段 | **不新增** | `BATCH_ID_ALIAS = 'weekly'`，由 `put_batch_id` 注入 |

#### 修改原因

`Detail` 只有一个 `download`、一个 `parse` 配置段，无 `turn_page`、无 `init.mapping`；`parse.mapping` 除 `sku_id` 默认值外均为 `factory` 转换函数（`feature_value_*` 的 `json.dumps`），不引用其它种子字段。当前 3 个字段已覆盖全部依赖。

#### 代码依据

- `spiders/sku/detail.py:12-14`：`BATCH_ID_ALIAS = 'weekly'`、`AUTO_TOPIC = True`。
- `spiders/sku/detail.py:39-47`：`init` 仅 `{"engine": "seeds_group"}`，无 `mapping`（已注释的 doris 分支写 `SELECT sku_id from webscraping_seed.{self.Index.sku_info_seeds} WHERE batch_id = ...`，`sku_info_seeds` 见 `templates/v1.py:31`）。
- `spiders/sku/detail.py:68-84`：`download.json.data` 中 `"sku_id": "{sku_id}"`（`:70`），`module_list` 固定。
- `spiders/sku/detail.py:121-127`：`parse.mapping` 中 `"sku_id": {"default": "{sku_id}"}`（`:122`），其余为 `feature_value_1..4` 的 `factory` lambda（`:123-126`）。
- `spiders/sku/detail.py:130-142`：pipeline 为 `self.my_pipline`（继承 `templates/v1.py:95-98`）与 `eskafka`，`row_keys = ["batch_id", "sku_id"]`（`:138`），`topic = self.Index.sku_info`。

#### 待确认事项

- 无字段配置待确认项。

### 4. 【Fenqile】sku销量

- seedId：`1983797890900414465`；seed_code：`Fenqile_weekly`；`standby_seed = 0`；`online_status = 1`
- 调度：`【Fenqile】Sku.Volume`（`1810212752481439745`，`schedule_run_flag = 0`，`version_address = spiders.sku.volume.Volume`，`connector_tag = sku_Volume`）
- 对应代码：`spiders/sku/volume.py:10` `class Volume(Spider)`
- 输出表：`webscraping_ecommerce_fenqile_sku_info_weekly`（对应 `templates/v1.py:30` `Index.sku_info`）

#### 当前配置

```json
[
  {"fieldName": "sku_id", "fieldAliasName": ""},
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""}
]
```

#### 建议 fields JSON

**不需要**（`current_fields` 非空，按规则 1 保持现状）。

#### 逐项动作

| 字段 | 代码中的性质 | 动作 | 说明 |
| --- | --- | --- | --- |
| `sku_id` | 种子业务字段 | **不修改** | download 模板使用 `{sku_id}`；parse 结果中也有 `sku_id` |
| `ct` | 平台维护列 | **不修改** | spider 不读取 |
| `seed_group_code` | 平台/框架字段 | **不修改** | `AUTO_TOPIC = True` 需要 |
| `spu_id` / `shop_id` | 种子业务字段（可选） | **不新增** | 仅出现在注释掉的 `parse.mapping`（`:132-133`），未启用 |
| `batch_id` | 框架字段 | **不新增** | `BATCH_ID_ALIAS = 'weekly'`，由 `put_batch_id` 注入 |

#### 修改原因

`Volume` 只有一个 `download`、一个 `parse` 配置段，无 `turn_page`、无 `init.mapping`；`parse.mapping` 为空（两行均已注释），`sku_id` 由 `parse.rules` 从响应 `sku_id` 取值。唯一从种子读取的字段是 `{sku_id}`，已配置。

#### 代码依据

- `spiders/sku/volume.py:12-14`：`BATCH_ID_ALIAS = 'weekly'`、`AUTO_TOPIC = True`。
- `spiders/sku/volume.py:44-52`：`init` 仅 `{"engine": "seeds_group"}`，无 `mapping`（已注释的 doris 分支查 `web_scraping.webscraping_ecommerce_fenqile_sku_info_weekly` 取 `sku_id`）。
- `spiders/sku/volume.py:73-101`：`download.json.data` 中 `"sku_id": "{sku_id}"`（`:75`），`field_key_list` / `modle_list` 固定。
- `spiders/sku/volume.py:104-136`：`parse.rules` 取 `field_result.*` 等（`:108-129`），`sku_id` 来自响应（`:122`）；`mapping` 仅两行注释 `# "spu_id": ...`、`# "shop_id": ...`（`:132-133`）。
- `spiders/sku/volume.py:137-149`：pipeline 为 `self.my_pipline`（继承 `templates/v1.py:95-98`）与 `eskafka`，`row_keys = ["batch_id", "sku_id"]`（`:145`），`topic = self.Index.sku_info`。
- `spiders/sku/volume.py:38-42` 与 `spiders/sku/volume.py:158-169`：`before_pipline` 的 `split_predict_event_list` 只在 items 上补 `price` 与 `sku_label_n`/`discount_amount_n`，**不读种子**。

#### 待确认事项

- 无字段配置待确认项。

### 5. 【Fenqile】排行榜列表页（待命种子池）

- seedId：`1965270015839506433`；seed_code：`Fenqile_weekly`；`standby_seed = 1`；`online_status = 1`
- 调度：`【Fenqile】SkuList.Rank`（`1808332280739336194`，`schedule_run_flag = 1`，`version_address = spiders.rank.Rank`，`connector_tag = SkuList_Rank`）
- 对应代码：`spiders/rank.py:9` `class Rank(Spider)`
- 输出表：`webscraping_ecommerce_fenqile_top_sku_weekly`（对应 `templates/v1.py:28` `Index.top_sku_list`）

#### 当前配置

```json
[
  {"fieldName": "category_id", "fieldAliasName": ""},
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "rank_type", "fieldAliasName": ""},
  {"fieldName": "sort_rule", "fieldAliasName": ""},
  {"fieldName": "page", "fieldAliasName": ""},
  {"fieldName": "offset", "fieldAliasName": ""}
]
```

#### 建议 fields JSON

**不需要**（`current_fields` 非空，按规则 1 保持现状；且本分组 `standby_seed = 1`，按规则 2 不配置 `batch_id`）。

#### 逐项动作

| 字段 | 代码中的性质 | 动作 | 说明 |
| --- | --- | --- | --- |
| `category_id` | 种子业务字段 | **不修改** | `download[0]` 的 `category_id` 模板（`str::{category_id}`） |
| `ct` | 平台维护列 | **不修改** | spider 不读取 |
| `seed_group_code` | 平台/框架字段 | **不修改** | `AUTO_TOPIC = True` 需要 |
| `rank_type` | 种子业务字段 | **不修改** | `download[0]` 的 `int::{rank_type}` |
| `sort_rule` | 种子业务字段 | **不修改** | `download[0]` 的 `int::{sort_rule}` |
| `page` | 运行时分页字段（本 spider 无 init 默认） | **不修改** | `download[0]`/`download[1]` 均用 `int::{page}`；`rank.py` 的 `init.mapping` 只给 `$config` 默认值，`page` 初值必须来自种子 |
| `offset` | 运行时分页字段（本 spider 无 init 默认） | **不修改** | 同上，`int::{offset}` |
| `$config` | 运行时配置段编号 | **不新增** | `init.mapping` 默认 `0`（`rank.py:38`），`next_step` 自增为 `1` |
| `sku_ranking_id` | 运行时字段（阶段二种子） | **不新增** | 由 `parse[0].before_pipline` 的 `next_step` 写入任务队列（`rank.py:154-161`），非平台字段 |
| `cookie` | 运行时字段（翻页/阶段二） | **不新增** | 由 `parse[1].after_pipline` 的 `turn_page` 写入种子（`rank.py:212,219`），`my_set_cookie` 读取（`templates/v1.py:87-93`） |
| `rank_name` | 非种子表列的 parse 引用字段 | **待确认，不新增** | `parse[1].mapping` 的 `"flag": {"default": "{rank_name}"}`（`rank.py:204`）按种子渲染，当前种子无此键 → 渲染为空串；历史自测 survey 曾带 `rank_name`（`rank.py:320` 注释），是否为旧种子表列无法核验 |
| `batch_id` | 框架字段 | **不新增（规则 2 明确禁止）** | `standby_seed = 1`；且 `BATCH_ID_ALIAS = 'weekly'` 由 `put_batch_id` 注入 |

#### 修改原因

当前 7 个字段已覆盖 `Rank` 两段 `download` 的全部种子模板：`download[0]`（`queryRankList`）依赖 `category_id`、`rank_type`、`sort_rule`、`page`、`offset`；`download[1]`（`recommendSku`）依赖 `sku_ranking_id`、`page`、`offset`，其中 `sku_ranking_id` 由 `next_step` 运行时注入。`$config`、`cookie` 均为运行时字段。按规则 1 保持现状；按规则 2 不加 `batch_id`。

#### 代码依据

- `spiders/rank.py:11-13`：`BATCH_ID_ALIAS = 'weekly'`、`AUTO_TOPIC = True`。
- `spiders/rank.py:16-25`：`events.before_request` 为 `self.my_set_cookie`（`templates/v1.py:87-93`，读 `request.seeds.get("cookie")`），`after_request` 为 `self.my_is_success`。
- `spiders/rank.py:27-39`：`init` 为 `seeds_group`，`mapping` 仅 `"$config": {"default": 0}`（`:38`），**没有 `page`/`offset` 默认值**。
- `spiders/rank.py:65,67,70,73,77`：`download[0]`（`queryRankList`）`"category_id": "str::{category_id}"`、`"rank_type": "int::{rank_type}"`、`"sort_rule": "int::{sort_rule}"`、`"page": "int::{page}"`、`"offset": "int::{offset}"`。
- `spiders/rank.py:105,107,115`：`download[1]`（`recommendSku`）`"sku_ranking_id": "{sku_ranking_id}"`、`"page": "int::{page}"`、`"offset": "int::{offset}"`。
- `spiders/rank.py:140-162`：`parse[0].before_pipline` 先 `turn_page`（`:145` `current_page=items.request['page']`，`:148` 写回 `page`/`offset`），再 `next_step`（`:155-160`）`action: to_task_queue`、`__items__ = [{'sku_ranking_id': ..., 'page':1, 'offset':0} ...]`；`next_step` 会把 `$config` 自增（`lego/packages/scripts.py:269-271` `'__next__ = {**seeds, **item, __key__: __next_step__}'`）。
- `spiders/rank.py:203-205`：`parse[1].mapping` 为 `"flag": {"default": "{rank_name}"}`；按 `lego/core/spider/deploy.py:408-415`，该模板以 `response.request.seeds` 渲染，`errors='fill'`。
- `spiders/rank.py:206-225`：`parse[1].after_pipline` 的 `turn_page` 生成 `cookie`（`:212`）并在首页写入下一页种子（`:219` `__next__ = {**new_seeds, 'cookie': cookie} if current_page==1 else new_seeds`）。
- `spiders/rank.py:228-239`：pipeline 为 `self.my_pipline`（继承 `templates/v1.py:95-98`）与 `eskafka`，`topic = "es_" + self.Index.top_sku_list`（`:235`，`templates/v1.py:28`），`row_keys = ['batch_id', "flag", "sku_id"]`（`:236`）。
- `spiders/rank.py:273-296`：`my_is_success` 用 `response.request["$config"] == 0` 分支（`:275`），`$config` 读自种子。
- `spiders/rank.py:248-271`：`my_put_seeds` 方法存在但未挂到 `init`（`:34` 处已被注释），不参与当前链路。

#### 待确认事项

- `rank_name`：`parse[1].mapping` 引用了它，但当前 7 个字段未配置、`init.mapping` 也不提供；若当前种子表没有该列，`flag` 会稳定渲染为空串。需确认 `rank_name` 是否仍属当前种子表列，以及 `flag` 为空是否符合下游预期（属代码与表结构问题，按规则不修改字段配置）。
- `page`/`offset` 在当前配置中显式存在，而本 spider 的 `init.mapping` 没有默认值，说明它们确实需要由平台种子提供；是否为种子表列、以及待命池是否仍由平台按这些字段下发种子，未核验（未查库、未调平台接口）。
- `parse[0].rules` 产出的是嵌套结构 `rank_info.sku_ranking_id`（`spiders/rank.py:125-135`），而 `next_step` 取 `i.get('sku_ranking_id')`（`:159`）；若未展开为顶层键，`sku_ranking_id` 可能为 `None`。属代码链路疑点，与字段配置无关，仅记录。
- `download[1]` 的 `sku_ranking_id` 由运行时注入，不在平台字段配置中；如后续确认平台种子不含该键不会阻塞首屏（首屏 `$config=0` 走 `download[0]`）。

## 待确认

1. **平台写入链路未在 fenqile 上验证**：`海外采集平台种子分组字段配置流程.md` 的抓包只覆盖 JD 分组的 `getSeedFields` → `tableInfo` → `batchEditSeedField`（且保存后无接口回读抓包）。本次 5 个分组均已配置，无需写入；若后续要改，需先确认 fenqile 分组在该链路下的读回与保存行为。
2. **种子表列清单缺失**：输入 JSON 未提供 `tableInfo` 候选字段，本次也未查库，无法逐项断定 `page`、`offset`、`rank_type`、`sort_rule`、`rank_name` 等是否属当前种子表列。本方案不据此新增字段。
3. **`rank_name` 与 `flag`**：见分组 5，`flag` 当前渲染为空串是否可接受。
4. **`$config` 与 `next_step` 的阶段二种子**：`sku_ranking_id` 是运行时字段，未进入平台字段配置；其是否正确注入取决于 `parse[0].rules` 嵌套结构与 `next_step` 取值路径（分组 5 待确认第 3 条）。
5. **待命池 `batch_id`**：`standby_seed = 1` 的分组按规则 2 不配置 `batch_id`，框架 `put_batch_id`（`depends/templates/v1.py:470-478`）会注入 `batch_id`；待命池实际运行时是否依赖 `batch_id` 字段的种子值，未验证。
6. **`ct`、`seed_group_code` 的平台语义**：5 个分组均已配置，本次不改；`seed_group_code` 是 `AUTO_TOPIC` 必需字段（`depends/packages/storage.py:193-194`），别名保持空串。

## 来源与相关记录

来源：`.tmp_overseas_plan/fenqile.json`；本地仓库 `D:/project_clean/fenqile`（master `90d1278`，工作区干净）；Lego/Depends 源码 `D:/envs/lego_312/Lib/site-packages/{lego,depends}`；流程依据 [海外采集平台种子分组字段配置流程](../海外采集平台种子分组字段配置流程.md)。

- [采集平台记录](../README.md)
- [国内种子分组字段修改方案汇总](../国内种子分组字段修改方案/README.md)：仅格式与规则参照，不替代海外环境证据。
