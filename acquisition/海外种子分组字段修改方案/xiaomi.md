# xiaomi 海外采集平台种子分组字段修改方案

最后核验：2026-12-16（基于 `D:/project_clean/xiaomi` 本地 master 工作区代码静态分析；仅输出方案，未修改爬虫代码、未写数据库、未调用平台保存接口、未提交 git）

## 最终执行规则

1. **当前 `current_fields` 非空的分组一律不修改**，保持现状：不新增、不删除、不改别名。
2. **`standby_seed=1` 的待命种子池不配置 `batch_id`**。
3. **`ct` 非特殊情况必须配置**：新增字段方案默认包含 `ct`；仅当种子表无 `ct` 列或平台/代码有明确特殊说明时才省略。
3. 只分析绑定种子分组的未下线调度对应的 spider。
4. 平台是**海外采集平台**（`/estuary`），本文件只输出修改方案，不执行写入。

| 种子分组 | seed_id | standby_seed | 调度（run_flag） | 当前字段配置 | 最终动作 |
| --- | --- | ---: | --- | --- | --- |
| 【Phone Official Mall】【xiaomi】品类模块 | `1962445867919724545` | 1 | 小米category_info（1） | `ct`、`seed_group_code` | **不修改** |
| 【Phone Official Mall】【xiaomi】spu_info_v2模块 | `1962446179557380097` | 0 | 小米category_list（0） | `category_name`、`ct`、`seed_group_code`、`category_id` | **不修改** |
| 【Phone Official Mall】【xiaomi】spu_info_v2模块 | `1962446310532911106` | 0 | 小米sku详情周度（0） | `spu_id`、`ct`、`seed_group_code` | **不修改** |
| 【Phone Official Mall】【xiaomi】spu_info模块 | `1962446016297422850` | 1 | 小米spu搜索列表周度（1） | `ct`、`seed_group_code` | **不修改** |
| 【Phone Official Mall】【xiaomi】评论模块 | `1962446477881446402` | 0 | 小米spu评论周度（0） | `spu_id`、`ct`、`seed_group_code` | **不修改** |

结论：brief 中 5 个 seed 的 `current_fields` **全部非空**，按规则 1 全部分组保持现状，本次 **0 个分组需要新增字段，0 个空配置分组，无需输出建议 `fields` JSON**。两个待命种子池（seed `1962445867919724545`、`1962446016297422850`，`standby_seed=1`）当前均未配置 `batch_id`，符合规则 2。

## 仓库核对

| 项 | 核对结果 |
| --- | --- |
| 目录 | `D:/project_clean/xiaomi` 存在，为本地 Git 仓库 |
| remote origin | `https://192.168.0.11/webscraping/ecommerce/xiaomi.git`（fetch 与 push 同一地址） |
| 分支 | `master`，跟踪 `origin/master` |
| HEAD | `8fd7d89af79952c06699d53a8e3aa071e4dd9166` `docs(ops): 新增 xiaomi 海外运维文档` |
| 工作区状态 | 无已跟踪文件修改、无暂存；存在 2 个未跟踪文件：`XiaoMi运维文档-验收.md`、`docs/xiaomi_OPS_SKILL_PROCESS_LOG.md`。二者不含爬虫逻辑，种子字段分析以当前工作区已跟踪代码为准 |
| 平台 `git_url` | `.tmp_overseas_plan/xiaomi.json` 未提供平台 `git_url`，无法与本地 `origin` 做主机别名比对；本文按本地仓库路径分析 |

仓库内爬虫与模板文件：`spiders/category/info.py`、`spiders/category/list.py`、`spiders/search.py`、`spiders/sku/detail.py`、`spiders/sku/comment.py`、`templates/v1.py`。

调度与 spider 绑定核对：

- 5 个 seed 均 `online_status=1`，5 个绑定调度均存在于 brief 的 `schedules` 中，均有 `version_address`。
- `docs/xiaomi_OPS.md` §2.3（2026-12-10 平台调度配置查询）记录 5 个调度均为「探索中（未下线）」；没有已下线调度被排除，5 个 seed 全部纳入分析。
- seed `1962445867919724545` 的 `connector_tag=XiaoSeries` 与 `version_address=spiders.category.info.Info` 不同；本文按 `version_address` 定位 spider，该差异记入待确认。

## 范围汇总表

