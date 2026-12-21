# Argos 国内采集平台种子分组字段修改方案

最后核验：2026-12-16（按最终执行规则修订；基于本地工作区静态分析）

## 最终执行规则（2026-12-16 修订，覆盖下文旧建议）

1. **已经配置了的种子分组不再改动**：`acq_seed_field` 非空的分组保持现状，不新增、不删除、不改别名。
2. **待命种子池不配置 `batch_id`**：`standby_seed=1` 的分组不在平台字段配置里加 `batch_id`，统一放到代码中处理。

| 种子分组 | seedId | standby_seed | 当前配置 | 最终动作 |
| --- | --- | --- | --- | --- |
| 【Argos】sku评论详情种子 | `1925064897433374721` | 0 | 已配置 5 个字段（本次补齐） | **已配置，后续不修改** |
| 【Argos】品类信息种子 | `1925094089264926722` | 1 | 已配置 | **不修改** |
| 【Argos】品类列表页种子 | `1925064703525638145` | 1 | 已配置 6 个字段（本次补齐，未配 `batch_id`） | **已配置，后续不修改** |

> 下文旧方案中与上表冲突的“已配置分组补 `batch_id`/改别名”建议已废止，以本表为准。

## 当前信息

结论先行：

1. 按最终规则，Argos 三个在线种子分组中：`category_info` 已配置，不修改；`category_list`、`comment_list` 当前字段配置为空，需要新增。`category_list` 靠 `download` 配置里的 `{page}`、`{cat3_pimid}`、`{cat3_type}`、`{cat3_id}`、`{cat3_name}`、`{next_cate_url}`、`{url}` 等模板渲染请求，缺字段会被 Lego 按 `errors='fill'` 填成空字符串。
2. `comment_list`（`sku_id` 评论详情）依赖 `sku_id`、`submit_date`、`page`/`offset`（`page`、`offset` 由 `spiders/comment.py:159-162` 的 init mapping 分别给 default 0；`offset` 还由 `__post_scripts__` 翻页时回写，因此这两个不一定必须出现在种子字段配置，但 `seed_group_code`/`batch_id` 是平台回写、Kafka 路由与日志定位要用的字段）。
3. `category_info` 已配置 `ct`、`seed_group_code`，按规则不修改；`category_list` 当前空配置，建议补 `cat3_id`、`cat3_pimid`、`cat3_type`、`cat3_name`、`ct`、`seed_group_code`，且它属于待命种子池，不配置 `batch_id`。
4. 现有配置中 `seed_group_code` 字段别名留空的行为需要和代码里 `response.request.seeds.get("seed_group_code")` 对齐：Lego 平台注入种子字段实际键名取决于平台字段下发方式；本文按「字段名原样写入 seeds」作为保守假设（别名空=同名字段），并在待确认列出别名语义未实测。

> 口径说明：本文只推荐 `ecommerce_argos_base_seed_fdc` 种子表中真实存在的字段；表中不存在的 `page`、`offset`、`current_level`、`next_cate_url`、`$config` 等是运行时注入的种子里级字段/平台别名模式，逐一按代码依据标注，不擅自把它们当作表字段硬配。

## 仓库核对

| 项 | 值 |
| --- | --- |
| 本地仓库 | `D:/projects/argos` |
| 平台 git_url | `https://10.0.0.184/webscraping/ecommerce/argos.git` |
| 本地 origin | `https://1.14.197.109/webscraping/ecommerce/argos.git` |
| 分支 | `master` |
| HEAD | `eb925a0 fix(spider): 停用评论采集中的 syndication 字段映射`（2026-12-15 22:12:20 +0800） |
| 工作区状态 | 有未跟踪文件：`.claude/`、`docs/`、`readme.md`、`spiders/MainThread/`（浏览器 profile）、`utils/downloader/`；无对已跟踪代码文件的未提交修改 |

结论：平台 `git_url` 与本地 `origin` 仅 Git 服务主机别名不同（`10.0.0.184` vs `1.14.197.109`），仓库路径一致（`/webscraping/ecommerce/argos.git`），无路径差异。分析以当前工作区 tracked 代码为准；未提交的未跟踪目录中 `utils/downloader/`、`spiders/MainThread/` 未发现影响种子字段读取的逻辑（`utils/chrome_proxy_extension` 等已在 git 中，不涉及种子字段）。

## 范围汇总表

| # | 种子分组 | seed_id | seed_code | 对应 spider | 当前字段配置 | 建议字段（含别名） |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 【Argos】sku评论详情种子 | `1925064897433374721` | `Argos_Weekly` | `spiders/comment.py` (`class List(V1)`) | 空 | `ct`, `seed_group_code`, `sku_id`, `submit_date`, `batch_id`（page/offset 运行时注入，见详述） |
| 2 | 【Argos】品类信息种子 | `1925094089264926722` | `Argos_weekly` | `spiders/category/info.py` (`class Info(V1)`) | `ct`, `seed_group_code` | `ct`, `seed_group_code`, `batch_id`（`current_level`、`next_cate_url` 为表外运行时字段，待确认，见详述） |
| 3 | 【Argos】品类列表页种子 | `1925064703525638145` | `Argos_weekly` | `spiders/category/list.py` (`class List(V1)`) | 空 | `ct`, `seed_group_code`, `batch_id`, `cat3_id`, `cat3_pimid`, `cat3_type`, `cat3_name`（`page` 为表外运行时字段，待确认） |

种子表全部字段（来自 brief，`ecommerce_argos_base_seed_fdc`）：

`batch_id`(date), `gen_uuid`(varchar), `seed_group_code`(varchar), `sku_id`(varchar), `cat3_pimid`(varchar), `cat3_name`(varchar), `submit_date`(varchar 截止时间), `ct`(bigint), `host_ip`(varchar 主机ip), `modify_at`(bigint 数据修改时间), `cat3_id`(varchar), `cat3_type`(varchar), `url`(varchar)。

