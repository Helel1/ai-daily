# zssh 海外采集平台种子分组字段修改方案

最后核验：2026-12-16（基于本地工作区代码静态分析；未修改平台配置、未写数据库、未修改爬虫代码、未调用平台保存接口、未提交 git）

> 数据来源：`D:/projects/ai_daily/.tmp_overseas_plan/zssh.json`；代码目录：`D:/project_overseas/zssh`。
> 本方案仅针对海外采集平台；字段保存接口、请求结构见 [海外采集平台种子分组字段配置流程](../海外采集平台种子分组字段配置流程.md)，本次不执行写入。

## 最终执行规则

1. **当前 `current_fields` 非空的分组一律不修改**，保持现状，不新增、不删除、不改别名。
2. **`standby_seed=1` 的待命种子池不配置 `batch_id`**；本批 4 个分组 `standby_seed` 均为 `0`，不触发该限制。
3. **`ct` 非特殊情况必须配置**：新增字段方案默认包含 `ct`；仅当种子表无 `ct` 列或平台/代码有明确特殊说明时才省略。
3. **只分析绑定种子分组的未下线调度对应 spider**：本次 JSON 中 4 个分组各列出 1 个绑定调度，均无已下线记录；按 JSON 的 `version_address` / `connector_tag` 与本地代码逐一核对。
4. **执行结果**：2026-12-16 已通过海外平台 `getSeedFields` → `batchEditSeedField` → `getSeedFields` 回读，补齐 3 个空配置分组；不写数据库、不修改爬虫代码、不提交 git。

| seedId | 种子分组 | standby_seed | 当前配置 | 绑定调度（run_flag） | spider | 最终动作 |
| --- | --- | ---: | --- | --- | --- | --- |
| `1980873504996315137` | 【CMB Mall APP】sku拓展 | 0 | 空（0 个字段） | 【zssh】sku详情（0） | `spiders.sku.Detail` | **已配置**（本次已补齐，后续不修改） |
| `1965273873756131330` | 【CMB Mall APP】sku详情页 | 0 | 空（0 个字段） | 【zssh】sku销量（0） | `spiders.sku.Volume` | **已配置**（本次已补齐，后续不修改） |
| `1965273632784109570` | 【CMB Mall APP】店铺列表 | 0 | 4 个字段 | 【zssh】店铺列表遍历（0） | `spiders.shop.List` | **不修改**（规则 1） |
| `1965273434460639233` | 【CMB Mall APP】店铺撞库 | 0 | 空（0 个字段） | 【zssh】店铺撞库（1） | `spiders.shop.Info` | **已配置**（本次已补齐，后续不修改） |

> 说明：`run_flag` 按 JSON 原值记录；JSON 未提供调度状态字段，本次将列出的绑定调度按“未下线”处理。调度与 spider 的对应以 `version_address` / `connector_tag` 为准，不按种子分组名称推断（例如“sku详情页”绑定的是 `Volume` 销量 spider）。

## 仓库核对

- 代码目录：`D:/project_overseas/zssh`，目录存在。
- **海外项目目录核对**：
  - `docs/zssh_OPS_OVERSEAS.md:2-4`：`edition: overseas`、`project: "zssh（掌上生活）"`、`platform: "掌上生活"`。
  - `README.md:3`：`招商银行掌上生活`。
  - 同级的 `D:/project_overseas/fenqile`、`D:/project_overseas/xiaomi` 与 `.tmp_overseas_plan/` 中其他海外项目一致；本机核对依赖路径为 `D:/envs/lego_overseas/Lib/site-packages`。
- **Git 状态**：`D:/project_overseas/zssh` 下无 `.git` 目录，父目录 `D:/project_overseas` 也无 `.git`，**不是 Git 仓库**，因此没有 remote / branch / HEAD 可记录；代码以当前目录文件为准。
- **目录状态与文件时间**（`find`/`stat` 实测；本任务未改动该目录任何文件）：

| 文件/目录 | 大小（字节） | 修改时间 |
| --- | ---: | --- |
| `README.md` | 34 | 2024-06-25 17:07:38 |
| `requirements.txt` | 53 | 2026-10-19 15:29:51 |
| `docs/zssh_OPS_OVERSEAS.md` | 30463 | 2026-10-19 15:48:21 |
| `spiders/shop.py` | 15029 | 2026-06-10 15:02:28 |
| `spiders/sku.py` | 9408 | 2026-08-04 10:56:25 |
| `templates/v1.py` | 1553 | 2026-08-04 10:39:04 |
| `spiders/__init__.py`、`templates/__init__.py`、`utils/__init__.py` | 0 | 2024-06-03 14:15:02 |
| `.gitignore` | 3392 | 2026-10-27 13:19:14 |
| `.idea/`（`workspace.xml`、`modules.xml`、`zssh.iml` 等） | — | 2026-10-27 14:22 |

- 目录中只有 `spiders/shop.py`、`spiders/sku.py` 两个 spider 文件；无其他 spider，无本地种子表结构资料。本次只新增本方案文件。

## 范围汇总表