| # | 种子分组 | seed_id | seed_code | standby_seed | 调度 / spider | serviceTable | 当前字段配置 | 建议动作 |
| --- | --- | --- | --- | ---: | --- | --- | --- | --- |
| 1 | 【Phone Official Mall】【xiaomi】品类模块 | `1962445867919724545` | `Phone Official Mall_weekly` | 1 | 小米category_info / `spiders.category.info.Info`（`spiders/category/info.py` `Info`） | `webscraping_ecommerce_xiaomi_category_info_weekly` | `ct`、`seed_group_code` | 不修改 |
| 2 | 【Phone Official Mall】【xiaomi】spu_info_v2模块 | `1962446179557380097` | `Phone Official Mall_weekly` | 0 | 小米category_list / `spiders.category.list.List`（`spiders/category/list.py` `List`） | `webscraping_ecommerce_xiaomi_spu_info_v2_weekly` | `category_name`、`ct`、`seed_group_code`、`category_id` | 不修改 |
| 3 | 【Phone Official Mall】【xiaomi】spu_info_v2模块 | `1962446310532911106` | `Phone Official Mall_weekly` | 0 | 小米sku详情周度 / `spiders.sku.detail.Detail`（`spiders/sku/detail.py` `Detail`） | `webscraping_ecommerce_xiaomi_sku_info_v2_weekly` | `spu_id`、`ct`、`seed_group_code` | 不修改 |
| 4 | 【Phone Official Mall】【xiaomi】spu_info模块 | `1962446016297422850` | `Phone Official Mall_weekly` | 1 | 小米spu搜索列表周度 / `spiders.search.List`（`spiders/search.py` `List`） | `webscraping_ecommerce_xiaomi_spu_info_weekly` | `ct`、`seed_group_code` | 不修改 |
| 5 | 【Phone Official Mall】【xiaomi】评论模块 | `1962446477881446402` | `Phone Official Mall_weekly` | 0 | 小米spu评论周度 / `spiders.sku.comment.List`（`spiders/sku/comment.py` `List`） | `webscraping_ecommerce_xiaomi_comment_info_weekly` | `spu_id`、`ct`、`seed_group_code` | 不修改 |

> 命名说明：seed 2 与 seed 3 的 `seed_name` 均为「spu_info_v2模块」，但 seed 2 对应 `category/list.py`（输出 `spu_info_v2_weekly`），seed 3 对应 `sku/detail.py`（输出 `sku_info_v2_weekly`）。本文按 `seed_id` + `serviceTable` + 调度 `version_address` 绑定，不按名称判断。

## 分析口径：种子表列与运行时字段

种子表按 `docs/xiaomi_OPS.md` §2.2/§7.2 确认为 `webscraping_seed.ecommerce_phone_official_mall_base_seed_fdc`。文档明确确认的列：`spu_id`、`sku_id`、`category_id`、`category_name`、`seed_group_code`；`ct` 在 5 个分组当前配置中均存在，且 OPS §3.3.4 记录平台补爬「按种子表 `ct` 升序取种子」，按平台/种子表字段处理。**完整表列清单本次未获取表元数据**，见待确认。

框架与运行时字段（不是种子表业务列，不能直接当表字段配置）：

| 字段 | 来源与行为 | 代码依据 | 是否需平台字段配置 |
| --- | --- | --- | --- |
| `$queue_id` | `from_seeds_group` 自动写入每条种子 | `depends/packages/make_seeds.py:1181-1182` `mapping['$queue_id'] = {"default": seeds_queue.queue_id}`；`depends/templates/v1.py:786-793` 用它做队列拦截 | 否 |
| `batch_id` | 框架在投放/保存种子前用 `BATCH_ID_ALIAS` 注入 seeds | `depends/templates/v1.py:250-258`（`before_put_seeds` / `before_save_status` 注册 `put_batch_id`）、`451-459` `seeds.setdefault("batch_id", self.batch_id)`、`436-449` `get_batch_id`；各 spider 类 `BATCH_ID_ALIAS='weekly'` | 否；且待命池按规则 2 不配置 |
| `seed_group_code` | `from_seeds_group` **只对 `from_doris` 引擎**自动注入，`seeds_group` 引擎不注入；输出 items 的 `seed_group_code` 由 `add_seed_group_code_2_items` 从 `items.request['seed_group_code']` 取；`AUTO_TOPIC=True` 时 topic 依赖输出行 `seed_group_code` | `depends/packages/make_seeds.py:1181-1184`；`depends/packages/public.py:223-232`；`depends/templates/v1.py:306-310`；`depends/packages/storage.py:169-180, 242` | 是（当前 5 组均已配置） |
| `$config` | download/parse 配置索引，缺省取 0；部分 spider 在 init.mapping 给默认 0 | `lego/core/spider/deploy.py:216-221`、`296-300`；`spiders/category/info.py:22-25`；`spiders/sku/comment.py:26-30` | 否（非表列，运行时字段） |
| `page` | 翻页游标；search/comment 的 init.mapping 给默认 1；`turn_page` 自增 | `spiders/search.py:18-20, 49, 105`；`spiders/sku/comment.py:29, 65, 92, 187`；`lego/packages/scripts.py:371-374` | 否（非表列，运行时字段；见待确认） |
| `session_id` | 评论请求会话 ID，init.mapping factory 生成 uuid | `spiders/sku/comment.py:28, 40` | 否（非表列，运行时字段） |