平台与框架字段语义（依据）：

- 平台 `batchEditSeedField` 的 `fields[].fieldName` 对应平台元数据 `fieldMetaList[].key`；`fieldAliasName` 为别名，平台已有 `0/$config`、`1/page` 的常量别名模式（见 `acquisition/国内采集平台种子分组字段配置流程.md` 当前验证记录与同批分组配置样例）。别名未做对比回读实测，见待确认。
- `lego/core/spider/deploy.py:410-415`：

```python
                mapping: dict = universal.render_template(
                    setting['mapping'],
                    __env__['response'].request.seeds,
                    errors="fill",
                    null="convert"
                )
```

- `lego/packages/make_request.py:21-30` 的 `config2request`：

```python
    config = render_template(
        template={**config},
        base=base,
        errors='fill',
        null="convert",
        render=render,
    )
    return Request(**config)
```

- `lego/utils/universal.py:192-235`：`errors='fill'` 时缺字段 `base.setdefault(e.args[0], fill)`，`fill` 默认 `""`；`null="convert"` 会把 `None` 转为空字符串。因此 `download` 的 URL/params/headers/body 及 `parse.mapping` 中任何 `{field}` 模板，种子缺该字段时不报错而是填空字符串。
- `depends/packages/make_seeds.py:1445` 在种子分组 init 时注入 `mapping['$queue_id'] = {"default": seeds_queue.queue_id}`；即每条种子都带 `$queue_id`（值为分组 ID）。
- `depends/packages/public.py:230`（before_pipline 默认事件 `add_seed_group_code_2_items`）读取 `items.request['seed_group_code']` 并 `setdefault(seed_group_code=...)` 写入业务输出，所以 `seed_group_code` 是否在种子里会影响到产出表的 `seed_group_code` 列（详见各分组）。
- `depends/packages/storage.py:185-195,258-270`：`AUTO_TOPIC=True` 时，Kafka topic 取 `seed_group_code` 或 `target_seed_group_code`：`es_webscraping_sgc_{seed_group_code}_{env}`；否则取静态 `$TOPIC`。三个分组均 `AUTO_TOPIC = True`，因此 `seed_group_code` 是 Kafka 路由必须字段（输出表名即 brief 的 `webscraping_ecommerce_argos_*_weekly`）。
- `lego/core/downloader/base.py:108,156`、`lego/core/spider/air.py:1230,1255`、`packages/seed_put_reconcile.py:33-38` 都以 `seeds.get("seed_group_code") or seeds.get("$queue_id")` 兜底定位分组，说明平台没有 `seed_group_code` 时仍可用 `$queue_id`，但日志/输出表列会缺。
- `depends/templates/v1.py:259-268` 的 `put_batch_id` 在放入种子队列/保存状态时 `seeds.setdefault("batch_id", self.batch_id)`；`depends/templates/v1.py:455-468` 中 `BATCH_ID_ALIAS='weekly'/'monthly'` 自动生成 `self.batch_id`。因此 `batch_id` 即使不在种子表字段配置里，运行时也会兜底写入；但爬虫自身 `mapping` 里 `{"default": self.batch_id}`（如 `category/list.py:129`、`category/info.py:241`、`comment.py:230` 等）读的是 `self.batch_id` 而不是种子 `batch_id`，匹配输出表按 `batch_id` 分区时两者值一致，字段配置的 `batch_id` 主要给 `request.seeds`/Kafka key/日志使用（见各分组依据）。
- `lego/core/spider/air.py:2645` 调试/恢复路径 `seeds.setdefault('batch_id', getattr(self.ins, 'batch_id', ''))`，再次说明 `batch_id` 有默认兜底。

> 注意：以上对「别名空=同名字段」的假设来自现有配置形态（brief 中 `ct`、`seed_group_code` 均为空别名，且平台已有样例 `fieldName=1, fieldAliasName=page` 表明可令别名生成 seeds 里新键）。平台实际下发 seeds 键名是否严格按 alias 还取决于平台字段配置实现，见待确认事项；本方案不把未验证的重命名别名写入强推配置。

## 种子分组详细方案

### 1【Argos】sku评论详情种子（seed_id `1925064897433374721`）

#### 当前配置

`[]`（空）。

#### 代码定位与字段依赖

- spider 文件：`spiders/comment.py`，`class List(V1)`，`BATCH_ID_ALIAS = 'weekly'`（line 20），`AUTO_TOPIC = True`（line 22）。
- `init` mapping（`spiders/comment.py:152-163`）：

```python
        init = [
            {
                "engine": "seeds_group",
                ...
                "mapping": {
                    'page': {'default': 0},
                    'offset': {'default': 0},
                }
            }
        ]
```

  说明 `page`、`offset` 由 init mapping 自动给默认值（0），不要求种子表存在这两个字段；但这两个键会在每条种子中存在（init mapping 属于平台 seed_group 下发 mapping 叠加，字段缺失时用 default），后续翻页依赖它们。

- `download`（`spiders/comment.py:165-197`）：

```python
                "url": 'https://www.argos.co.uk/product-api/bazaar-voice-reviews/partNumber/{sku_id}',
                ...
                "params": {
                    'Limit': '100',
                    'Sort': 'SubmissionTime:Desc',
                    'returnMeta': 'true',
                    "Offset": "{offset}"
                },
```

  `{sku_id}` 是 URL 模板，`{offset}` 是 params 模板；`errors='fill'` 下缺 `sku_id` 会渲染成空字符串 → URL 变成 `/partNumber/`，请求失败/数据错位。`offset` 虽在 init mapping 有默认值，但建议确认 init mapping 是否在所有路径（含补爬/重试）都生效；代码上 `page`/`offset` 不是种子表字段，不推荐作为 `acq_seed_field` 字段新增（见待确认）。
- `parse.mapping`（`spiders/comment.py:218-224`）：