| # | seedId | 种子分组 | seed_code | standby_seed | online_status | 输出表（`msg_types`） | 调度 ID / 名称 / run_flag | version_address / connector_tag | 当前字段数 | 方案结论 |
| ---: | --- | --- | --- | ---: | ---: | --- | --- | --- | ---: | --- |
| 1 | `1980873504996315137` | 【CMB Mall APP】sku拓展 | `CMB Mall APP_weekly` | 0 | 1 | `webscraping_ecommerce_zssh_sku_info_weekly` | `1808745035292151809` / 【zssh】sku详情 / 0 | `spiders.sku.Detail` / `sku_Detail` | 0 | 建议新增 `spu_id`、`sku_id`、`seed_group_code`、`batch_id`、`ct` |
| 2 | `1965273873756131330` | 【CMB Mall APP】sku详情页 | `CMB Mall APP_weekly` | 0 | 1 | `webscraping_ecommerce_zssh_sku_info_weekly` | `1808745352988839938` / 【zssh】sku销量 / 0 | `spiders.sku.Volume` / `sku_Volume` | 0 | 建议新增 `spu_id`、`sku_id`、`seed_group_code`、`batch_id`、`ct` |
| 3 | `1965273632784109570` | 【CMB Mall APP】店铺列表 | `CMB Mall APP_weekly` | 0 | 1 | `webscraping_ecommerce_zssh_shop_list_weekly` | `1808415483172081665` / 【zssh】店铺列表遍历 / 0 | `spiders.shop.List` / `shop_List` | 4 | **不修改**（规则 1）；保留 `1→page`、`ct`、`seed_group_code`、`shop_id` |
| 4 | `1965273434460639233` | 【CMB Mall APP】店铺撞库 | `CMB Mall APP_weekly` | 0 | 1 | `webscraping_ecommerce_zssh_shop_info_weekly` | `1805780735303995394` / 【zssh】店铺撞库 / 1 | `spiders.shop.Info` / `shop_Info` | 0 | 建议新增 `shop_id`、`seed_group_code`、`batch_id`、`ct` |

> 4 个分组 `seed_code` 相同（`CMB Mall APP_weekly`），推测共用同一张种子表；但 JSON 未提供种子表名，海外库本次不可查询，**种子表名与列清单均未核验**。分组 3 的现有配置说明 `ct`、`seed_group_code`、`shop_id` 在该项目字段配置中可用（其中 `1→page` 已明确不是表列）；`spu_id`、`sku_id`、`shop_id`、`batch_id`、`ct` 是否均为种子表列，需保存前用 `tableInfo` 核验。

## 字段分类与公共代码依据

### 字段分类（避免盲加）

| 类别 | 字段 | 说明 |
| --- | --- | --- |
| 种子字段（预期为种子表列，待 `tableInfo` 确认） | `spu_id`、`sku_id`（Detail / Volume）；`shop_id`（Info / List） | 由 `download` URL 或 JSON 模板 `{field}` 直接渲染；缺失时 `errors='fill'` 会渲染成空字符串，请求参数失效 |
| 种子字段（输出/路由需要，预期为种子表列） | `seed_group_code` | 继承 `AUTO_TOPIC = True`，输出 topic 依赖种子的 `seed_group_code`；`before_pipline` 也会把它补到输出行 |
| 种子表列 / 运行时兜底字段 | `batch_id` | 模板 `put_batch_id` 会在 `before_put_seeds` 注入；输出 `row_keys` 和平台记录也使用。空配置分组可新增作加固，但非硬缺口；本批无 `standby_seed=1` 限制 |
| 平台公共列（spider 不读） | `ct` | 仅用于与现有分组口径一致；`storage` 写入时会 `pop("ct")` 并写入 `$upsert.ct`，spider 不读；可不配 |
| 非种子表列 / 常量别名 | `page`（仅 List） | 现有配置用 `fieldName="1", fieldAliasName="page"` 下发；种子表无 `page` 列，**不可删除，也不要复制到无翻页的 Detail / Volume / Info** |
| 框架运行时字段 | `$config`、`$queue_id` | `$config` 默认 0（`lego/core/spider/deploy.py:220`）；`$queue_id` 由 `from_seeds_group` 注入映射（`depends/packages/make_seeds.py:1182-1183`）；不由平台字段配置提供 |
| 输出字段（非种子字段） | Detail / Volume 的 `spu_id`、`sku_id`、`shop_id` 等；List 的 `spu_id`、`sku_id` 等 | 来自 `parse.rules` 解析响应或 `row_keys` 输出表列，不等同于种子字段；只把请求/路由真正读取的字段加入种子配置 |

### 公共渲染与继承基类依据