模板渲染口径：

- `download` 模板用 seeds 渲染，`errors='fill'`，缺失键会填成空字符串：`lego/packages/make_request.py:18-24`；调用处 `lego/core/spider/deploy.py:274-284`（`base=__env__['seeds']`）。
- `parse.mapping` 用 `response.request.seeds` 渲染，`errors="fill"`：`lego/core/spider/deploy.py:410-415`。

平台日志表 `platform_ac_init_log`、`platform_ac_request_log` 属于 `msg_types` 中的 `requestTable`，不是种子表字段。`platform_ac_init_log` 由 `_record_history` 写入（`depends/templates/v1.py:532-564`）；`platform_ac_request_log` 由 `_put_records` 写入，但需要 `SEEDS_KEY` 非空（`depends/templates/v1.py:68-69` 默认 `[]`，`757-784`），本项目 spider 未设置 `SEEDS_KEY`。

## 分组详情

### 1. 【Phone Official Mall】【xiaomi】品类模块

- seed_id：`1962445867919724545`
- seed_code：`Phone Official Mall_weekly`
- standby_seed：1；online_status：1
- 绑定调度：`1889576739724005378` 小米category_info，`schedule_run_flag=1`，`version_address=spiders.category.info.Info`，`connector_tag=XiaoSeries`
- msg_types：serviceTable `webscraping_ecommerce_xiaomi_category_info_weekly`；requestTable `platform_ac_init_log`、`platform_ac_request_log`
- 对应 spider：`spiders/category/info.py` `class Info(Spider)`；继承 `templates/v1.py:5-24` `Spider(BasicSpiderTemplates)`
- 当前配置：`ct`、`seed_group_code`（别名均为空）
- 建议 fields JSON：**无需输出**（`current_fields` 非空，按规则 1 不修改）

逐项动作：

| 字段 | 字段性质 | 代码/平台用途 | 动作 | 原因 |
| --- | --- | --- | --- | --- |
| `ct` | 当前配置（平台/种子表字段） | spider 代码未读取；平台补爬按种子表 `ct` 升序取种子（OPS §3.3.4） | **不修改（保留）** | 规则 1；当前配置非空 |
| `seed_group_code` | 当前配置（种子表列） | `AUTO_TOPIC=True` 时 kafka topic 取输出行 `seed_group_code`；`add_seed_group_code_2_items` 从 `items.request['seed_group_code']` 补到输出；平台按种子组筛选 | **不修改（保留）** | 规则 1；且 `seeds_group` 引擎不自动注入该字段 |
| `batch_id` | 运行时字段（框架注入，非当前配置） | `BATCH_ID_ALIAS="weekly"`（`info.py:10`），框架 `put_batch_id` 注入 seeds；pipeline `row_keys` 含 `batch_id`（`info.py:79`） | **不新增** | 规则 2（`standby_seed=1` 不配置 `batch_id`）；规则 1（分组非空不改） |
| `$config` | 运行时字段（非种子表列） | init.mapping 默认 0（`info.py:22-25`）；download/parse 配置索引缺省 0（`deploy.py:216-221, 296-300`） | **不新增 / 待确认** | 非表列，不通过平台字段配置；单套 download/parse 默认 0 |
| `$queue_id` | 运行时字段（框架注入） | `make_seeds.py:1181-1182` 注入；`v1.py:786-793` 队列拦截 | **不新增** | 框架注入，不需平台配置 |

代码依据：

- `spiders/category/info.py:10-12`：`BATCH_ID_ALIAS = "weekly"`、`AUTO_TOPIC = True`。
- `spiders/category/info.py:17-27`：

```python
"init": [
    {
        "engine": "seeds_group",
        "mapping": {
            '$config': {'default': 0},
        }
    },
],
```

- `spiders/category/info.py:28-59`：`download` 为固定 URL/headers/json，**无 `{field}` 种子模板**。
- `spiders/category/info.py:60-71`：`parse` 只有 `rules`，**无 `mapping` 种子模板**；无 Python 直读 seeds。
- `spiders/category/info.py:76-83`：`eskafka` `row_keys: ["category_id", "batch_id"]`、`topic: "es_" + "webscraping_ecommerce_xiaomi_category_info_weekly"`。
- `spiders/category/info.py:85-98`：只有 `after_request` `is_success`，无 `turn_page`/`turnback`。
- `templates/v1.py:5-18`：`Spider(BasicSpiderTemplates)` 设置 `TASK_QUEUE_ALIAS='pdd'`、`TASK_QUEUE_KWARGS={"database": 2}` 和 `RequestsDownloader`，不引入额外种子字段。

本组待确认：