```python
                "mapping": {
                    "seeds_id": {"default": '{sku_id}'},
                    # 'type': {"default":'review'}
                }
```

  缺 `sku_id` 时 `seeds_id` 会被渲染成 `""`（errors='fill'），业务输出键 `seeds_id`（row_keys 之一，line 230）会变成空键。
- `events.before_pipline` 中 `scripts.turn_page` 的 `__pre_scripts__`（`spiders/comment.py:258-273`）：

```python
                            'dead_line = request.seeds.get("submit_date")',
                            'last_submit_date = items[-1].get("submit_date") if items else None',
                            ...
                            "is_continue = (not last_submit_date) or (not dead_line) or (last_submit_date_time > seeds_submit_date_time)",
                            ...
                            "items and ((seeds['page']+1)*100 < response.json()['data']['TotalResults']) and is_continue",
                            ...
                            "__next__ = {**seeds, 'offset': seeds.get('offset') + 100, 'page': seeds.get('page') + 1}",
```

  `request.seeds.get("submit_date")` 是截止时间的关键词；`seeds['page']` 是翻页匹配条件。注意 `seeds['page']` 直接下标访问，若 `page` 未注入会 `KeyError`；代码依赖 init mapping 提供默认 0，种子表没有 `page` 列，因此这里的依赖是 init mapping 而不是种子表字段。`submit_date` 是种子表字段（brief：`submit_date` varchar 截止时间），必须配置，否则 `dead_line=None`，`is_continue` 退化为恒 True，等于丧失截止时间控制（代码容错但业务不符合）。
- `events.after_request`：`request_success`（`spiders/comment.py:88-132`）读 `seed.get("sku_id")`（line 99）、`seed.get("page", 0)`（line 101）、`response.request.seeds.get("seed_group_code")`（line 111），`batch_id: self.batch_id`（line 112）；`msg["seed"]=json.dumps(seed)`。说明输出 QC 日志中 `seed_id` 需要 `sku_id`，`seed_group_code` 为平台注入字段。
- pipeline（`spiders/comment.py:227-236`）：

```python
                'engine': 'eskafka',
                'kafka': self.kafka,
                'row_keys': ['seeds_id', 'sku_id', 'user_id', 'submit_date', 'batch_id'],
                'topic': "es_webscraping_ecommerce_argos_comment_info_weekly",
                "success": True,
                "mapping": True,
```

  `row_keys` 中 `seeds_id` 依赖 `{sku_id}` mapping、`batch_id` 依赖 seeds/`self.batch_id`；`topic` 为静态，但 `AUTO_TOPIC=True` 时 `storage.get_topic` 会根据 `seed_group_code` 拼 `es_webscraping_sgc_{seed_group_code}_{env}`（见框架依据），因此 `seed_group_code` 需可用（`$queue_id` 注入可兜底，但建议显式字段配置以保持与现有分组一致）。
- `__main__` 中（`spiders/comment.py:298-311`）：

```python
        TOPIC=f"es_webscraping_sgc_1925064897433374721_prod",
        concurrency=1,
        queue_name="ACQ_SEED:argos:1925064897433374721:2026-12-14",
        # survey=[
        #     {'batch_id': '2025-02-07', 'page': 0, 'sku_id': 3413034, "submit_date": "2022-04-13T11:56:00.000+00:00", "offset": 0}
        # ],
```

  注释中的 `survey` 样例给出该分组实际种子形如 `{batch_id, page, sku_id, submit_date, offset}`；其中 `sku_id`、`submit_date`、`batch_id` 属于种子表字段，`page`/`offset` 为运行时字段。`queue_name` 中的 `1925064897433374721` 是分组 ID（`$queue_id`）。

#### 建议完整字段列表

| fieldName | fieldAliasName | 动作 | 依据 |
| --- | --- | --- | --- |
| `ct` | 空 | 新增 | 平台字段配置同类分组通用保留字段（brief 其他分组已有、`category_info` 当前配置有）；种子表存在 `ct`。代码不直接读 `ct`，属于平台标准字段。 |
| `seed_group_code` | 空 | 新增 | `spiders/comment.py:111` `response.request.seeds.get("seed_group_code")`；`AUTO_TOPIC=True`（line 22）按框架 `storage.py:193-194` 需要它拼 Kafka topic。 |
| `sku_id` | 空 | 新增 | `download` URL `{sku_id}`（line 167）、`parse.mapping` `seeds_id: {sku_id}`（line 221）、`request_success` `seed.get("sku_id")`（line 99）、`row_keys` 含 `seeds_id`/`sku_id`（line 230）。缺少时 request URL 渲染空、`seeds_id` 为空。 |
| `submit_date` | 空 | 新增 | `before_pipline` `dead_line = request.seeds.get("submit_date")`（line 261）；缺少会令截止时间判断失效。 |
| `batch_id` | 空 | 新增（或保留兜底，见待确认） | `row_keys` 含 `batch_id`（line 230）、`request_success` `msg["batch_id"]=self.batch_id`（line 112）；`batch_id` 有 `put_batch_id` 兜底（框架）但显式配置与输出表分区字段对齐更稳妥。 |
| `page` | 空 | 待确认（不放表字段；若平台需显式，使用常量别名模式另行确认） | 代码 `seeds['page']`（line 269）+ init mapping `page default 0`（line 160）；种子表无 `page` 列。平台已有 `fieldName=1, alias=page` 常量别名模式（见流程文档与同批 fnac 配置），但此分组 init mapping 已兜底，故不推荐硬加。 |
| `offset` | 空 | 待确认（不放表字段） | init mapping `offset default 0`（line 161）+ `__post_scripts__` 回写 `offset+100`（line 272）；种子表无 `offset` 列。 |

**不建议移除**任何字段（当前为空，无从移除；`gen_uuid`、`host_ip`、`modify_at`、`cat3_*`、`url`、`cat3_type` 该分组代码均未引用，不推荐写入，避免把业务输出字段误当种子字段）。