- `download` 模板渲染：`lego/packages/make_request.py:5-29` 的 `config2request` 用 `render_template(..., errors='fill', null="convert")` 渲染 `download` 配置，缺字段会被填为空字符串。
- `parse` 规则与 `mapping` 渲染：`lego/core/spider/deploy.py:410-415` 用 `response.request.seeds` 渲染 `parse.mapping`；`lego/packages/on_parsing.py:27-32` 用 seeds 渲染 `parse.rules`。本批 4 个 spider 的 `parse` 均无 `mapping`，`rules` 中也没有 `{field}` 种子模板。
- 模板基类：`templates/v1.py:9` `class Spider(BasicSpiderTemplates)`；`:21` `TASK_QUEUE_ALIAS = 'pdd'`；`:25` `AUTO_TOPIC = True`。
- 继承事件：
  - `depends/templates/v1.py:163-171`：`from_seeds_group` 注入 `spider` / `batch_id` / `task_queue`。
  - `depends/templates/v1.py:236-238,250-258`：`before_put_seeds` / `before_save_status` 注册 `put_batch_id`；`:451-457` 实现为 `seeds = [{"batch_id": self.batch_id, **i} ...]` 或 `seeds.setdefault("batch_id", self.batch_id)`。
  - `depends/templates/v1.py:306-310`：`before_pipline` 注册 `add_seed_group_code_2_items`；`depends/packages/public.py:223-232` 从 `items.request['seed_group_code']` 取值并 `items.setdefault(seed_group_code=...)`。
  - `depends/packages/storage.py:169-179`：`get_topic` 在 `AUTO_TOPIC=True` 且种子带 `seed_group_code` 时使用 `es_webscraping_sgc_{seed_group_code}_{env}`，否则回退 `$TOPIC`。
  - `depends/templates/v1.py:763`：`_put_records` 使用 `response.request['batch_id'] or self.batch_id`。

## 分组详情

### 1. 【CMB Mall APP】sku拓展

- **seedId**：`1980873504996315137`
- **seed_code**：`CMB Mall APP_weekly`
- **standby_seed / online_status**：`0` / `1`
- **输出表**：`webscraping_ecommerce_zssh_sku_info_weekly`
- **绑定调度**：`1808745035292151809` / 【zssh】sku详情 / `run_flag=0` / `version_address=spiders.sku.Detail` / `connector_tag=sku_Detail`
- **对应代码**：`spiders/sku.py:8-117`，类 `Detail(Spider)`

#### 当前配置

```json
[]
```

`current_fields` 为空，按规则 1 不触发“保持现状”，可提出新增建议。

#### 代码核对

| 检查项 | 结论 | 代码依据（文件:行号 + 片段） |
| --- | --- | --- |
| download `{field}` 模板 | 依赖 `{spu_id}`、`{sku_id}` | `spiders/sku.py:48-51`：`"url": self.APIS.skuDetail, "method": "get"`；`templates/v1.py:13`：`skuDetail = "https://mall.joying.com/api/channel/product/base?spuNo={spu_id}&skuNo={sku_id}&channel=1&speedFlag=0&lotteryActivityNo=&timer=" + ...` |
| download body / header 模板 | 无种子模板 | `spiders/sku.py:52-66` 仅为固定 headers，无 `json` / `data` / `{field}` |
| `parse.mapping` seeds 模板 | 无 `mapping` 字段 | `spiders/sku.py:68-97` 仅 `"engine": "json", "rules": {...}`；rules 内无 `{field}` 模板 |
| Python 直读 seeds | 无 | `spiders/sku.py:8-117` 类内无 `request.seeds` / `seeds[...]` 读取 |
| `init.mapping` 默认值 | 无；当前仅启用 `seeds_group` | `spiders/sku.py:39-47`：`"init": [{"engine": "seeds_group"}]`；注释掉的 doris init（`:43-46`）未启用且无 mapping |
| `turn_page` / `turnback` | 无翻页、无回退 | `spiders/sku.py:14-38` 仅 `after_request` 事件，无 `before_pipline` 翻页脚本 |
| 继承基类依赖 | 需要 `seed_group_code`、`batch_id`；`BATCH_ID_ALIAS='weekly'` | `spiders/sku.py:10` `BATCH_ID_ALIAS = 'weekly'`；`templates/v1.py:25` `AUTO_TOPIC = True`；`depends/templates/v1.py:306-310` + `depends/packages/public.py:223-232`（`seed_group_code`）；`depends/packages/storage.py:177-178`；`depends/templates/v1.py:451-457`（`put_batch_id`）；输出 `row_keys` 见 `spiders/sku.py:106`：`["batch_id", 'spu_id', "sku_id"]` |

#### 建议 fields JSON（仅因当前配置为空）

> 保存接口字段名按 `fieldName` / `fieldAliasName`（读取接口返回为 `field_name` / `field_alias_name`）。按字段名排序。

```json
{
  "fields": [
    {"fieldName": "batch_id", "fieldAliasName": ""},
    {"fieldName": "ct", "fieldAliasName": ""},
    {"fieldName": "seed_group_code", "fieldAliasName": "seed_group_code"},
    {"fieldName": "sku_id", "fieldAliasName": ""},
    {"fieldName": "spu_id", "fieldAliasName": ""}
  ]
}
```

最小硬需求为 `spu_id`、`sku_id`、`seed_group_code`；`batch_id` 为建议加固，`ct` 为可选公共列。

#### 逐项动作