- `connector_tag=XiaoSeries` 与 `version_address=spiders.category.info.Info` 不一致，是否影响平台触发/参数注入（不影响本组字段结论）。
- `platform_ac_request_log` 代码路径因 `SEEDS_KEY` 为空不会写入（`depends/templates/v1.py:757-761`）；平台是否另行写入该表待确认。

### 2. 【Phone Official Mall】【xiaomi】spu_info_v2模块（category_list）

- seed_id：`1962446179557380097`
- seed_code：`Phone Official Mall_weekly`
- standby_seed：0；online_status：1
- 绑定调度：`1889578266576490497` 小米category_list，`schedule_run_flag=0`，`version_address=spiders.category.list.List`，`connector_tag=spiders.category.list.List`
- msg_types：serviceTable `webscraping_ecommerce_xiaomi_spu_info_v2_weekly`
- 对应 spider：`spiders/category/list.py` `class List(Spider)`
- 当前配置：`category_name`、`ct`、`seed_group_code`、`category_id`（别名均为空）
- 建议 fields JSON：**无需输出**（`current_fields` 非空，按规则 1 不修改）

逐项动作：

| 字段 | 字段性质 | 代码/平台用途 | 动作 | 原因 |
| --- | --- | --- | --- | --- |
| `category_id` | 当前配置（种子表列，OPS §2.2/§3.2.7 确认） | `download` 表单 `cat_id: "{category_id}"`（`list.py:52`）；`parse.mapping` `category_id` 默认 `"{category_id}"`（`list.py:72`）；`row_keys` 含 `category_id`（`list.py:84`） | **不修改（保留）** | 规则 1；代码强依赖 |
| `category_name` | 当前配置（种子表列，OPS §2.2/§3.2.7 确认） | `parse.mapping` `category_name` 默认 `"{category_name}"`（`list.py:73`） | **不修改（保留）** | 规则 1；代码依赖 |
| `seed_group_code` | 当前配置（种子表列） | `AUTO_TOPIC=True` 输出 topic / 输出行 `seed_group_code`（`list.py:12`；`storage.py:169-180, 242`；`public.py:223-232`） | **不修改（保留）** | 规则 1；`seeds_group` 引擎不自动注入 |
| `ct` | 当前配置（平台/种子表字段） | spider 代码未读取；平台补爬按种子表 `ct` 排序 | **不修改（保留）** | 规则 1 |
| `batch_id` | 运行时字段（框架注入，非当前配置） | `BATCH_ID_ALIAS="weekly"`（`list.py:10`）→ `put_batch_id` 注入；`row_keys` 含 `batch_id`（`list.py:84`） | **不新增** | 规则 1（分组非空不改）；框架已注入，无需平台字段 |
| `$config` | 运行时字段（非种子表列） | download/parse 配置索引缺省 0（`deploy.py:216-221, 296-300`） | **不新增** | 非表列；本组 init 无 mapping，单套配置默认 0 |
| `$queue_id` | 运行时字段（框架注入） | `make_seeds.py:1181-1182` | **不新增** | 框架注入 |

非种子输入字段：`spu_id` 出现在 `parse.rules`（`list.py:61` `'spu_id': 'product_id'`）和 `row_keys`（`list.py:84`），是响应解析出的输出字段，**不是种子输入字段，不需要种子字段配置**。

代码依据：

- `spiders/category/list.py:10-12`：`BATCH_ID_ALIAS = "weekly"`、`AUTO_TOPIC = True`。
- `spiders/category/list.py:17-23`：`init` 为 `{"engine": "seeds_group"}`，**无 init.mapping**。
- `spiders/category/list.py:48-53`：

```python
"data": {
    "client_id": "180100031051",
    "channel_id": "",
    "webp": "1",
    "cat_id": "{category_id}"
},
```

- `spiders/category/list.py:71-74`：

```python
"mapping": {
    "category_id": {"default": "{category_id}"},
    "category_name": {"default": "{category_name}"},
}
```

- `spiders/category/list.py:81-88`：`eskafka` `row_keys: ["spu_id", "category_id", "batch_id"]`、`topic: "es_" + "webscraping_ecommerce_xiaomi_spu_info_v2_weekly"`。
- `spiders/category/list.py:90-106`：只有 `after_request` `is_success`，**无 `turn_page`/`turnback`**；无 Python 直读 seeds。
- 基类依赖：`templates/v1.py:5-18` 同组 1；`AUTO_TOPIC`/`seed_group_code` 链路见 `depends/packages/storage.py:169-180, 242`、`depends/packages/public.py:223-232`、`depends/templates/v1.py:306-310`。

本组待确认：

- `seed_name` 与 seed 3 同名「spu_info_v2模块」，按 `seed_id` + `serviceTable` + `version_address` 绑定，不以名称判断。