#### 可直接用于 `batchEditSeedField` 的 fields JSON 数组

```json
[
  { "fieldName": "ct", "fieldAliasName": "" },
  { "fieldName": "seed_group_code", "fieldAliasName": "" },
  { "fieldName": "sku_id", "fieldAliasName": "" },
  { "fieldName": "submit_date", "fieldAliasName": "" },
  { "fieldName": "batch_id", "fieldAliasName": "" }
]
```

> 说明：`page`/`offset` 若平台必须通过字段配置从种子上取，需另行按常量别名模式（例如 `fieldName` 选一个表字段并 alias `page`）确认，不建议在未确认别名语义前写入。

#### 修改原因小结

`sku_id` 是请求 URL 与 `seeds_id` 输出键的核心；`submit_date` 决定翻页停止条件；`seed_group_code` 关联 Kafka topic 与输出表；`batch_id` 关联输出分区；`ct` 为平台通用字段。

#### 待确认

- `page`/`offset` 是否在所有运行路径（补爬、失败重试、survey）都经过 init mapping 注入；若平台种子在入库/下发时未跑 init mapping，则需要显式种子字段或别名。
- 平台字段别名实际语义（是否把 `seeds` 键重命名为 alias），见待确认事项。

---

### 2【Argos】品类信息种子（seed_id `1925094089264926722`）

#### 当前配置

`ct`（alias 空）、`seed_group_code`（alias 空）。

#### 代码定位与字段依赖

- spider 文件：`spiders/category/info.py`，`class Info(V1)`，`BATCH_ID_ALIAS = 'monthly'`（line 18），`AUTO_TOPIC = True`（line 20）。
- `init` mapping（`spiders/category/info.py:236-244`）：

```python
        init = [
            {
                "engine": "seeds_group",
                ...
                "mapping": {
                    "batch_id": {"default": self.batch_id},
                    "current_level": {"default": 1},
                }
            }
        ]
```

  `batch_id`、`current_level` 由 init mapping 兜底（current_level 从 1 起）；`next_cate_url` 没有 init mapping 默认值，第一层请求的 download 配置以 `https://www.argos.co.uk/browse/home-and-furniture/c:29351/?clickOrigin=...` 静态 URL 发起（line 253），后续层 request 由 `_parse_subcat` 产出的 item 合并 seeds（见下）后通过 `handle_items` → `put_seeds` 递归投放。
- `download` 第二段 URL 模板（`spiders/category/info.py:278`）：

```python
                'url': "https://www.argos.co.uk{next_cate_url}",
```

  注意：这里只保留 `{next_cate_url}` 模板；第一段是静态 URL（line 253）。`next_cate_url` 不是种子表字段（表中只有 `url` 列），而是解析结果 `cat{level}_url`（line 403、419、481、500、532）与 `item2["next_cate_url"]=item2["cat1_url"]`（line 369）合并进 seeds 后递归产生的运行时字段。按 `errors='fill'`，若种子表首层没有 `next_cate_url`，该 URL 会渲染成 `https://www.argos.co.uk`（首页），实际首层走静态 URL 取决于下载配置第 0/1 个配置选择与 `$config`（见下）。因此 `next_cate_url` 属于递归产生的运行时键，不应强行要求种子表出字段（种子表也没有同名列），但需要确认线上 `seeds` 是否有该键为第一层以外的非法空请求；详情见待确认。
- `parse` 第二段 `_parse_subcat`（`spiders/category/info.py:308-321`）：

```python
                "mapping": {
                    "cat1_id": {'default': "{cat1_id}"},
                    'cat1_name': {'default': "{cat1_name}"},
                    "cat2_name": {'default': "{cat2_name}"},
                    'cat2_id': {'default': "{cat2_id}"},
                    "cat3_name": {'default': "{cat3_name}"},
                    'cat3_id': {'default': "{cat3_id}"},
                    "cat4_name": {'default': "{cat4_name}"},
                    'cat4_id': {'default': "{cat4_id}"},
                },
```

  这些是 `mapping` 字段从 seeds 模板回填：`_parse_subcat` 把 `**seeds` 与解析 item 合并（line 457-461），`mapping` 渲染用 `response.request.seeds` 作为 base（`deploy.py:410-415`）。因此 `cat1_id`..`cat4_id/name` 若种子表无值，`mapping` 渲染为 `""`（被 `children_cate_parse` 产出的实际值或空字符串覆盖取决于字段），但这些不是种子表字段（表中只有 `cat3_id`、`cat3_name`、`cat3_pimid`、`cat3_type`、`url`），而是递归解析结果。需要重点关注的是 `current_level` 和 `next_cate_url` 的运行时依赖。
- `_parse_subcat`（`spiders/category/info.py:428-462` 附近，关键行 428-430）：

```python
        seeds = response.request.seeds.copy()
        del seeds["next_cate_url"]
        current_level = seeds.get("current_level")
        ...
        items = self.children_cate_parse(category_info, default_level=current_level)
        new_items = []
        for i in items:
            if i is not None:
                new_items.append({**seeds, **i})
```

  `del seeds["next_cate_url"]`：该键必须存在于 seeds 中，否则 `del` 会 `KeyError`。它由 `handle_items` 递归的 `new_seeds` 或 `children_cate_parse` 产出的 `cat*_url`/`next_cate_url` 合并提供。若某条种子从种子表出来没有 `next_cate_url`（第一层），按 `handle_items` 逻辑不会走 `_parse_subcat` 的 `del` 分支；但若种子表补爬/重放的是中间层，缺 `next_cate_url` 会直接 `KeyError`（代码容错差，见待确认）。另 `current_level = seeds.get("current_level")` 缺省时 `children_cate_parse(default_level=None)` 用 `f"cat{None}_id"` 等错误键名（line 388-395 附近拼接），因此 `current_level` 必须可用（当前靠 init mapping `current_level default 1`）。