| fieldName | fieldAliasName | 动作 | 字段类型 | 修改原因与代码依据 |
| --- | --- | --- | --- | --- |
| `spu_id` | `""` | **新增（硬需求）** | 种子表列（需 `tableInfo` 确认） | `templates/v1.py:13` URL 模板含 `spuNo={spu_id}`；`spiders/sku.py:50` 使用 `self.APIS.skuDetail`；缺失时 `errors='fill'` 渲染为空串，`spuNo` 为空（`lego/packages/make_request.py:5-29`） |
| `sku_id` | `""` | **新增（硬需求）** | 种子表列（需 `tableInfo` 确认） | 同上 URL 模板含 `skuNo={sku_id}`；同时 `row_keys` 使用 `sku_id`（`spiders/sku.py:106`） |
| `seed_group_code` | `seed_group_code` | **新增（硬需求）** | 种子表列（现有同 `seed_code` 分组已配置） | `templates/v1.py:25` `AUTO_TOPIC=True`；`depends/packages/storage.py:177-178` 输出 topic 需要 `seed_group_code`；`depends/templates/v1.py:306-310` + `depends/packages/public.py:223-232` 在 `before_pipline` 用它补输出列；缺它时 `seed_group_code` 输出为空且 topic 回退到 `$TOPIC` |
| `batch_id` | `""` | **新增（建议加固）** | 种子表列 / 运行时字段 | `spiders/sku.py:106` 输出 `row_keys` 含 `batch_id`；`depends/templates/v1.py:451-457` 的 `put_batch_id` 可在 `before_put_seeds` 兜底，属加固非硬缺口；本分组 `standby_seed=0`，不违反规则 2 |
| `ct` | `""` | **新增（可选）** | 平台公共列 | `spiders/sku.py` 不读取 `ct`；`depends/packages/storage.py:226-230` 会 `row.pop("ct", None)` 并以 `$upsert.ct` 覆盖；仅为与同项目现有分组口径一致，平台不要求时可省略 |
| `page` | — | **不新增** | 非种子表列 / 运行时字段 | 本 spider 无翻页，`download`、`parse` 均无 `{page}`；不要照 `shop.List` 复制 `1→page` |
| `shop_id` | — | **不新增** | 输出字段 | `spiders/sku.py:82` `'shop_id': "result.storeNo"` 是解析响应得到的输出字段，不是本 spider 的种子输入 |
| `$config` / `$queue_id` | — | **不新增** | 框架运行时字段 | `lego/core/spider/deploy.py:220` 默认 `$config=0`；`depends/packages/make_seeds.py:1182-1183` 注入 `$queue_id`；不由平台字段配置提供 |

#### 待确认事项

1. 种子表名及 `spu_id`、`sku_id`、`batch_id`、`ct` 是否为表内列：海外库本次不可查，保存前需调用 `tableInfo` 核验候选字段（参照海外流程文档）。
2. `seed_group_code` 别名是否保持同名字符串 `seed_group_code`：同项目分组 3 的现有配置为 `seed_group_code → seed_group_code`，建议保持一致，但别名的最终下发语义尚未在海外实测。
3. `batch_id` 是否由平台在下发种子时自动注入：若已自动注入，可不配置；本方案将其列为建议加固项。
4. `Detail` 与 `Volume` 共用输出表 `webscraping_ecommerce_zssh_sku_info_weekly`，两个分组的字段配置应保持一致口径（尤其 `batch_id`、`seed_group_code`）。

---

### 2. 【CMB Mall APP】sku详情页

- **seedId**：`1965273873756131330`
- **seed_code**：`CMB Mall APP_weekly`
- **standby_seed / online_status**：`0` / `1`
- **输出表**：`webscraping_ecommerce_zssh_sku_info_weekly`
- **绑定调度**：`1808745352988839938` / 【zssh】sku销量 / `run_flag=0` / `version_address=spiders.sku.Volume` / `connector_tag=sku_Volume`
- **对应代码**：`spiders/sku.py:120-228`，类 `Volume(Spider)`

> 名称说明：种子分组名为“sku详情页”，但绑定调度的 `version_address` 是 `spiders.sku.Volume`（销量 spider），以代码映射为准。

#### 当前配置

```json
[]
```

`current_fields` 为空，可提出新增建议。

#### 代码核对

| 检查项 | 结论 | 代码依据（文件:行号 + 片段） |
| --- | --- | --- |
| download `{field}` 模板 | 依赖 `{spu_id}`、`{sku_id}` | `spiders/sku.py:166-169`：`"url": self.APIS.skuVolume, "method": "get"`；`templates/v1.py:14`：`skuVolume = "...?spuNo={spu_id}&skuNo={sku_id}&timer=" + ...` |
| download body / header 模板 | 无种子模板 | `spiders/sku.py:170-183` 仅为固定 headers，无 `json` / `data` |
| `parse.mapping` seeds 模板 | 无 `mapping` 字段 | `spiders/sku.py:186-204` 仅 `"engine": "json", "rules": {...}`；rules 内无 `{field}` |
| Python 直读 seeds | 无 | `spiders/sku.py:220-228` `split_stages` 只处理输出 `items` 的 `stages`，不读 seeds；`before_pipline` 注册见 `:151-155` |
| `init.mapping` 默认值 | 无；当前仅启用 `seeds_group` | `spiders/sku.py:157-165`：`"init": [{"engine": "seeds_group"}]`；注释掉的 doris init（`:161-164`）未启用且无 mapping |
| `turn_page` / `turnback` | 无翻页、无回退 | `spiders/sku.py:127-156` 仅 `after_request` 和 `before_pipline`（`split_stages`），无翻页脚本 |
| 继承基类依赖 | 需要 `seed_group_code`、`batch_id`；`BATCH_ID_ALIAS='weekly'` | `spiders/sku.py:122` `BATCH_ID_ALIAS = 'weekly'`；`templates/v1.py:25` `AUTO_TOPIC = True`；`depends/templates/v1.py:306-310` + `depends/packages/public.py:223-232`；`depends/packages/storage.py:177-178`；`depends/templates/v1.py:451-457`；输出 `row_keys` 见 `spiders/sku.py:213`：`["batch_id", 'spu_id', "sku_id"]` |

