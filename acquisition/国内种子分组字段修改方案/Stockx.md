# Stockx 国内采集平台种子分组字段修改方案

最后核验：2026-12-16（基于本地工作区代码静态分析；未修改平台配置、未写数据库、未修改爬虫代码、未提交 git）

## 最终执行规则（2026-12-16 修订，覆盖下文旧建议）

1. **已经配置了的种子分组不再改动**：`acq_seed_field` 非空的分组保持现状，不新增、不删除、不改别名。
2. **待命种子池不配置 `batch_id`**：`standby_seed=1` 的分组不在平台字段配置里加 `batch_id`，统一放到代码中处理。

| 种子分组 | seedId | standby_seed | 当前配置 | 最终动作 |
| --- | --- | --- | --- | --- |
| 【Stockx】品牌列表 | `2043599115620179969` | 1 | 已配置 5 个字段 | **不修改** |
| 【Stockx】详情页历史价格 | `2043599306195853313` | 0 | 已配置 5 个字段（本次补齐） | **已配置，后续不修改** |
| 【Stockx】详情页零售价 | `2043599667598974978` | 0 | 已配置 3 个字段（本次补齐） | **已配置，后续不修改** |

> 下文旧方案中“品牌列表待确认别名”不影响本次执行，按本表保持不动。

## 当前信息

结论：3 个在线种子分组中，**分类列表**依赖 `brand_url`、`page`、`sort`，当前已配置；**详情页历史价格**和**详情页零售价**当前字段配置为空，但代码实际依赖 `spu_url`、`start_date`、`end_date`、`batch_id` 等字段，建议补充。

| # | 种子分组 / seedId | 调度 | spider | 当前配置 | 建议 |
|---|---|---|---:|---|---|
| 1 | 【Stockx】品牌列表 `2043599115620179969` | Stockx-分类列表 | `spiders/brand_list.py` | 5 个字段：`brand_url`、`ct`、`seed_group_code`、`1→page`、`0→sort` | 保持，记录别名语义待确认 |
| 2 | 【Stockx】详情页历史价格 `2043599306195853313` | Stockx-历史价格 | `spiders/history_price.py` | 空 | 新增 `spu_url`、`start_date`、`end_date`、`batch_id`、`seed_group_code` |
| 3 | 【Stockx】详情页零售价 `2043599667598974978` | Stockx-marketPrice | `spiders/market_price.py` | 空 | 新增 `spu_url`、`batch_id`、`seed_group_code` |

## 仓库核对

- 平台 `git_url`：`https://10.0.0.184/webscraping/ecommerce/stockx.git`
- 本地 `origin`：`https://1.14.197.109/webscraping/ecommerce/stockx.git`
- 结论：主机域名别名不同，仓库路径一致，视为同一项目仓库。
- 分支：`master`；本地 HEAD：`a73c8b1 fix(spiders): fix(spiders): 更新市场价格爬虫 GraphQL 指纹并过滤错误响应`
- 工作区：存在未提交/未跟踪文件，但种子字段分析以当前工作区代码为准。

## 种子表字段

`webscraping_seed.ecommerce_stockx_base_seed_fdc` 候选字段：

```text
batch_id, gen_uuid, seed_group_code, etl_time, seed_name,
brand_url, spu_id, spu_url, start_date, end_date, ct, host_ip, modify_at
```

## 分组方案

### 1. 【Stockx】品牌列表

- seedId：`2043599115620179969`
- 对应代码：`spiders/brand_list.py` `List`
- 当前配置：`brand_url`、`ct`、`seed_group_code`、`1→page`、`0→sort`

代码依据：

- `spiders/brand_list.py:99` 附近 `init.mapping` 默认 `page=1`、`sort=0`、`batch_id=self.batch_id`，并对 `brand_url` 做 `split("/")[-1]`。
- `spiders/brand_list.py:182` 附近 `page` 模板：`"index": "int::{page}"`。
- `spiders/brand_list.py:216` 附近使用 `{brand_url}` 作为 GraphQL `filters[].selectedValues`。
- `spiders/brand_list.py:270` 附近 parse mapping 使用 `"page": {"default": "int::{page}"}`。
- `spiders/brand_list.py:367` 翻页 URL/参数使用 `{page}`；`sort` 被 init mapping 默认化，属代码运行时字段。