- `handle_items`（`spiders/category/info.py:538-556`）：

```python
            if item.get("next_cate_url"):
                ...
                new_seeds = {**a, "current_level": item.get("current_level") + 1}
                ...
                self.put_seeds(seeds=new_seeds)
                continue
            else:
                new_items.append(item)
```

  递归投放的下一层 seeds 继承 `a = item`（含 `seeds` 合并前的 `current_level`、`next_cate_url` 等），关键是 `current_level` + 1 计算的正确性；`item.get("current_level")` 来自 seeds/解析。
- `parse` 第一段 `engine=self.my_parse_get_firstcat`（line 288-298）+ `before_pipline` 的 `scripts.next_step action: "to_task_queue"`，match `"item.get('cat1_url') and item.get('cat1_name')"`：解析出的 item 会被放回任务队列，`item` 中包含 `current_level: 2`（line 367）和 `next_cate_url`（line 369）。
- `pipline`（`spiders/category/info.py:325-333`）：

```python
                'engine': 'eskafka',
                'kafka': self.kafka,
                'row_keys': ['batch_id', 'cat1_id', 'cat2_id', 'cat4_id', 'cat3_name', 'cat3_url', 'cat3_id',
                             'cat3_pimid'],
                'topic': "es_" + self.Index.category_info,
```

  `row_keys` 里 `batch_id`、`cat3_id`、`cat3_name`、`cat3_pimid` 等来自解析结果；`batch_id` 在 `mapping` 中由 `self.batch_id` 生成（见下），不依赖种子 `batch_id`。
- `_parse_subcat` mapping 完成后与 `children_cate_parse` 产出的 `cat{level}_*` 合并：`{**seeds, **i}` 中 `i` 覆盖同名字段（line 460）；`cat3_id`、`cat3_name`、`cat3_pimid`、`cat3_type` 的最终值取决于 `i` 中解析值，不依赖种子表提供；但 `mapping` 渲染会用 seeds 填充缺省值（errors='fill'），如果种子表不含 `cat3_*`，渲染结果是空字符串，`{**seeds, **i}` 里解析值 `i` 优先，所以不影响最终业务值。
- `request_success`（`spiders/category/info.py:23-27`）：仅回退检查 URL，不读 seeds 字段。
- `__main__`（`spiders/category/info.py:571-578`）：

```python
        survey={"$queue_id": "1925094089264926722", "batch_id": "2025-11-30", "ct": 1, "current_level": 1, "seed_group_code": "1925094089264926722"},
```

  这是 `survey` 样例，说明该分组种子实际键集含 `$queue_id`、`batch_id`、`ct`、`current_level`、`seed_group_code`；`current_level`/`batch_id` 由 init mapping 默认值兜底（`current_level=1`、`batch_id=self.batch_id`），`ct` 和 `seed_group_code` 是种子表/平台字段。样例中没有 `next_cate_url`，对应首层走静态 URL。

#### 建议完整字段列表

| fieldName | fieldAliasName | 动作 | 依据 |
| --- | --- | --- | --- |
| `ct` | 空 | 保留 | 当前已配置（brief）；种子表存在 `ct`；平台同类分组通用字段。代码未直接读 `ct`。 |
| `seed_group_code` | 空 | 保留 | 当前已配置；`AUTO_TOPIC=True`（line 20）+ 框架 `storage.py:193-194` 拼 topic 需要；`__main__` survey 样例含 `seed_group_code`（line 576）；`$queue_id` 也可兜底，但保留更稳。 |
| `batch_id` | 空 | 新增（可保留运行时兜底，但建议配置） | `init.mapping` 有 `"batch_id": {"default": self.batch_id}`（line 241），`pipline row_keys` 含 `batch_id`（line 330）；种子表存在 `batch_id`。若不配置，运行时 init mapping/`put_batch_id` 兜底（见框架依据）；配置后与种子表分区字段一致，避免补爬/排查时 `request.seeds["batch_id"]` 缺键。 |
| `current_level` | 空 | 待确认（不放表字段；依赖 init mapping 默认） | `current_level` 不是种子表字段；`init.mapping` 已 `{"default": 1}`（line 242），`_parse_subcat` 读 `seeds.get("current_level")`（line 430）。若平台字段配置必须显式列出递归键可另按常量别名模式确认，但当前不建议强行配表外字段。 |
| `next_cate_url` | 空 | 待确认（不放表字段） | `_parse_subcat` `del seeds["next_cate_url"]`（line 429）与 `download` URL 模板（line 278）；该键是解析/递归产物（line 369、403、419），种子表无此列。首层由静态 URL（line 253）与 `handle_items` 递归流程生成；是否需要在种子字段配置中显式引入需按平台与运行路径确认。 |

**不建议移除**当前 `ct`、`seed_group_code`；也不建议把 `cat1_id`/`cat2_name`/`cat4_*` 等 `mapping` 模板键从种子表强行配置（表中无此列，均为递归解析产生的业务字段）。

#### 可直接用于 `batchEditSeedField` 的 fields JSON 数组

```json
[
  { "fieldName": "ct", "fieldAliasName": "" },
  { "fieldName": "seed_group_code", "fieldAliasName": "" },
  { "fieldName": "batch_id", "fieldAliasName": "" }
]
```

> `current_level`、`next_cate_url` 为运行时/递归字段，不在种子表，暂不写入 `fields`；若确认线上种子缺少 `next_cate_url` 导致递归层报错，应优先改爬虫（给默认值或兜底）而不是硬配表外字段。

#### 修改原因小结

补 `batch_id` 与业务输出对齐；`ct`、`seed_group_code` 继续保留；`current_level`/`next_cate_url` 是种子里级运行时字段，依赖 init mapping 与递归 `put_seeds`，不应误当种子表列。

#### 待确认