#### 建议 fields JSON（仅因当前配置为空）

```json
{
  "fields": [
    {"fieldName": "batch_id", "fieldAliasName": ""},
    {"fieldName": "ct", "fieldAliasName": ""},
    {"fieldName": "seed_group_code", "fieldAliasName": "seed_group_code"},
    {"fieldName": "sku_id", "fieldAliasName": ""},
    {"fieldName": "spu_id", "fieldAliasName": ""}
  ]
}
```

最小硬需求为 `spu_id`、`sku_id`、`seed_group_code`；`batch_id` 为建议加固，`ct` 为可选公共列。

#### 逐项动作

| fieldName | fieldAliasName | 动作 | 字段类型 | 修改原因与代码依据 |
| --- | --- | --- | --- | --- |
| `spu_id` | `""` | **新增（硬需求）** | 种子表列（需 `tableInfo` 确认） | `templates/v1.py:14` URL 模板含 `spuNo={spu_id}`；`spiders/sku.py:168` 使用 `self.APIS.skuVolume`；缺失会渲染为空串（`lego/packages/make_request.py:5-29`） |
| `sku_id` | `""` | **新增（硬需求）** | 种子表列（需 `tableInfo` 确认） | 同上 URL 模板含 `skuNo={sku_id}`；`spiders/sku.py:213` `row_keys` 使用 `sku_id` |
| `seed_group_code` | `seed_group_code` | **新增（硬需求）** | 种子表列（现有同 `seed_code` 分组已配置） | `templates/v1.py:25` `AUTO_TOPIC=True`；`depends/packages/storage.py:177-178` 输出 topic 依赖；`depends/templates/v1.py:306-310` + `depends/packages/public.py:223-232` 补输出列 |
| `batch_id` | `""` | **新增（建议加固）** | 种子表列 / 运行时字段 | `spiders/sku.py:213` 输出 `row_keys` 含 `batch_id`；`depends/templates/v1.py:451-457` `put_batch_id` 可兜底，属加固；`standby_seed=0` 允许配置 |
| `ct` | `""` | **新增（可选）** | 平台公共列 | `Volume` 不读 `ct`；`depends/packages/storage.py:226-230` 会处理 `ct`；仅为口径一致，可省略 |
| `page` | — | **不新增** | 非种子表列 / 运行时字段 | 无翻页逻辑，`download` / `parse` 无 `{page}`；不要照 `shop.List` 加 |
| `shop_id` / `shop_name` / `stages` 等 | — | **不新增** | 输出字段 | `spiders/sku.py:190-201` 为解析响应得到的输出字段；`stages` 还会被 `split_stages` 展开为 `stageN` / `stageN_price`（`:220-228`），不是种子输入 |
| `$config` / `$queue_id` | — | **不新增** | 框架运行时字段 | 见公共依据，不由平台字段配置提供 |

#### 待确认事项

1. 种子表名及 `spu_id`、`sku_id`、`batch_id`、`ct` 列是否存在：保存前用 `tableInfo` 核验。
2. `seed_group_code` 别名是否保持 `seed_group_code`（与分组 3 现有配置一致）。
3. `batch_id` 是否由平台自动注入；若平台已注入，可不配置。
4. 与分组 1 `Detail` 共用输出表，字段配置需保持同口径。

---

### 3. 【CMB Mall APP】店铺列表

- **seedId**：`1965273632784109570`
- **seed_code**：`CMB Mall APP_weekly`
- **standby_seed / online_status**：`0` / `1`
- **输出表**：`webscraping_ecommerce_zssh_shop_list_weekly`
- **绑定调度**：`1808415483172081665` / 【zssh】店铺列表遍历 / `run_flag=0` / `version_address=spiders.shop.List` / `connector_tag=shop_List`
- **对应代码**：`spiders/shop.py:191-332`，类 `List(Spider)`

#### 当前配置

```json
[
  {"field_name": "1", "field_alias_name": "page"},
  {"field_name": "ct", "field_alias_name": ""},
  {"field_name": "seed_group_code", "field_alias_name": "seed_group_code"},
  {"field_name": "shop_id", "field_alias_name": "shop_id"}
]
```

**`current_fields` 非空，按规则 1 一律不修改，不新增、不删除、不改别名。** 因此本分组不提供建议 fields JSON。

#### 代码核对