### 3. 【Phone Official Mall】【xiaomi】spu_info_v2模块（sku detail）

- seed_id：`1962446310532911106`
- seed_code：`Phone Official Mall_weekly`
- standby_seed：0；online_status：1
- 绑定调度：`1887327663800389634` 小米sku详情周度，`schedule_run_flag=0`，`version_address=spiders.sku.detail.Detail`，`connector_tag=spiders.sku.detail.Detail`
- msg_types：serviceTable `webscraping_ecommerce_xiaomi_sku_info_v2_weekly`
- 对应 spider：`spiders/sku/detail.py` `class Detail(Spider)`
- 当前配置：`spu_id`、`ct`、`seed_group_code`（别名均为空）
- 建议 fields JSON：**无需输出**（`current_fields` 非空，按规则 1 不修改）

逐项动作：

| 字段 | 字段性质 | 代码/平台用途 | 动作 | 原因 |
| --- | --- | --- | --- | --- |
| `spu_id` | 当前配置（种子表列，OPS §2.2/§3.4.7 确认） | `download` json `{"productId": "{spu_id}"}`（`detail.py:37`）；`parse.mapping` `seed_spu_id` 默认 `"{spu_id}"`（`detail.py:81-85`）；`row_keys` 含 `spu_id`（`detail.py:92`） | **不修改（保留）** | 规则 1；代码强依赖 |
| `seed_group_code` | 当前配置（种子表列） | `AUTO_TOPIC=True` 输出 topic / 输出行 `seed_group_code`（`detail.py:22`；`storage.py:169-180, 242`；`public.py:223-232`） | **不修改（保留）** | 规则 1；`seeds_group` 引擎不自动注入 |
| `ct` | 当前配置（平台/种子表字段） | spider 代码未读取；平台补爬按种子表 `ct` 排序 | **不修改（保留）** | 规则 1 |
| `batch_id` | 运行时字段（框架注入，非当前配置） | `BATCH_ID_ALIAS='weekly'`（`detail.py:20`）→ `put_batch_id` 注入；`row_keys` 含 `batch_id`（`detail.py:92`） | **不新增** | 规则 1（分组非空不改）；框架已注入 |
| `$config` | 运行时字段（非种子表列） | download 为 dict 时 `load_config` 不按索引切换；parse 索引缺省 0（`deploy.py:216-221, 296-300`） | **不新增** | 非表列；单套配置默认 0 |
| `$queue_id` | 运行时字段（框架注入） | `make_seeds.py:1181-1182` | **不新增** | 框架注入 |

非种子输入字段：`sku_id`、`spu_id` 等为 `parse.rules` 从响应解析的输出字段（`detail.py:64-79`）与 `row_keys`（`detail.py:92`），不通过种子字段配置。

代码依据：

- `spiders/sku/detail.py:20-22`：`BATCH_ID_ALIAS = 'weekly'`、`AUTO_TOPIC = True`。
- `spiders/sku/detail.py:27-33`：`init` 为 `{"engine": "seeds_group"}`，**无 init.mapping**。
- `spiders/sku/detail.py:34-37`：

```python
"download": {
    "url": 'https://m.mi.com/mtop/xiaomishop/product/info',
    "method": "get",
    'json': [{}, {"productId": "{spu_id}"}],
```

- `spiders/sku/detail.py:81-85`：

```python
"mapping": {
    "seed_spu_id": {
        "default": "{spu_id}"
    }
}
```

- `spiders/sku/detail.py:88-96`：`kafka` `row_keys: ['batch_id', 'sku_id', 'spu_id']`、`topic: 'es_webscraping_ecommerce_xiaomi_sku_info_v2_weekly'`。
- `spiders/sku/detail.py:97-115, 118-124`：`before_pipline` `clean_sku_fields` 只清洗 items 字段，不读 seeds；**无 `turn_page`/`turnback`**，无 Python 直读 seeds。
- 基类依赖：`templates/v1.py:5-18` 同组 1。

本组待确认：

- `seed_name` 为「spu_info_v2模块」，但 `serviceTable` 为 `sku_info_v2_weekly`、调度为「小米sku详情周度」、spider 为 `sku/detail.py`；按 `seed_id` + `serviceTable` + `version_address` 绑定。

### 4. 【Phone Official Mall】【xiaomi】spu_info模块（search list）

- seed_id：`1962446016297422850`
- seed_code：`Phone Official Mall_weekly`
- standby_seed：1；online_status：1
- 绑定调度：`1887326825640038402` 小米spu搜索列表周度，`schedule_run_flag=1`，`version_address=spiders.search.List`，`connector_tag=spiders.search.List`
- msg_types：serviceTable `webscraping_ecommerce_xiaomi_spu_info_weekly`
- 对应 spider：`spiders/search.py` `class List(Spider)`
- 当前配置：`ct`、`seed_group_code`（别名均为空）
- 建议 fields JSON：**无需输出**（`current_fields` 非空，按规则 1 不修改）