- `_parse_subcat` 的 `del seeds["next_cate_url"]`：若补爬种子（如从输出表或队列重放）没有该键，会 `KeyError`；需要确认平台/队列在补爬时是否补齐该键。
- `current_level` 在递归和补爬路径是否始终有值（init mapping 只在 init 时给默认值，补爬种子的来源需确认）。

---

### 3【Argos】品类列表页种子（seed_id `1925064703525638145`）

#### 当前配置

`[]`（空）。

#### 代码定位与字段依赖

- spider 文件：`spiders/category/list.py`，`class List(V1)`，`BATCH_ID_ALIAS = 'weekly'`（line 15），`AUTO_TOPIC = True`（line 17）。注：同文件还有 `class ListNew(V1)`（line 273 起），但平台在线该 seed_id 是 `List` 类（brief 与 `__main__` 中 `List(` 区块、`survey` 含 `$queue_id 1925064703525638145`）；`List` 为主。
- `init` mapping（`spiders/category/list.py:53-62`）：

```python
                "mapping": {
                    'page': {'default': 1},
                    "batch_id": {"factory": lambda x: self.batch_id},
                }
```

  `page` 默认 1、`batch_id` 用 factory 生成；种子表无 `page` 列。`page` 由 init mapping 注入；种子表有 `batch_id`。
- `events.before_request` 的 `give_seeds`（`spiders/category/list.py:22-27`）：

```python
    def give_seeds(self, request: lego.Request):
        if "[" in request.seeds.get("cat3_pimid"):
            logger.error(f"种子错误{request.seeds}")
            return True
        request.url = self.get_url(category_id=request.seeds['cat3_id'], pimid=request.seeds['cat3_pimid'],
                                   page=request.seeds['page'])
```

  直接下标读 `seeds['cat3_id']`、`seeds['cat3_pimid']`、`seeds['page']`，缺任一为 `KeyError`（注意 `get("cat3_pimid")` 若缺失会 `None`，`"[" in None` 抛 `TypeError`）。`cat3_id`、`cat3_pimid` 是种子表字段，必须配置；`page` 非种子表字段，由 init mapping 兜底 1，但仍是关键键。
- `get_url`（`spiders/category/list.py:38-47`）：

```python
    def get_url(self, category_id, pimid, page):
        query_params = {
            "filter[category]": str(pimid),
            "page": page,
            "templateType": "Default"
        }
        encoded_query_params = quote(json.dumps(query_params))
        new_url = f"https://www.argos.co.uk/finder-api/product;categoryId={category_id};isBrowse=true;isNewInCategory=false;queryParams={encoded_query_params}?returnMeta=true"
        return new_url
```

  URL 由 `cat3_id`、`cat3_pimid`、`page` 拼成。
- `parse.mapping`（`spiders/category/list.py:121-130`）：

```python
                "mapping": {
                    "cat3_pimid": {"default": '{cat3_pimid}'},
                    "cat3_type": {"default": '{cat3_type}'},
                    'cat3_id': {"default": '{cat3_id}'},
                    'cat3_name': {"default": '{cat3_name}'},
                    "seed_group_code": {"default": "{seed_group_code}"},
                    "batch_id": {"default": self.batch_id},
                }
```

  `cat3_pimid`、`cat3_type`、`cat3_id`、`cat3_name`、`seed_group_code` 均由 seeds 模板渲染，缺字段按 `errors='fill'` → 空字符串。`cat3_*` 在响应 `rules` 中也会解析出（line 94-119：`cat3_pimid` 来自 `pimId`，`sku` 属性等），但 `mapping` 用于给解析 items 统一赋值并做输出；若种子表缺 `cat3_pimid`/`cat3_type`/`cat3_id`/`cat3_name`，对应输出字段会被 seeds 空字符串覆盖（与解析值冲突时 mapping 覆盖解析结果的优先级需按引擎实现确认，见待确认），风险较高。这四个是种子表字段，建议全配。
- `parse.rules`（`spiders/category/list.py:94-119`）：`cat3_pimid` 由响应 `data.response.meta.appliedFilters.$0.pimId` 提取；`sku_id`、`sku_name` 等在 `attributes`；`mapping` 里的 `cat3_pimid`/`cat3_id`/`cat3_name` 是 seeds 回填值。业务输出 `row_keys`（line 137）：

```python
                'row_keys': ['batch_id', 'sku_id', 'cat3_id', 'cat3_pimid'],
```

  `cat3_id`/`cat3_pimid` 既用于请求也用于输出主键，必须配置。
- `record_qc`（`spiders/category/list.py:211-252`）：`seed.get("page")`（line 234）、`seed.get("cat3_id")`（line 237/238）、`seed.get("cat3_pimid")`（line 237/239）、`response.request.seeds.get("seed_group_code")`（line 247）、`json.dumps(seed)`（line 245 附近）。QC 日志 `seed_id` 拼 `cat3_id|cat3_pimid`；`comment` 字段 `seed.get("comment")` 在种子表无此列（仅 QC 日志可缺省 None）。
- `after_pipline` `scripts.turn_page`（`spiders/category/list.py:180-190`）：

```python
                    "func": lego.scripts.turn_page,
                    "kwargs": {
                        "match": [
                            "response.get('data.response.meta.currentPage') < response.get('data.response.meta.totalPages')"
                        ],
                        "action": "yield",
                        "success": True
                    }
```

  `turn_page` 默认 `__key__="page"`，会生成 `__next__ = {**seeds, "page": page+1}` 并 `yield spider.make_request(seeds=__next__)`；`page` 必须能在种子中自增（缺失时 `seeds.get('page',0)` +1 会从 0->1，第一页语义会错；init mapping 已默认 1）。种子表无 `page` 列，故 `page` 属运行时字段，建议保持 init mapping 兜底，不要求种子表提供。
- `__main__` 中 `List(` 的注释 survey（`spiders/category/list.py:528-548`）显示该分组种子实际形如：