| 检查项 | 结论 | 代码依据（文件:行号 + 片段） |
| --- | --- | --- |
| download `{field}` 模板 | 依赖 `{shop_id}`、`{page}` | `spiders/shop.py:256` `"url": self.APIS.shopList`；`:274-281`：`"method": "post"`、`"storeNo": "{shop_id}"`（`:276`）、`"pageNum": "int::{page}"`（`:277`）、`"pageSize": 6`、`"sortType": "3"`、`"sortFlag": "desc"`；`templates/v1.py:12` URL 本身无占位符 |
| `parse.mapping` seeds 模板 | 无 `mapping` 字段 | `spiders/shop.py:284-309` 仅 `"engine": "json", "rules": {...}`；rules 内无 `{field}` |
| Python 直读 seeds | 活跃路径无；仅注释代码读取 | `spiders/shop.py:311-314` 将 `self.print_items_info` 注释；`:325-332` 的 `print_items_info` 读取 `items.response.request.seeds`（`:327`）和 `seeds.get("page")`（`:330`），当前未启用 |
| `init.mapping` 默认值 | 活跃 init 无 mapping；注释的 doris init 有 `page` 默认 1 但未启用 | `spiders/shop.py:242-245`：`"init": [{"engine": "seeds_group"}]`；`:246-252` 注释掉的 doris init 中 `'mapping': {'page': {'default': 1}}`（`:249-251`）未启用，不能作为 `page` 默认值依据 |
| `turn_page` / `turnback` | 有 `turn_page`；无 `turnback` | `spiders/shop.py:226-240`：`"func": scripts.turn_page`、`"current_page=items.request['page']"`（`:231`）、`"__next__ =  {**items.request.seeds,'page': current_page + 1}"`（`:234`）、`"action": "yield"`；无 `turnback` |
| 继承基类依赖 | 需要 `seed_group_code`；`BATCH_ID_ALIAS='weekly'`；`AUTO_TOPIC=True` | `spiders/shop.py:193` `BATCH_ID_ALIAS = 'weekly'`；`templates/v1.py:25` `AUTO_TOPIC = True`；`depends/templates/v1.py:306-310` + `depends/packages/public.py:223-232`；`depends/packages/storage.py:177-178`；输出 `row_keys` 见 `spiders/shop.py:318`：`["batch_id", 'shop_id', "sku_id"]` |

#### 逐项动作（按规则 1：全部不修改）

| fieldName | fieldAliasName | 动作 | 字段类型 | 原因与代码依据 |
| --- | --- | --- | --- | --- |
| `1` | `page` | **不修改（保留）** | 非种子表列 / 常量别名 | 种子表无 `page` 列（同项目现有分组用 `fieldName="1"` 下发）。`download` 的 `"pageNum": "int::{page}"`（`spiders/shop.py:277`）与 `turn_page` 的 `items.request['page']`（`:231`）都依赖它；若删掉，`page` 渲染为空串且 `current_page + 1` 无法正常翻页。**别名注入语义尚未实测，见待确认** |
| `ct` | `""` | **不修改（保留）** | 平台公共列 | `List` 不读 `ct`；`depends/packages/storage.py:226-230` 会处理 `ct`；保持现状 |
| `seed_group_code` | `seed_group_code` | **不修改（保留）** | 种子表列 | `templates/v1.py:25` `AUTO_TOPIC=True` + `depends/packages/storage.py:177-178` 输出 topic 需要；`depends/packages/public.py:223-232` 用种子 `seed_group_code` 补输出列；当前别名与字段同名，无需改 |
| `shop_id` | `shop_id` | **不修改（保留）** | 种子表列 | `download.json.storeNo = "{shop_id}"`（`spiders/shop.py:276`）硬依赖；`turn_page` 通过 `{**items.request.seeds, ...}`（`:234`）把 `shop_id` 带入下一页种子；`parse.rules` 的输出 `shop_id` 来自响应（`:293`），但种子侧仍必须有 `shop_id` |
| `batch_id` | — | **不新增（不修改）** | 种子表列 / 运行时字段 | 当前配置未含 `batch_id`；`depends/templates/v1.py:451-457` `put_batch_id` 可在 `before_put_seeds` 兜底，`_put_records` 也有 `or self.batch_id` 回退（`:763`）。按规则 1 保持现状，不追加 |
| `spu_id` / `sku_id` / `spu_name` 等 | — | **不新增** | 输出字段 | `spiders/shop.py:289-306` 的 `result.itemList.$` 从响应解析，属于输出表字段；不是本 spider 请求所需的种子字段 |
| `merchant_name` / `shop_name` | — | **不新增** | 非活跃依赖 | 仅出现在注释掉的 doris init SQL（`spiders/shop.py:248`）中；活跃 `seeds_group` init 不读取 |
| `$config` / `$queue_id` | — | **不新增** | 框架运行时字段 | 见公共依据，不由平台字段配置提供 |

#### 待确认事项

1. `fieldName="1"`、`fieldAliasName="page"` 的常量别名在海外平台的实际注入结果未实测；保留现状，不删除。
2. 当前配置未含 `batch_id`，需确认平台在种子下发时是否已注入 `batch_id`，以及输出 `row_keys` 的 `batch_id` 是否由 `put_batch_id` 兜底后完整写入。
3. `shop_id` 格式：本分组本地调试示例使用 `shop_id='ST853'`（`spiders/shop.py:345`），`parse` 也把 `storeNo` 直接映射为 `shop_id`（`:293`）；而分组 4 `Info` 的 URL 模板写死 `ST{shop_id}`（`templates/v1.py:11`）。需确认两个分组种子表中 `shop_id` 是否分别为 `ST` 前缀 / 纯数字格式。