建议保留现有 5 个字段。`page`、`sort` 不是种子表列，当前使用平台别名 `1→page`、`0→sort`，属于已有配置模式，不能直接删除。`batch_id` 可由 `init.mapping` 默认化，暂不强制新增。

待确认：`1→page`、`0→sort` 的平台别名实际注入语义未通过本次静态分析实测。

### 2. 【Stockx】详情页历史价格

- seedId：`2043599306195853313`
- 对应代码：`spiders/history_price.py` `History`
- 当前配置：空

代码依据：

- `spiders/history_price.py:58-100`：`download.headers` 使用 `https://stockx.com/{spu_url}`；`download.json.variables` 使用 `{spu_url}`、`{start_date}`、`{end_date}`、`{intervals}`。
- `spiders/history_price.py:108-133`：`parse` 使用 `spu_id` 等结果字段，pipeline Kafka 使用 `["spu_id", "batch_id", "date"]`。
- `spiders/history_price.py:26-31`：`init.mapping` 只给 `intervals` 默认值 `200`，`intervals` 可由代码默认化，不必来自表列。
- `spiders/history_price.py:150-151`：`queue_name`/`TOPIC` 使用 `seed_group_code`、`batch_id`，平台种子下发及 Kafka 路由需要保留。

建议新增字段：

```json
{
  "fields": [
    {"fieldName": "spu_url", "fieldAliasName": ""},
    {"fieldName": "start_date", "fieldAliasName": ""},
    {"fieldName": "end_date", "fieldAliasName": ""},
    {"fieldName": "batch_id", "fieldAliasName": ""},
    {"fieldName": "seed_group_code", "fieldAliasName": ""}
  ]
}
```

`ct` 可作为审计/公共字段保留；若平台要求完整配置，建议再加 `ct`。`spu_url` 是当前空配置下最关键的缺字段，否则 `productId` 和 `referer` 都会渲染为空。

### 3. 【Stockx】详情页零售价

- seedId：`2043599667598974978`
- 对应代码：`spiders/market_price.py` `MarketData`
- 当前配置：空

代码依据：

- `spiders/market_price.py:51-95`：`download.headers.referer` 使用 `https://stockx.com/{spu_url}`；`download.json.variables.id` 使用 `{spu_url}`。
- `spiders/market_price.py:101-123`：`parse` 只定义 `spu_id`、`name`、`value` 等字段，但 pipline Kafka `row_keys` 使用 `["spu_id", "batch_id"]`，需要保留 `batch_id`。
- `spiders/market_price.py:140-141` 附近 `queue_name`/`TOPIC` 使用 `seed_group_code`、`batch_id`。
- `spiders/market_price.py:26-31` 的 `init.mapping` 没有提供 `spu_url` 默认值，因此空配置会导致 GraphQL `id` 为空字符串。

建议新增字段：

```json
{
  "fields": [
    {"fieldName": "spu_url", "fieldAliasName": ""},
    {"fieldName": "batch_id", "fieldAliasName": ""},
    {"fieldName": "seed_group_code", "fieldAliasName": ""}
  ]
}
```

`ct` 可选保留；不涉及 `start_date`、`end_date`。`sku_id`、`sku_url` 等不是该 spider 当前 GraphQL 请求所依赖字段。

## 逐项修改清单

| 种子分组 | 新增 | 保留 | 移除 | 待确认 |
|---|---|---|---|---|
| 品牌列表 | 无 | `brand_url`、`ct`、`seed_group_code`、`1→page`、`0→sort` | 无 | `0/1` 常量别名实际语义 |
| 详情页历史价格 | `spu_url`、`start_date`、`end_date`、`batch_id`、`seed_group_code` | 无 | 无 | 是否同时加 `ct` |
| 详情页零售价 | `spu_url`、`batch_id`、`seed_group_code` | 无 | 无 | 是否同时加 `ct` |

## 待确认事项

1. `fieldName=0/1` 配合 `fieldAliasName=sort/page` 是平台既有的常量别名模式，本次未调用平台接口验证其注入结果；不要删除。
2. 平台字段配置是否要求公共字段 `ct` 一并提交，现有分组均保留，建议新增分组时一并带上。
3. 以上结论基于当前工作区代码；上线前请回读 `getSeedFields`，确认实际配置与本文 JSON 一致。