```python
        {'$queue_id': '1925064703525638145', 'batch_id': '2025-09-07', 'cat3_id': '1012020',
         'cat3_name': 'Xbox digital downloads', 'cat3_pimid': '1012068,37328829,50002881,50002768', 'ct': 1,
         'gen_uuid': 'e94c73dafb553492a12b1af7b3543af8', 'page': 1, 'priority': 1,
         'seed_group_code': '1925064703525638145'},
```

  提供了 `$queue_id`、`batch_id`、`cat3_id`、`cat3_name`、`cat3_pimid`、`ct`、`gen_uuid`、`page`、`priority`、`seed_group_code`；其中 `cat3_type` 在注释样例里未出现，但 `parse.mapping` 需要 `cat3_type`（line 125），且种子表有 `cat3_type` 列、brief 其他分组（如 Mercado 的 site/seed 类）也常见该模式，建议配置。`url`、`cat3_*` 以外的表字段在 `List` 中未见直接引用（`gen_uuid`/`host_ip`/`modify_at` 未读）。
- `AUTO_TOPIC=True`（line 17）与 `record_qc` 的 `seed_group_code`（line 247）说明 `seed_group_code` 是 Kafka topic 路由与 QC 日志必需；`init` 注入 `$queue_id` 可兜底，但 `record_qc` 是 `response.request.seeds.get("seed_group_code")` 直接取 `seed_group_code`，若只靠 `$queue_id` 该值会为 None（见框架 `storage.py:258-270` 用的是 `seed_group_code` or `target_seed_group_code`，不读 `$queue_id` 做静态兜底；`get_topic` 传入的是 `record_list[0].get(...)`，不是 `$queue_id`）——因此该分组**必须显式配置 `seed_group_code`**，否则 QC 日志 `seed_group_code` 为空、AUTO_TOPIC 路由受影响。
- `ListNew`（同文件 line 258-590）的 `download` URL 模板（line 323：`'https://www.argos.co.uk{url}opt/page:{page}/'`）与 `parse.mapping`（line 389-394）也会读 `{url}`、`{page}`、`cat3_pimid`、`cat3_type`、`cat3_id`、`cat3_name`、`seed_group_code`、`batch_id`；若线上该分组将来切到 `ListNew`，则种子表 `url` 列会变成必需。当前在线该 seed_id 走 `List`（无 `{url}` 模板）。

#### 建议完整字段列表

| fieldName | fieldAliasName | 动作 | 依据 |
| --- | --- | --- | --- |
| `ct` | 空 | 新增 | 平台通用字段，seed 样例含 `ct`（line 528+）；种子表有 `ct`。 |
| `seed_group_code` | 空 | 新增 | `parse.mapping` line 128 `{seed_group_code}`；`record_qc` line 247 `seeds.get("seed_group_code")`；`AUTO_TOPIC=True`（line 17）+ 框架 `storage.py:193-194`。仅靠 `$queue_id` 不够（见上述框架依据）。 |
| `batch_id` | 空 | 新增 | `init.mapping` line 59 factory、`parse.mapping` line 129、`row_keys` line 137 含 `batch_id`；种子表有 `batch_id`。 |
| `cat3_id` | 空 | 新增 | `give_seeds` line 26 直接下标 `seeds['cat3_id']`；`get_url`（line 45 参数 category_id）；`parse.mapping` line 126；`row_keys` line 137。缺则 `KeyError`。 |
| `cat3_pimid` | 空 | 新增 | `give_seeds` line 23/26/27；`get_url`（line 45）；`parse.mapping` line 124；`row_keys` line 137。缺则 `KeyError`/`TypeError`。 |
| `cat3_type` | 空 | 新增 | `parse.mapping` line 125 `{cat3_type}`；种子表有 `cat3_type`；样例未列出但代码模板明确需要，缺则输出 `cat3_type` 为空字符串。 |
| `cat3_name` | 空 | 新增 | `parse.mapping` line 127 `{cat3_name}`；种子表有 `cat3_name`；缺则输出 `cat3_name` 为空字符串。 |
| `page` | 待确认（不放表字段；依赖 init mapping 默认 1 或常量别名模式） | `give_seeds` line 27 直接下标 `seeds['page']`；init mapping line 58 `{'default': 1}` 兜底；`after_pipline` `turn_page` 默认 `__key__="page"` 自增（`scripts.py:371-374`）。种子表无 `page` 列；平台已有 `fieldName=1, alias=page` 常量别名模式（见同批 fnac 配置与流程文档），是否需写入按待确认。 |

**不建议移除**任何字段（当前为空）。

#### 可直接用于 `batchEditSeedField` 的 fields JSON 数组

```json
[
  { "fieldName": "ct", "fieldAliasName": "" },
  { "fieldName": "seed_group_code", "fieldAliasName": "" },
  { "fieldName": "batch_id", "fieldAliasName": "" },
  { "fieldName": "cat3_id", "fieldAliasName": "" },
  { "fieldName": "cat3_pimid", "fieldAliasName": "" },
  { "fieldName": "cat3_type", "fieldAliasName": "" },
  { "fieldName": "cat3_name", "fieldAliasName": "" }
]
```

> `page` 若线上排查发现 init mapping 未生效（例如补爬种子未走 seeds_group init），再按常量别名模式确认；不要在没有确认别名语义时把 `page` 塞给表外字段。

#### 修改原因小结

`cat3_id`/`cat3_pimid`/`cat3_type`/`cat3_name` 是请求 URL 构造、结果 mapping 与输出主键的必需字段；`seed_group_code` 影响 QC 日志与 AUTO_TOPIC 路由；`batch_id` 与输出分区对齐；`ct` 平台通用；`page` 走 init mapping 默认值。

#### 待确认