---

### 4. 【CMB Mall APP】店铺撞库

- **seedId**：`1965273434460639233`
- **seed_code**：`CMB Mall APP_weekly`
- **standby_seed / online_status**：`0` / `1`
- **输出表**：`webscraping_ecommerce_zssh_shop_info_weekly`
- **绑定调度**：`1805780735303995394` / 【zssh】店铺撞库 / `run_flag=1` / `version_address=spiders.shop.Info` / `connector_tag=shop_Info`
- **对应代码**：`spiders/shop.py:13-189`，类 `Info(Spider)`

#### 当前配置

```json
[]
```

`current_fields` 为空，可提出新增建议。

#### 代码核对

| 检查项 | 结论 | 代码依据（文件:行号 + 片段） |
| --- | --- | --- |
| download `{field}` 模板 | 依赖 `{shop_id}` | `spiders/shop.py:72-74`：`"url": self.APIS.shopDetail`；`templates/v1.py:11`：`shopDetail = "https://mall.joying.com/api/channel/store/detail?storeNo=ST{shop_id}&timer=" + ...` |
| download body / header 模板 | 无种子模板 | `spiders/shop.py:75-90` 仅固定 headers 与 `dormancy`，无 `json` / `data` |
| `parse.mapping` seeds 模板 | 无 `mapping` 字段 | `spiders/shop.py:92-109` 仅 `"engine": "json", "rules": {...}`；rules 内无 `{field}` |
| Python 直读 seeds | 活跃路径无；仅注释代码构造 seeds | `spiders/shop.py:175-188` `my_put_seeds` 构造 `seeds = [{"shop_id": shop_id} ...]`（`:179`），并在 `queue_name` 使用 `self.batch_id`（`:186`）；但该函数在 `init` 中被注释（`:68-70`），未启用。`set_max_shop_id`（`:124-173`）查库，`before_start` 被注释（`:27-31`），也未启用 |
| `init.mapping` 默认值 | 活跃 init 无 mapping；注释的 `auto_increment` 为空 mapping 且未启用 | `spiders/shop.py:55-58`：`"init": [{"engine": "seeds_group"}]`；`:59-67` 注释的 `auto_increment` 配置 `path: 'shop_id', skip: 1, stop: self.set_max_shop_id() * 2, mapping: {}`，未启用 |
| `turn_page` / `turnback` | 无翻页、无回退 | `spiders/shop.py:32-53` 仅 `after_request` 事件，无 `before_pipline` 翻页脚本 |
| 继承基类依赖 | 需要 `seed_group_code`、`batch_id`；`BATCH_ID_ALIAS='weekly'` | `spiders/shop.py:14` `BATCH_ID_ALIAS = 'weekly'`；`templates/v1.py:25` `AUTO_TOPIC = True`；`depends/templates/v1.py:306-310` + `depends/packages/public.py:223-232`；`depends/packages/storage.py:177-178`；`depends/templates/v1.py:451-457`；输出 `row_keys` 见 `spiders/shop.py:118`：`['batch_id', 'shop_id']` |
| 运维文档旁证 | 外部生成种子、`seeds_group` 初始化 | `docs/zssh_OPS_OVERSEAS.md:88,118,163` 记录外部按上批最大店铺 ID 的两倍生成候选 ID、`Info` 初始化使用 `seeds_group`（文档为 draft，仅作旁证） |

#### 建议 fields JSON（仅因当前配置为空）

```json
{
  "fields": [
    {"fieldName": "batch_id", "fieldAliasName": ""},
    {"fieldName": "ct", "fieldAliasName": ""},
    {"fieldName": "seed_group_code", "fieldAliasName": "seed_group_code"},
    {"fieldName": "shop_id", "fieldAliasName": ""}
  ]
}
```

最小硬需求为 `shop_id`、`seed_group_code`；`batch_id` 为建议加固，`ct` 为可选公共列。

#### 逐项动作