逐项动作：

| 字段 | 字段性质 | 代码/平台用途 | 动作 | 原因 |
| --- | --- | --- | --- | --- |
| `seed_group_code` | 当前配置（种子表列） | `AUTO_TOPIC=True` 输出 topic / 输出行 `seed_group_code`（`search.py:11`；`storage.py:169-180, 242`；`public.py:223-232`） | **不修改（保留）** | 规则 1；`seeds_group` 引擎不自动注入 |
| `ct` | 当前配置（平台/种子表字段） | spider 代码未读取；OPS §3.3.4 记录平台补爬按种子表 `ct` 升序取种子 | **不修改（保留）** | 规则 1 |
| `page` | 运行时字段（非种子表列，非当前配置） | init.mapping 默认 1（`search.py:18-20`）；`download` `page_index: '{page}'`（`search.py:49`）；`turn_page` match `items.request['page']*40 < ...`（`search.py:105`）；`turn_page` 自增（`scripts.py:371-374`） | **不新增 / 待确认** | 非表列；规则 1 不改非空分组；运行时默认值见待确认 |
| `batch_id` | 运行时字段（框架注入，非当前配置） | `BATCH_ID_ALIAS='weekly'`（`search.py:9`）→ `put_batch_id` 注入；`row_keys` 含 `batch_id`（`search.py:90`） | **不新增** | 规则 2（`standby_seed=1` 不配置 `batch_id`）；规则 1 |
| `$config` | 运行时字段（非种子表列） | download/parse 索引缺省 0（`deploy.py:216-221, 296-300`） | **不新增** | 非表列；单套配置默认 0 |
| `$queue_id` | 运行时字段（框架注入） | `make_seeds.py:1181-1182` | **不新增** | 框架注入 |

非种子输入字段：`spu_id`、`spu_name`、`category_id`、`category_name` 等为 `parse.rules` 响应输出字段（`search.py:62-85`）与 `row_keys`（`search.py:90`），不通过种子字段配置。

代码依据：

- `spiders/search.py:9-11`：`BATCH_ID_ALIAS = 'weekly'`、`AUTO_TOPIC = True`。
- `spiders/search.py:15-22`：

```python
init = [
    {
        "engine": "seeds_group",
        "mapping": {
            'page': {'default': 1}
        }
    }
]
```

- `spiders/search.py:47-49`：

```python
"data": {
    'client_id': '180100031051',
    'page_index': '{page}',
```

- `spiders/search.py:62-85`：`parse` 只有 `rules`，**无 `mapping` 种子模板**；无 Python 直读 seeds。
- `spiders/search.py:86-94`：`eskafka` `row_keys: ['batch_id', 'spu_id', 'spu_name']`、`topic: "es_webscraping_ecommerce_xiaomi_spu_info_weekly"`。
- `spiders/search.py:100-109`：

```python
"before_pipline": [
    {
        "func": scripts.turn_page,
        "kwargs": {
            "match": [
                "items.request['page']*40 < response.json()['data']['total']",
            ]
        }
    },
]
```

- `lego/packages/scripts.py:371-374`：`turn_page` 以 `seeds.get(__key__, 0)` 计算下一页并写回 `__next__`。
- `lego/libs/network/request.py:501-510`：`Request.__getitem__` 缺键返回 `None`；若 `page` 不在 seeds，`items.request['page']*40` 会因 `None*40` 报错（或 `page_index` 渲染为空串，`make_request.py:18-24`）。
- OPS 文档 §3.3.1/§3.3.3：2026-12-07 观测批次该调度请求 29 次、产出 998 行，说明运行时 `page` 实际有值；文档将种子来源记为「单条种子组配置（`seeds_group`，`page` 默认 1）」，该结论来源为代码 `init`，本次未实测。

本组待确认：

- `page` 在 `seeds_group` 引擎下如何获得初值（init.mapping 是否生效，或平台注入）；本组当前未配置 `page` 字段，按规则 1 不改。
- 规则 2：本组 `standby_seed=1`，不配置 `batch_id`；框架注入链路见 `depends/templates/v1.py:250-258, 451-459`。

### 5. 【Phone Official Mall】【xiaomi】评论模块

- seed_id：`1962446477881446402`
- seed_code：`Phone Official Mall_weekly`
- standby_seed：0；online_status：1
- 绑定调度：`1887328607522115586` 小米spu评论周度，`schedule_run_flag=0`，`version_address=spiders.sku.comment.List`，`connector_tag=spiders.sku.comment.List`
- msg_types：serviceTable `webscraping_ecommerce_xiaomi_comment_info_weekly`
- 对应 spider：`spiders/sku/comment.py` `class List(Spider)`
- 当前配置：`spu_id`、`ct`、`seed_group_code`（别名均为空）
- 建议 fields JSON：**无需输出**（`current_fields` 非空，按规则 1 不修改）