- 该分组线上到底跑 `List` 还是 `ListNew`（同文件两个类：`List` 在 line 14，`ListNew` 在 line 258；`__main__` 中 `List(` 在 line 512 被注释、`ListNew(` 在 line 540 处于激活状态）；若跑 `ListNew`，需额外配置种子表 `url` 列（模板 `{url}`，line 323）。
- `parse.mapping` 与 `rules` 同名字段（`cat3_pimid` 等）的覆盖顺序：需要确认 mapping 是否会把解析出的值覆盖成空串（若种子缺字段）。建议直接配齐 `cat3_*` 消除风险。

## 待确认事项

1. **平台字段别名实际语义未验证**：文档 `acquisition/国内采集平台种子分组字段配置流程.md` 与 `海外采集平台种子分组字段配置流程.md` 只实测过「别名与字段同名」的保存；别名与字段名不同（如 `fieldName<某表字段>, alias=page`）时，下发 seeds 的键名是否取 alias、是否还能保留原字段名，尚未抓包/回读确认。同理，本方案对 `fieldName` 表的字段别名一律保持 `""`（与线上现有 `ct`、`seed_group_code` 配置形态一致），没有擅自把表外运行时字段（`page`、`offset`、`current_level`、`next_cate_url`）硬配成别名。
2. **`page`/`offset`/`current_level`/`next_cate_url` 是否需要平台字段配置显式提供**：三处 spider 分别用 init mapping 默认值（`comment.py:159-162`、`info.py:240-243`、`list.py:57-60`）或递归 `put_seeds` 产生这些运行时键，种子表无对应列。若种子分组下发未执行 init mapping（例如补爬、Kafka 重投或旧队列种子），这些字段可能缺失；需要平台侧确认下发 seeds 是否稳定带这些键，或按线上排查结果决定是否改爬虫加 `setdefault`。
3. **`batch_id` 是否需要在字段配置里显式列出**：框架 `depends/templates/v1.py:259-268` 的 `put_batch_id`（before_put_seeds/before_save_status）会在运行时 `setdefault("batch_id", self.batch_id)` 兜底，`lego/core/spider/air.py:2645` 也有兜底；但各 spider 的 `mapping` 多直接用 `self.batch_id`（如 `list.py:129`、`info.py:241`）。本方案建议在三个分组都显式配置 `batch_id`（种子表存在该列）以保证 `request.seeds["batch_id"]` 可用；若平台要求只配置「必须从种子取」的字段，可按平台规范只保留 `cat3_*`/`sku_id`/`submit_date`，把 `batch_id` 交给运行时兜底。
4. **`seed_group_code` 与 `$queue_id`**：框架 `depends/packages/make_seeds.py:1445` 给每条种子注入 `$queue_id`；多处日志用 `seeds.get("seed_group_code") or seeds.get("$queue_id")` 兜底，但 `spiders/category/list.py:247` 和 `spiders/comment.py:111` 是直接 `response.request.seeds.get("seed_group_code")`，没有 `$queue_id` 兜底；`storage.py:193-194` 拼 AUTO_TOPIC 时取种子 `seed_group_code`（不取 `$queue_id`）。因此本方案坚持在三个分组都配置 `seed_group_code`（种子表也有该列）。若平台字段分发行为证实 alias 空时字段以「字段名」写入 seeds，则 `seed_group_code` 字段落地后这些直取路径才能拿到值；建议上线后回读/看一条运行日志确认。
5. **按字段配置提交/覆盖行为**：`国内采集平台种子分组字段配置流程.md` 记录 `batchEditSeedField` 对单分组空配置新增有效、对已有 7 字段修改别名有效，但「全量覆盖还是增量合并」「多分组批量保存」「字段顺序」「非空别名」未全部验证。本方案给出的 `fields` 数组为每分组建议的**完整列表**（按流程文档当作全量覆盖口径构造），提交前仍应按现有流程先 `getSeedFields` 回读当前值后再提交，提交后回读确认；不要一次性批量把三个分组当同一 `seedFieldDTO` 提交（各分组 `seed_id`/`seed_name`/`frequency`/`tableName` 不同，`batchEditSeedField` 的 `seedGroupCodes` 批量语义未实测）。
6. **`cat3_type`/`cat3_name` 在 `category_list` 的实际语义**：`cat3_type` 只在 `parse.mapping` 出现（`list.py:125`），种子表有该列但 `__main__` 注释样例未给出取值；需要确认平台种子表对应列有数据，否则配置后仍为空串（不配也一样空串，配了不影响已有值）。
7. **同文件 `List` vs `ListNew` 哪个在线运行**：`spiders/category/list.py` 同时存在 `List`（`__main__` 中 `List(` 调用已注释）与 `ListNew`（`__main__` 中 `ListNew(` 调用激活）；本方案按该 seed_id 对应 `List`（`give_seeds`/`get_url`/`parse.mapping`）分析，如果线上实际加载的是 `ListNew`，则需要额外配置种子表 `url` 列（`ListNew` 的 URL 模板 `{url}` 在 line 323）并重新核对 `page` 行为。

## 来源与相关记录

- 分析依据：`D:/projects/ai_daily/.tmp_seed_field_plan/briefs/Argos.json`（3 个种子分组、当前字段配置、种子表字段）。
- 代码依据：`D:/projects/argos/spiders/comment.py`、`spiders/category/info.py`、`spiders/category/list.py`、`templates/v1.py`；框架 `D:/envs/lego_312/Lib/site-packages/lego/core/spider/deploy.py`、`packages/make_request.py`、`utils/universal.py`、`packages/scripts.py`、`core/spider/air.py`、`libs/network/request.py`；`D:/envs/lego_312/Lib/site-packages/depends/packages/make_seeds.py`、`packages/storage.py`、`packages/public.py`、`templates/v1.py`。
- 平台字段配置流程参考：`acquisition/国内采集平台种子分组字段配置流程.md`。
- 本次未调用平台接口、未查询数据库、未修改爬虫代码、未提交 git。