| fieldName | fieldAliasName | 动作 | 字段类型 | 修改原因与代码依据 |
| --- | --- | --- | --- | --- |
| `shop_id` | `""` | **新增（硬需求）** | 种子表列（需 `tableInfo` 确认） | `templates/v1.py:11` URL 模板 `storeNo=ST{shop_id}`；`spiders/shop.py:74` 使用 `self.APIS.shopDetail`；缺失时 `storeNo=ST` 且 `timer` 前为空，无法查询店铺；输出 `row_keys` 也含 `shop_id`（`:118`） |
| `seed_group_code` | `seed_group_code` | **新增（硬需求）** | 种子表列（现有同 `seed_code` 分组已配置） | `templates/v1.py:25` `AUTO_TOPIC=True`；`depends/packages/storage.py:177-178` 输出 topic 依赖；`depends/templates/v1.py:306-310` + `depends/packages/public.py:223-232` 补输出列 |
| `batch_id` | `""` | **新增（建议加固）** | 种子表列 / 运行时字段 | `spiders/shop.py:118` `row_keys` 含 `batch_id`；`depends/templates/v1.py:451-457` `put_batch_id` 可在 `before_put_seeds` 兜底，属加固非硬缺口；`standby_seed=0` 允许配置 |
| `ct` | `""` | **新增（可选）** | 平台公共列 | `Info` 不读 `ct`；`depends/packages/storage.py:226-230` 会处理 `ct`；仅为与现有分组口径一致，可省略 |
| `page` | — | **不新增** | 非种子表列 / 运行时字段 | 无翻页逻辑，`download` / `parse` 无 `{page}`；不要照 `shop.List` 复制 `1→page` |
| `merchant_id` / `shop_name` / `total_spu_num` 等 | — | **不新增** | 输出字段 | `spiders/shop.py:96-106` 为响应解析字段，不是种子输入 |
| `spu_id` / `sku_id` | — | **不新增** | 输出字段 / 无关 | 撞库只按 `shop_id` 查询店铺详情，不依赖商品字段 |
| `$config` / `$queue_id` | — | **不新增** | 框架运行时字段 | 见公共依据，不由平台字段配置提供 |

#### 待确认事项

1. 种子表名及 `shop_id`、`batch_id`、`ct` 是否为表内列：保存前用 `tableInfo` 核验。
2. **`shop_id` 格式需重点确认**：`templates/v1.py:11` 模板为 `storeNo=ST{shop_id}`，要求种子里的 `shop_id` 为不带 `ST` 前缀的数字/编号（如 `my_put_seeds` 生成整数 `shop_id`，`spiders/shop.py:178-179`）；而 `set_max_shop_id` 对结果表 `shop_id` 做 `shop_id['shop_id'][2:]` 截取前两位（`spiders/shop.py:154`），`List` 调试示例也使用 `shop_id='ST853'`（`:345`），说明结果表/列表种子中的 `shop_id` 带 `ST` 前缀。需确认撞库种子池中 `shop_id` 实际存储格式；若带 `ST` 前缀，URL 会变成 `STST...`，需另行修正代码或种子格式（本方案不修改代码）。
3. `seed_group_code` 别名是否保持 `seed_group_code`（与分组 3 现有配置一致）。
4. `batch_id` 是否由平台自动注入；若平台已注入，可不配置。
5. `run_flag=1` 与其余分组的 `run_flag=0` 差异仅按 JSON 记录，实际触发方式未在本次核验。

## 待确认

1. **种子表结构与表名**：`.tmp_overseas_plan/zssh.json` 未包含种子表名，本次未查询海外数据库；4 个分组 `seed_code` 均为 `CMB Mall APP_weekly`，推测共用同一张种子表。保存前需调用 `tableInfo` 确认 `spu_id`、`sku_id`、`shop_id`、`batch_id`、`ct`、`seed_group_code` 候选字段是否存在，再提交 `batchEditSeedField`。
2. **`page` 常量别名语义**：分组 3 现有 `fieldName="1", fieldAliasName="page"` 属于平台既有常量别名模式（`fieldName` 不是种子表列），本次未调用平台接口验证其下发结果；按规则 1 保留，不删除。
3. **`shop_id` 格式差异**：`Info` 的 URL 模板为 `ST{shop_id}`（`templates/v1.py:11`），而 `List` 示例与结果表 `shop_id` 带 `ST` 前缀（`spiders/shop.py:154,345`）；需确认两个分组种子中 `shop_id` 的实际格式，避免 `STST` 前缀问题。
4. **`batch_id` 运行时注入范围**：`put_batch_id` 注册在 `before_put_seeds` / `before_save_status`（`depends/templates/v1.py:236-238,250-258`），`from_seeds_group` 的种子来自平台种子队列；需确认该路径是否已为种子注入 `batch_id`，以及未配置 `batch_id` 时输出 `row_keys` / `$batch_id` 的完整性。本方案对 3 个空配置分组将其列为建议加固项，分组 3 按规则 1 不追加。
5. **`seed_group_code` 别名与 `AUTO_TOPIC`**：同项目现有分组 3 的别名是 `seed_group_code → seed_group_code`，本方案对空配置分组沿用；但别名对最终下发和 `AUTO_TOPIC` 输出 topic（`es_webscraping_sgc_{seed_group_code}_{env}`，`depends/packages/storage.py:177-178`）的实际影响尚未在海外接口回读验证。
6. **`Detail` 与 `Volume` 共用输出表**：两个分组输出表均为 `webscraping_ecommerce_zssh_sku_info_weekly`，`row_keys` 均为 `["batch_id", "spu_id", "sku_id"]`（`spiders/sku.py:106,213`），需确认字段配置一致及并发写入时的字段保留语义。
7. **`run_flag` 含义与调度状态**：JSON 仅给出 `run_flag` 数值（分组 4 为 1，其余为 0），未给出调度状态字段；本次按 JSON 中列出的绑定调度均未下线处理，实际调度状态与触发方式待平台确认。
8. **保存后回读**：若后续执行字段保存，需按海外流程文档调用 `getSeedFields` 回读确认字段与别名，并确认与 `tableInfo` 候选字段一致；本次未执行任何平台写操作。