逐项动作：

| 字段 | 字段性质 | 代码/平台用途 | 动作 | 原因 |
| --- | --- | --- | --- | --- |
| `spu_id` | 当前配置（种子表列，OPS §2.2/§3.5.7 确认） | 两段 download 的 `goods_id`/`v_pid` 模板 `"{spu_id}"`（`comment.py:37, 62-63`）；两段 `parse.mapping` 默认 `"{spu_id}"`（`comment.py:91, 119`） | **不修改（保留）** | 规则 1；代码强依赖 |
| `seed_group_code` | 当前配置（种子表列） | `parse[0].mapping` 模板 `"{seed_group_code}"`（`comment.py:93`）；`AUTO_TOPIC=True` 输出 topic / 输出行（`comment.py:14`；`storage.py:169-180, 242`；`public.py:223-232`） | **不修改（保留）** | 规则 1；`seeds_group` 引擎不自动注入 |
| `ct` | 当前配置（平台/种子表字段） | spider 代码未读取；平台补爬按种子表 `ct` 排序 | **不修改（保留）** | 规则 1 |
| `$config` | 运行时字段（非种子表列，非当前配置） | init.mapping 默认 0（`comment.py:26-30`）；download/parse 配置索引缺省 0（`deploy.py:216-221, 296-300`）；`request["$config"] in [0]`/`[1]` 两步切换（`comment.py:170, 183`）；`change_comment`/`is_success` 读 `seeds.get('$config')`（`comment.py:149-150, 198-200`） | **不新增 / 待确认** | 非表列；规则 1；运行时默认值见待确认 |
| `session_id` | 运行时字段（非种子表列，非当前配置） | init.mapping factory 生成 uuid（`comment.py:28`）；`download[0]` 参数 `session_id: "{session_id}"`（`comment.py:40`） | **不新增 / 待确认** | 非表列；运行时生成，不通过平台字段配置 |
| `page` | 运行时字段（非种子表列，非当前配置） | init.mapping 默认 1（`comment.py:29`）；`parse[0].mapping` 默认 1（`comment.py:92`）；`download[1]` `page_index: '{page}'`（`comment.py:65`）；`turn_page` match `seeds['page']<10 and ...`（`comment.py:187`）并自增（`scripts.py:371-374`） | **不新增 / 待确认** | 非表列；规则 1；运行时默认值见待确认 |
| `batch_id` | 运行时字段（框架注入，非当前配置） | `BATCH_ID_ALIAS='weekly'`（`comment.py:12`）→ `put_batch_id` 注入；`row_keys` 含 `batch_id`（`comment.py:131`） | **不新增** | 规则 1（分组非空不改）；框架已注入 |
| `$queue_id` | 运行时字段（框架注入） | `make_seeds.py:1181-1182` | **不新增** | 框架注入 |

非种子输入字段：`sku_id`、`comment_id`、`comments_count` 等为响应解析结果（`comment.py:87-88, 99-116`）和 `row_keys`（`comment.py:131`），不是种子表列。

代码依据：

- `spiders/sku/comment.py:12-14`：`BATCH_ID_ALIAS = 'weekly'`、`AUTO_TOPIC = True`。
- `spiders/sku/comment.py:21-32`：

```python
"init": [
    {
        "engine": "seeds_group",
        "mapping": {
            '$config': {'default': 0},
            'session_id': {"factory": lambda x: str(uuid.uuid4())},
            'page': {'default': 1},
        }
    },
],
```

- `spiders/sku/comment.py:37-42`：`params` 中 `"goods_id": "{spu_id}"`、`"v_pid": "{spu_id}"`、`"session_id": "{session_id}"`。
- `spiders/sku/comment.py:61-68`：`params` 中 `'goods_id': '{spu_id}'`、`'v_pid': '{spu_id}'`、`'page_index': '{page}'`。
- `spiders/sku/comment.py:90-94`：

```python
"mapping": {
    "spu_id": {"default": "{spu_id}"},
    "page": {"default": 1},
    "seed_group_code": {"default": "{seed_group_code}"}
},
```

- `spiders/sku/comment.py:118-121`：第二段 `parse.mapping` 使用 `{spu_id}`、`{comments_count}`。
- `spiders/sku/comment.py:149-150, 170-179, 183-190`：`is_success` 读 `seeds.get('$config')`；`before_pipline` 按 `request["$config"] in [0]`/`[1]` 切换 `next_step`/`turn_page`；`next_step` `__post_scripts__` 合并 `{**seeds, **items.first, "$config": 1}`；`turn_page` match `seeds['page']<10 and seeds['page']<response.get('data.page_total')`（`seeds['page']` 为 dict 直接下标，缺键会 KeyError）。
- `spiders/sku/comment.py:196-208`：`change_comment` 直接读 `response.request.seeds.get("$config")`（Python 直读 seeds）。
- `spiders/sku/comment.py:124-135`：`kafka` `row_keys: ['batch_id', 'sku_id', 'comment_id']`、`topic: 'es_webscraping_ecommerce_xiaomi_comment_info_weekly'`。
- OPS 文档 §3.5.1/§3.5.2：2026-12-07 观测批次请求 30228 次、产出 81812 行，两步流程 `$config` 0/1 实际运行；文档记录 `session_id` 在请求级自动生成。

本组待确认：

- `$config`、`page`、`session_id` 在 `seeds_group` 引擎下的运行时注入方式（init.mapping 合并顺序、是否每次请求重新生成 `session_id`）。
- `seed_group_code` 若缺失，`parse[0].mapping` 渲染为空串且 `AUTO_TOPIC` 取不到值（`storage.py:177-178, 242-243` `assert _topic`），当前已配置，保持。

## 待确认

1. **平台字段别名语义未实测**：海外流程文档（`acquisition/海外采集平台种子分组字段配置流程.md`）只抓到「别名与字段名相同」的保存成功样例，未验证别名与字段名不同时 seeds 键名如何变化。本次 5 个分组均不修改，不涉及别名改动。
2. **`seeds_group` 引擎下 `init.mapping` 的合并顺序/是否生效未实测**：`depends/packages/make_seeds.py:1181-1184` 对 `seeds_group` 引擎只补 `$queue_id`，不直接合并 spider 的 `init.mapping`；`search.py` 的 `page`、`comment.py` 的 `$config`/`page`/`session_id` 依赖该默认值。OPS 文档记录的 2026-12-07 运行结果（search 29 次请求、comment 30228 次请求）间接说明运行时这些键有值，但具体注入路径待确认。
3. **种子表完整列清单未取元数据**：本次未调用平台 `tableInfo` 或查库，`ecommerce_phone_official_mall_base_seed_fdc` 的完整列仅按 OPS 文档确认了 `spu_id`、`sku_id`、`category_id`、`category_name`、`seed_group_code`；`ct` 是否确为表列、`batch_id`/`modify_at` 等列是否存在，待只读元数据核对。当前 5 组 `current_fields` 非空，不影响本次“不修改”结论。
4. **`batch_id` 框架注入链路**：`depends/templates/v1.py:250-258, 451-459` 在 `before_put_seeds`/`before_save_status` 用 `BATCH_ID_ALIAS='weekly'` 写入 seeds；若平台种子下发不经过该事件或 `batch_id` 被表行覆盖，需以运行日志/回读确认。两个待命池按规则 2 不配置 `batch_id`。
5. **seed 2/3 同名**：`seed_name` 均为「spu_info_v2模块」，实际 spider/输出表不同；本方案按 `seed_id`、`serviceTable`、`version_address` 绑定，建议平台侧核对名称是否需要区分（本次不改平台配置）。
6. **seed 1 的 `connector_tag=XiaoSeries` 与 `version_address=spiders.category.info.Info` 不一致**：是否影响调度执行/种子注入待确认。
7. **海外保存接口语义**：`batchEditSeedField` 的覆盖/合并、多分组批量保存、字段顺序等仍未全部验证；本次 5 组全部不修改，无提交计划。若后续执行写入，需先按海外流程 `getSeedFields` 回读当前值，提交后回读确认。
8. **`platform_ac_request_log` 写入**：代码 `_put_records` 需要 `SEEDS_KEY` 非空（`depends/templates/v1.py:68-69, 757-761`），本项目未设置 `SEEDS_KEY`；该 requestTable 是否由平台侧写入待确认（不影响种子字段配置）。

## 来源与相关记录

- 输入：`D:/projects/ai_daily/.tmp_overseas_plan/xiaomi.json`（5 个种子分组、当前 `acq_seed_field`、调度与 spider 入口）。
- 代码：`D:/project_clean/xiaomi`（master，HEAD `8fd7d89`），文件 `spiders/category/info.py`、`spiders/category/list.py`、`spiders/search.py`、`spiders/sku/detail.py`、`spiders/sku/comment.py`、`templates/v1.py`、`docs/xiaomi_OPS.md`。
- 框架：`D:/envs/lego_overseas/Lib/site-packages`（lego 2.4.alpha11、depends 2.4.alpha26，与 `requirements.txt` 的 `lego-swa>=2.4.a0,<=2.4b0` 匹配）。
- 相关记录：[海外采集平台种子分组字段配置流程](../海外采集平台种子分组字段配置流程.md)、[采集平台记录](../README.md)。
