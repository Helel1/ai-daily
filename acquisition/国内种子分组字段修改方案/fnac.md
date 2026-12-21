# fnac 国内采集平台种子分组字段修改方案

最后核验：2026-12-16（基于本地工作区代码静态分析；未修改平台配置、未写数据库、未改爬虫代码、未提交 git）

## 最终执行规则（2026-12-16 修订，覆盖下文旧建议）

1. **已经配置了的种子分组不再改动**：`acq_seed_field` 非空的分组保持现状，不新增、不删除、不改别名。
2. **待命种子池不配置 `batch_id`**：`standby_seed=1` 的分组不在平台字段配置里加 `batch_id`，统一放到代码中处理。

| 种子分组 | seedId | standby_seed | 当前配置 | 最终动作 |
| --- | --- | --- | --- | --- |
| 【Fnac】品类信息周度爬取 | `1934494531954610177` | 1 | 已配置 3 个字段 | **不修改** |
| 【Fnac】品类列表页周度遍历 | `1934494659062124545` | 0 | 已配置 4 个字段 | **不修改** |
| 【Fnac】评论详情模块周度遍历 | `2004447119926743042` | 0 | 已配置 4 个字段（本次补齐） | **已配置，后续不修改**；`page` 非种子表列，仍待确认 |

> 下文旧方案中“分组 2 新增 `batch_id`”等建议已废止，以本表为准。

## 结论

3 个在线种子分组**代码依赖都很轻**，没有 `parse.mapping` 模板，也没有硬性种子字段缺口：

| 种子分组 | seedId | seed_code | 调度 flag | 当前字段数 | 建议字段数 | 变更量 | 硬缺口 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 【fnac】品类信息 / 【Fnac】品类信息周度爬取 | `1934494531954610177` | `Fnac_weekly` | 1（定时启动） | 3 | 3 | **无** | 无（`download` 无种子依赖） |
| 【fnac】品类遍历 / 【Fnac】品类列表页周度遍历 | `1934494659062124545` | `Fnac_Weekly` | 0（种子就绪后启动） | 4 | 4 | 已配置，**不修改** | 无 |
| 【fnac】评论列表 / 【Fnac】评论详情模块周度遍历 | `2004447119926743042` | `Fnac_weekly` | 0（种子就绪后启动） | 0（空） | 5 | 新增 5 | 无 |

要点：

- **分组 1 当前 3 个字段已够用**：`download` 是硬编码的 Fnac 首页、无 `{field}` 模板、无 `parse`、无 events 读 seeds；`0/$config` 与 `ct` 属平台既有常量别名/通用列，保持即可。
- **分组 2**：`download.json` 有 `'{cat3_id}'`（`category_traver.py:93`）和 `'{page}'`（`category_traver.py:102,117`）两处模板，当前配置 `cat3_id` + `1→page` 已覆盖；按“已配置分组不修改”规则，保持现状，不再新增 `batch_id`。
- **分组 3 是空配置，是唯一真正的隐患**：`download.url` 有 `{sku_id}`（`sku_detail.py:334`），而且 `parse` 产出的每条评论都会带 `seed_group_code`（`sku_detail.py:566`）和 `page`（`sku_detail.py:561`），若这两个字段不在下发种子里就会写进结果表空值。**建议补齐 5 个字段**。
- 3 个分组都**没有** `parse.mapping`，因此 `deploy.py:410-415` 的“mapping 用 seeds 渲染、缺字段变空串”这条风险在本项目为 **0 处**。
- 不需要 `$queue_id`（`from_seeds_group` 自己注入，`make_seeds.py:1444-1445`）；不需要 `gen_uuid`/`host_ip`/`modify_at`/`cat1_name`/`cat2_name`/`cat3_name`/`sku_id`/`panel_type`/`last_comment_time`。

---

## 仓库核对

| 项目 | 值 |
| --- | --- |
| 本地仓库 | `D:/projects/fnac` |
| 本地 origin | `https://1.14.197.109/webscraping/ecommerce/fnac.git` |
| 平台 git_url | `https://10.0.0.184/webscraping/ecommerce/fnac.git` |
| remote 核对结论 | **仅主机不同（`1.14.197.109` vs `10.0.0.184`）、仓库路径一致**（`/webscraping/ecommerce/fnac.git`），判为同一仓库的不同访问入口，不构成阻塞 |
| 分支 | `master`，跟踪 `origin/master`，`git branch -vv` 无 ahead/behind 标记 |
| HEAD | `160be6d` `chore(category_info): 启用自动 topic 并更新 Fnac 类目采集批次` |
| working tree | 有未提交修改，暂存区为空（`git status --porcelain` 无 `A/M` 暂存项，改动都是工作区 `M`） |

未提交修改（分析一律以当前工作区为准）：

| 文件 | 状态 | 与本方案的关系 |
| --- | --- | --- |
| `spiders/comment.py` | `M`，+38 行 | 重构 `parse`（LD+JSON 兜底、`seed.get('sku')` 日志名、`page` 提取到局部变量、`comment_id/comment_source` 越界保护）；**未改动任何字段依赖**：`page`（`comment.py:273`）、`sku`（`comment.py:295`）、`seed_group_code`（`comment.py:42,309`）沿用原读取口径 |
| `spiders/sku_detail.py` | `M`，4 行 | 无字段依赖变化（`Comment` 的 `download`/`parse`/`$config` 均未动） |
| `monitor/cate_monitor.py` | `M`，1 行 | 仅文案/单行差异，不涉及字段 |
| `spiders/1.html` | `M`，大量删除 | 调试抓包 HTML，与种子字段无关（`category_info.assemble_seeds` 注释掉、无引用链） |
| `utils/clash_proxy_switcher.py`、`utils/datadome_get.py` | `M`，1 行级 | 代理/cookie 工具，与种子字段无关 |
| `.agents/`、`.claude/`、`.vscode/`、`logs/`、`spiders/Worker-1..9/`、`tests/`、`utils/*` 等 | 未跟踪 | 与种子字段无关 |

`spiders/comment.py` 未提交改动关键片段（`parse` 重写，字段口径不变）：

```diff
     def parse(self, response: Response):
         seed = response.request.seeds
+        page = seed.get('page', 1)
         res = re.findall('data-automation-id="seo-structured-data">(.*?)</script>', response.text, re.S)
+        if not res:
+            return False
         ...
-            logger.info(f"{seed.get('sku_id')} 该商品没有评论 ")
+            logger.info(f"{seed.get('sku')} 该商品没有评论")
+            del T["url"]
+            return True
-                "page": seed.get("page", 1),
+                "page": page,
```

### 种子表列（`webscraping_seed.ecommerce_fnac_base_seed_fdc`，14 列，来自 `briefs/fnac.json`）

```text
batch_id, gen_uuid, seed_group_code, cat1_name, cat2_name, cat3_name,
cat3_id, host_ip, modify_at, ct, sku, sku_id, panel_type, last_comment_time
```

**没有** `page`、**没有** `$config`/`0`、**没有** `1`、**没有** `has_spilt`、**没有** `total_page`、**没有** `$queue_id`。后续“是否在表内”的标注都以这一行为准。

### 三个分组共用的框架级依赖

| 依赖 | 位置 | 说明 |
| --- | --- | --- |
| `AUTO_TOPIC=True` → 需要 `seed_group_code` | `spiders/category_info.py:21`、`spiders/category_traver.py:37`、`spiders/sku_detail.py:280`；`depends/packages/storage.py:193-194` | topic 拼 `es_webscraping_sgc_{seed_group_code}_{env}`；缺 `seed_group_code` 会变 `es_webscraping_sgc_None_prod` |
| `add_seed_group_code_2_items` 给 items 打 `seed_group_code` | `depends/packages/public.py:230-231` | 从 `items.request['seed_group_code']` 取值 |
| `$queue_id` 由框架注入，**不需要平台字段配置** | `depends/packages/make_seeds.py:1444-1445` `mapping['$queue_id'] = {"default": seeds_queue.queue_id}` | `seeds_group` 引擎不会把 `seed_group_code` 自动塞进 seeds，只塞 `$queue_id` |
| `batch_id` 框架兜底 | `depends/templates/v1.py:470-478` `put_batch_id`（挂 `before_put_seeds`/`before_save_status`）；`lego/core/spider/air.py:2645` `seeds.setdefault('batch_id', ...)`；`depends/packages/make_seeds.py:1384` `init_kwargs.setdefault('batch_id', batch_id)` | 所以 `batch_id` 即便不配字段也能拿到值，配字段只是把它固化进队列种子 |
| `$config` 选配置段 | `lego/core/spider/deploy.py:220`（`make_request` 用 `seeds.get("$config", 0)`）、`lego/core/spider/deploy.py:295`（`parse` 用 `response.request["$config", 0]`） | 3 个 spider 的 `download`/`parse` 都是**单元素列表**，索引越界时 `config[index % len(config)]` 恒取第 0 项，`$config` 不影响行为 |
| 模板渲染缺字段行为 | `lego/packages/make_request.py:18-24` `config2request` → `render_template(..., errors='fill', null="convert")`；`lego/utils/universal.py:191-230` | `errors='fill'` 时缺字段 `base.setdefault(name, "")`（空串），`{field}` 不会抛异常，只会渲染成空串 |
| `init.mapping` 默认值 | `depends/packages/make_seeds.py:1443-1445`；若用 `from_kafka`/`from_doris` 则走 `lego/packages/make_seeds.py:484` `row.modify(mapping=...)` | 本项目 3 个分组都是 `init.engine=seeds_group`，**没有** `init.mapping` 给 `page` 兜底（对比 `sku_detail.py:341-348` 的 `Comment` 有 `mapping: {'page': {'default': 1}}`，但那是 `Comment` 的 `init` 配置，`seeds_group` 引擎下不生效） |

---

## 范围汇总表

| # | 种子分组 / seedId | seed_code | 调度 | spider 代码 | 当前字段 | 建议字段 | 变更 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 【fnac】品类信息 / 【Fnac】品类信息周度爬取 `1934494531954610177` | `Fnac_weekly` | 1（定时启动） | `spiders/category_info.py` `Info` | `0→$config`, `ct`, `seed_group_code` | 同当前 3 个 | 无 |
| 2 | 【fnac】品类遍历 / 【Fnac】品类列表页周度遍历 `1934494659062124545` | `Fnac_Weekly` | 0（种子就绪后启动） | `spiders/category_traver.py` `Info` | `cat3_id`, `ct`, `seed_group_code`, `1→page` | `cat3_id`, `ct`, `seed_group_code`, `1→page`, `batch_id` | 新增 1 |
| 3 | 【fnac】评论列表 / 【Fnac】评论详情模块周度遍历 `2004447119926743042` | `Fnac_weekly` | 0（种子就绪后启动） | `spiders/sku_detail.py` `Comment` | （空数组） | `sku`, `page`, `seed_group_code`, `ct`, `batch_id` | 新增 5 |

> `spiders/sku_detail.py` 的 `Detail` 类（已下线，`docs/fnac_OPS.md:140` 确认永久停用）走 `init.engine=doris`，不参与本方案。
> `monitor/cate_monitor.py` 无种子分组关联，不参与本方案。

---

## 1. 【fnac】品类信息 / 【Fnac】品类信息周度爬取 `1934494531954610177`

spider：`spiders/category_info.py` 的 `Info` 类（`category_info.py:16-21`：`BATCH_ID_ALIAS = "daily"`、`AUTO_TOPIC = True`）。

### 当前平台配置

```json
[
  {"fieldName": "0", "fieldAliasName": "$config"},
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": "seed_group_code"}
]
```

### 代码依赖定位

| 种子字段 / 概念 | 代码位置 | 关键片段 | 是否已配置 |
| --- | --- | --- | --- |
| `$config` | `category_info.py:60` `"init": {"engine": "seeds_group"}`；`deploy.py:220` `index=seeds.get("$config", 0)` | 只有 1 套 `download`（`category_info.py:65-96`）与 0 套 `parse`，索引恒取第 0 项 | 有（`0→$config`） |
| `ct` | 全文件无读取 | 平台通用 bigint 时间列（`storage.py:240` `row.pop("ct", None)` 会用 `$upsert.ct` 覆盖） | 有 |
| `seed_group_code` | `category_info.py:21` `AUTO_TOPIC = True`；`storage.py:193-194` | `es_webscraping_sgc_{seed_group_code}_{env}` | 有（别名也是 `seed_group_code`） |
| `batch_id` | `category_info.py:196-197` `self.redis.setnx(f"fanc_category_info_finished_{self.batch_id}", ...)` | 用 `self.batch_id`（spider 属性），**不读 seeds**；`pipline` 的 `row_keys: ['batch_id', 'cat3_id']`（`category_info.py:88`）用于输出表行，不是种子字段 | 未配，**不建议加** |
| `cat3_id` | `category_info.py:88` `row_keys` | 输出表字段（业务产出），**不是种子字段** | 未配，**不建议加** |

**逐项排查结果**：

- `download`（`category_info.py:65-96`）：只有一条 `{"url": "https://www.fnac.com/", "method": "get", "headers": {...}, "pass_code": [403]}`（`category_info.py:66-96`）。`url` 是字面量、`headers` 全字面量，**无 `params`/`body`/`json`/`fmt`/`eval::`/`int::`/`$config` 索引/`factory`/`match`/`__pre_scripts__`/`__post_scripts__`**，**零 `{field}` 模板**。
- `parse`（`category_info.py:143-165`）：是 `def parse(self, response)` 直接返回 `items`（`get_items`/`parse_category`），**不配置 `parse` 段** → 不走 `deploy.py:410-415` 的 mapping 渲染，**无 mapping 渲染缺口**。
- `events`（`category_info.py:47-62`）：只有 `after_request`→`self._is_success`（`category_info.py:227-232`，只看 `response.status_code`，不读 seeds）；`before_put_seeds` 的 `self.assemble_seeds`（`category_info.py:234-250`，读 `1.html` 本地文件、也没实际 `return`/`yield`）与 `before_request` 的 `self.set_download` 均**已注释**。
- Python 直读：`category_info.py` 全文 grep `seeds` 无命中（唯一 `seed_group_code` 命中在 `__main__` 测试参数 `category_info.py:257`，不是运行时读 seeds）。
- `monitor/cate_monitor.py:11-93` `monitor_tool`：读 Doris 结果表 `webscraping_ecommerce_fnac_category_info_weekly` + Redis `fanc_category_info_finished_*`，**不读种子字段**。
- 继承/共享：`templates/v1.py` 的 `SpiderV1` 继承链不读任何种子字段；`get_val`/`rand_go_jar` 与 seeds 无关。

### 建议字段 JSON 数组（可直接用于 `batchEditSeedField` 的 `fields`）

```json
[
  {"fieldName": "0", "fieldAliasName": "$config"},
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": "seed_group_code"}
]
```

### 逐项动作

| fieldName | fieldAliasName | 动作 | 原因与依据 |
| --- | --- | --- | --- |
| `0` | `$config` | **保留** | 常量别名模式（现有平台用法，`fieldName` 不是表列名）；`deploy.py:220,295` 用 `seeds.get("$config", 0)` 选配置段。本 spider 只有 1 套配置，`$config` 实际不影响行为，但删掉无收益、且可能影响平台侧下发逻辑，故保持。合法性需按待确认 2 验证 |
| `ct` | `""` | 保留 | 表列存在；平台通用时间列（`storage.py:240` 会 pop 掉并以 `$upsert.ct` 覆盖），spider 不读，保持现状 |
| `seed_group_code` | `seed_group_code` | 保留 | `AUTO_TOPIC = True`（`category_info.py:21`）+ `storage.py:193-194` 拼 topic 需要；当前别名与字段同名，**无重复、无需改** |

### 已核对但**不加**的字段

`batch_id`（上面表已说明：只用于 `self.batch_id` 的 Redis key 与输出 `row_keys`，不由种子提供；`put_batch_id` 已兜底）；`gen_uuid`、`host_ip`、`modify_at`（平台维护列）；`cat1_name`/`cat2_name`/`cat3_name`/`cat3_id`（本分组是**产出**这些字段，`get_items`/`parse_category` 构造，不是读种子）；`sku`/`sku_id`/`panel_type`/`last_comment_time`（其他分组用）。

---

## 2. 【fnac】品类遍历 / 【Fnac】品类列表页周度遍历 `1934494659062124545`

spider：`spiders/category_traver.py` 的 `Info` 类（`category_traver.py:32-37`：`BATCH_ID_ALIAS = "daily"`、`AUTO_TOPIC = True`）。

### 当前平台配置

```json
[
  {"fieldName": "cat3_id", "fieldAliasName": ""},
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "1", "fieldAliasName": "page"}
]
```

### 代码依赖定位

| 种子字段 / 概念 | 代码位置 | 关键片段 | 是否已配置 | 是否表内列 |
| --- | --- | --- | --- | --- |
| `cat3_id` | `category_traver.py:93` | `json.data.environment.query.id = '{cat3_id}'`（download json 模板） | 有 | 是 |
| `cat3_id` | `category_traver.py:172` | `cat3_id = response.request.seeds.get("cat3_id", '')`（parse） | 有 | 是 |
| `cat3_id` | `category_traver.py:237,268` | `response.request.seeds.get("cat3_id") == "3"`（翻页拆分与删种子分流） | 有 | 是 |
| `cat3_id` | `category_traver.py:255` | `"category": response.request.seeds.get('cat3_id')`（QC 日志） | 有 | 是 |
| `page` | `category_traver.py:102` | `page_index: '{page}'`（download json 模板） | 有（`1→page`） | **否**（表内无 `page` 列） |
| `page` | `category_traver.py:117` | `update.request.value = "{page}"`（download json 模板） | 有 | 否 |
| `page` | `category_traver.py:171,231` | `page = response.request.seeds.get("page", 1)` | 有 | 否 |
| `page` | `category_traver.py:268` | `request.seeds.get("page") > 500`（删种子条件） | 有 | 否 |
| `page` | `category_traver.py:239-247` | `turn_page` 写 `{**response.request.seeds, "page": page + 1}` / 拆页 | 由翻页回填 | 否 |
| `seed_group_code` | `category_traver.py:37` `AUTO_TOPIC = True` | `storage.py:193-194` | 有 | 是 |
| `seed_group_code` | `category_traver.py:260` | `"seed_group_code": response.request.seeds.get("seed_group_code")`（QC 日志） | 有 | 是 |
| `batch_id` | `category_traver.py:261` | `"batch_id": response.request.seeds.get('batch_id')`（QC 日志） | **无** | 是 |
| `batch_id` | `put_batch_id`（`depends/templates/v1.py:470-478`） | 框架给 seeds `setdefault` | 无 | 是 |
| `has_spilt` / `total_page` | `category_traver.py:235,239,242,247` | `turn_page` 往新种子里写，**不读原种子** | 不加 | 否 |
| `$config` | — | 单套 `download`/`parse`，索引恒 0 | 不加 | 否 |

**逐项排查结果**：

- `download`（`category_traver.py:82-148`）：`url` 字面量 `https://www.fnac.com/searchapi/tools/updateproductslist`（`:83`）；`json` 里两处模板 `'{cat3_id}'`（`:93`）、`'{page}'`（`:102`）、`"{page}"`（`:117`）；`headers` 全字面量；**无 `params`/`body`、无 `fmt`/`eval::`/`int::`、无 `factory`/`match`/`__pre_scripts__`/`__post_scripts__`**。`page` 是数字模板字符串渲染，`render_template` 会先 `format(**base)` 再原样返回字符串（`universal.py:191-230`），不做 `int::` 转换。
- `parse`（`category_traver.py:167-215`）：是 `def parse(self, response)` 直接返回 `items`，**不配置 `parse` 段** → 无 `mapping`、**无 mapping 渲染缺口**。注意 `:190` 的 `"category": cat3_id`、`:191` 的 `"page": page` 是**输出字段**（对应表 `webscraping_ecommerce_fnac_sku_list_weekly` 的 `category`/`page`），不是种子字段，不要混。
- `events`：`before_request`→`self.set_cookie`（`category_traver.py:331-341`，读 `lego.T` 里的 cookie 池，不读 seeds）；`after_request`→`self.is_success`（不读 seeds）；`before_pipline`→`self.turn_page`（`category_traver.py:229-263`，读 `page`/`cat3_id`/`has_spilt`/`seed_group_code`/`batch_id`，见上表）。**无 `factory`/`fmt`/`eval::`/`int::`**。
- Python 直读：上表已覆盖 `category_traver.py:171,172,231,235,237,239,242,247,255,260,261,268`。`handle_seed`（`category_traver.py:266-272`，读 `cat3_id`/`page`）在 `config` 里**未注册**，当前不生效，但代码保留。
- `__main__` 测试种子（`category_traver.py:348`，注释掉）印证了实际种子形状：`{"$queue_id":"1934494659062124545","batch_id":"2025-12-07","cat3_id":"3","ct":131,"page":56,"seed_group_code":"1934494659062124545"}` —— 含 `ct`/`cat3_id`/`page`/`seed_group_code`/`batch_id`/`$queue_id`，不含 `gen_uuid`/`host_ip`/`bat` 之外的列。**`page`、`$queue_id` 都是运行时注入/平台下发，不是表列。**

### 建议字段 JSON 数组（可直接用于 `batchEditSeedField` 的 `fields`）

```json
[
  {"fieldName": "cat3_id", "fieldAliasName": ""},
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "1", "fieldAliasName": "page"},
  {"fieldName": "batch_id", "fieldAliasName": ""}
]
```

### 逐项动作

| fieldName | fieldAliasName | 动作 | 原因与依据 |
| --- | --- | --- | --- |
| `cat3_id` | `""` | 保留 | `category_traver.py:93` json 模板 + `:172,237,255,268` 直读；表列存在 |
| `ct` | `""` | 保留 | 表列存在；平台通用时间列，spider 不读 |
| `seed_group_code` | `""` | 保留 | `AUTO_TOPIC`（`:37`）+ `storage.py:193-194`；`category_traver.py:260` QC 日志 |
| `1` | `page` | **保留**（常量别名，勿删） | 表内**无 `page` 列**，只能靠既有常量别名模式下发；`category_traver.py:102,117` 模板 + `:171,231,268` 直读都依赖它。若删掉，`{page}` 渲染成空串（`errors='fill'`），`page_index`/`value` 变空、`page` 判断 `>500` 会因字符串/空值异常，翻页逻辑直接坏 |
| `batch_id` | `""` | **新增（建议）** | 表列存在；`category_traver.py:261` QC 日志读 `seeds.get('batch_id')`。当前靠 `put_batch_id`（`depends/templates/v1.py:470-478`）兜底，**属加固非硬缺口**；补上可保证队列内种子与 QC 口径一致（`row_keys` 已注释，`:104`） |

### 已核对但**不加**的字段

`has_spilt`/`total_page`（`turn_page` 自己写入新种子，不需平台下发，且表内无列）；`$config`（单套配置，无需）；`$queue_id`（框架注入，不计入平台字段）；`gen_uuid`/`host_ip`/`modify_at`（平台维护列）；`cat1_name`/`cat2_name`/`cat3_name`（上游品类信息产出，本 spider 不读）；`sku`/`sku_id`（本 spider 的**产出**字段，`category_traver.py:180`、`:181`）；`panel_type`/`last_comment_time`（评论分组用）；`page` 不加为独立字段（无法表列，由 `1→page` 别名承载）。

---

## 3. 【fnac】评论列表 / 【Fnac】评论详情模块周度遍历 `2004447119926743042`

spider：`spiders/sku_detail.py` 的 `Comment` 类（`sku_detail.py:276-281`：`AUTO_TOPIC = True`、`TOPIC = 'es_webscraping_ecommerce_fnac_sku_info_weekly_vdi'` 为保留值，实际 topic 以 `pipline` 硬编码 `es_webscraping_ecommerce_fnac_sku_comment_detail_weekly` 为准，见 `docs/fnac_OPS.md:430`）。

### 当前平台配置

```json
[]
```

（空数组：`getSeedFields` 与平台页面均无字段配置）

### 代码依赖定位

| 种子字段 / 概念 | 代码位置 | 关键片段 | 是否已配置 | 是否表内列 |
| --- | --- | --- | --- | --- |
| `sku_id` | `sku_detail.py:351` | `"url": "https://www.fnac.com/1/{sku_id}/avis"`（download url 模板） | **无** | 是 |
| `sku_id` | `sku_detail.py:451-452` | `request.seeds.get('sku_id')` 与重定向 url 校验 | 无 | 是 |
| `sku_id` | `sku_detail.py:526-530` | `request.seeds.get('sku_id') in lego.T["url"]`（重试后处理） | 无 | 是 |
| `sku_id` | `sku_detail.py:610` | `response.request.seeds.get('sku_id')`（404/410 日志） | 无 | 是 |
| `sku_id` | `sku_detail.py:563` | `"sku_id": seed.get('sku_id')`（parse 输出字段） | 无 | 是 |
| `page` | `sku_detail.py:317` | `page = response.request.seeds.get('page', 1)`（`after_pipline` 内联脚本） | **无** | **否**（表内无 `page` 列） |
| `page` | `sku_detail.py:561` | `"page": seed.get("page", 1)`（parse 输出字段） | 无 | 否 |
| `page` | `sku_detail.py:484` | `request.params = {"PageNum": seed.get("page")}`（`set_req`；`seed = request.seeds.copy()` 在 `:479`） | 无 | 否 |
| `page` | `sku_detail.py:341-348` | `Comment` 的 `init` 里 `mapping: {'page': {'default': 1}}`，**但 `engine=seeds_group` 下不生效**（`make_seeds.py:1438-1446` 只额外加 `$queue_id`，不合并这段 mapping） | 无 | 否 |
| `seed_group_code` | `sku_detail.py:565` | `"seed_group_code": seed.get('seed_group_code')`（parse 输出字段，**必写**） | **无** | 是 |
| `seed_group_code` | `sku_detail.py:280` `AUTO_TOPIC = True` | `storage.py:193-194` | 无 | 是 |
| `seed_group_code` | `sku_detail.py:42` | `"seed_group_code": response.request.seeds.get("seed_group_code")`（QC 日志，装饰器 `log_on_false_or_true` 见 `sku_detail.py:22-93`） | 无 | 是 |
| `ct` | 全文件不读 | 平台通用时间列 | 无 | 是 |
| `batch_id` | `sku_detail.py:341-348` 的 `init`（`seeds_group`）无 `batch_id` mapping；`row_keys` `sku_detail.py:393` 含 `batch_id` | 输出表 `row_keys: ['batch_id', 'page', 'sku_id', 'comment_id']`；`put_batch_id` 兜底 | 无 | 是 |
| `$config` | `sku_detail.py:615` | `self.put_seeds(seeds={**response.request.seeds, "$config": 1})` | 无需 | 否 |
| `last_comment_time` | 仅 `Detail`（已下线）读 `sku_detail.py:312` | `Comment` 无读取 | 不加 | 是 |

**逐项排查结果**：

- `download`（`sku_detail.py:350-377`）：`url` 模板 `https://www.fnac.com/1/{sku_id}/avis`（`:351`）；`params` 整块**注释**（`:355-357`，实际由 `set_req` 在 `before_request` 写 `request.params = {"PageNum": seed.get("page")}`，`sku_detail.py:484`）；`headers` 全字面量；无 `body`/`json`、无 `fmt`/`eval::`/`int::`/`match`/`factory`/`__pre_scripts__`/`__post_scripts__`。**唯一 `{field}` 模板是 `{sku_id}`**。
- `parse`（`sku_detail.py:537-566`）：是 `def parse(self, response)` 直接返回 `items`，**不配置 `parse` 段** → 无 `mapping`；`log_on_false_or_true` 装饰的 `is_success`（`sku_detail.py:595-616`）里 `seed = response.request.seeds.copy()`（`sku_detail.py:34`）会 `int(seed.get('sku'))` 取 `sku` 只用于日志 `msg['seed_id']`（`sku_detail.py:35-36`），**缺失 `sku` 时 `int(None)` 会抛 `TypeError`**，所以字段名 `sku` 仅作日志健壮性依赖，`sku_id` 才是 URL 模板硬需求。
- `events`（`sku_detail.py:287-334`）：`before_put_seeds` 空（`sku_detail.py:287-289`）；`before_request`→`self.set_req`（`sku_detail.py:478-534`，读 `request.seeds.get("page")`（`:484`）与 `request.seeds.get('sku_id')`（`:526,528`））；`after_request`→`self.is_success`（`:295-298`，读 `seeds.get('sku_id')`，`:610`）；`before_retry`→`self.retry`（`:300-304`，读 `request.seeds.get('sku_id')`，`:451`）；`after_pipline`→`lego.scripts.turn_page` 内联脚本（`sku_detail.py:303-333`）读 `page`（`:317`）、`last_comment_time`（`:312`，种子无此列时得 `None`，`is_over_time` 走 `else True` 分支，不阻塞）。**无 `factory`/`fmt`**。
- Python 直读：上表已覆盖 `sku_detail.py:34,41-43,317,451,478,484,526,530,538,563,565,610,615`；`Comment` 内无 `seeds['...']` 硬下标（全部 `.copy()`/`.get()`），所以缺字段不会直接 KeyError，但会按空串/`''` 流到模板与输出。
- 继承/共享：`templates/v1.py` `SpiderV1` 不含种子字段读取；`utils/url_sanitizer.remove_url_domains`（`sku_detail.py:29`）只处理字符串。
- `docs/fnac_OPS.md:432` 记载本模块**依赖上游 sku 种子** `web_scraping.webscraping_ecommerce_fnac_sku_list_weekly`；`Comment` 是 `--` 输出 `sku_comment_detail_weekly`。

### 建议字段 JSON 数组（可直接用于 `batchEditSeedField` 的 `fields`）

```json
[
  {"fieldName": "sku_id", "fieldAliasName": ""},
  {"fieldName": "page", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "batch_id", "fieldAliasName": ""}
]
```

> 说明：`page` **不在种子表 14 列内**（见“种子表列”），本方案只把它列在“待确认 1”的备选里；**可直接提交的保守版**先去 `page`，改为 4 个字段：

```json
[
  {"fieldName": "sku_id", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "batch_id", "fieldAliasName": ""}
]
```

### 逐项动作

| fieldName | fieldAliasName | 动作 | 原因与依据 |
| --- | --- | --- | --- |
| `sku_id` | `""` | **新增（硬需求）** | `sku_detail.py:351` `"url": "https://www.fnac.com/1/{sku_id}/avis"`；缺它 `{sku_id}` 渲染成空串（`universal.py:191-230` `errors='fill'`），URL 变 `https://www.fnac.com/1//avis`，`set_req`（`:526-529`）的 `sku_id in url` 校验也过不了 → 请求失败。表列存在 |
| `page` | `""` | **待确认（不在表内）** | `sku_detail.py:317,484,561` 读 `page`；表内无 `page` 列，参考分组 2 的 `1→page` 常量别名模式 **可以** 用 `{"fieldName": "1", "fieldAliasName": "page"}` 下发（若平台允许），或走 seeds 注入。翻页脚本 `after_pipline` 把 `page = response.request.seeds.get('page', 1)` 取为 1 时，`items_count = (1-1)*10 + len(items) = len(items)`，`match` 判 `items_count < int(total_items[0])`；若 200 页内每页 20 条，`20 < total` 成立则 `__next_step__ +1` 把 `page` 写成 2 并继续，**所以 `page` 缺失更可能表现为“每轮从第 1 页重爬、翻页计数与输出 `page` 列恒从 1 起算”**，不会直接中断；`PageNum` 参数由 `set_req`（`:484`）用 `seed.get('page')` 传入。**建议在保守版之外单独确认** |
| `seed_group_code` | `""` | **新增（建议）** | `sku_detail.py:565` 每条评论的 `seed_group_code` 直接取 `seed.get('seed_group_code')`；缺字段 → 输出表 `seed_group_code` 列空值，`monitor/cate_monitor.py:129` 的小时监控 SQL 用 `seed_group_code = '2004447119926743042'` 过滤会查不到。同时 `AUTO_TOPIC`（`:280`）与 `sku_detail.py:42` QC 日志也需要。表列存在。**注意 `from_seeds_group` 只注 `$queue_id` 不注 `seed_group_code`（`make_seeds.py:1444-1445`）**，所以平台字段配置是这里 `seed_group_code` 的来源 |
| `ct` | `""` | 新增（低成本保留） | 表列存在；平台通用时间列，spider 不读。加它只为与其它分组口径一致；不加也不影响运行 |
| `batch_id` | `""` | 新增（建议） | 表列存在；`row_keys`（`sku_detail.py:393`）含 `batch_id`，输出侧与 QC 日志需要；`put_batch_id` 已兜底，属加固。**注意本地收尾流程**（`docs/fnac_OPS.md:409`）本地跑 `spiders/sku_detail.py` 的 `Comment(...)` 时不经过平台下发，`batch_id` 来自 `factory.get_batch_id("weekly")`，与平台字段值可能不同源，需确认一致（见待确认 3） |

### 已核对但**不加**的字段

`sku`（表列存在，仅 `log_on_false_or_true` 里 `int(seed.get('sku'))` 作日志，`sku_detail.py:35`；`sku_id` 才是 URL 硬需求；`sku` 与 `sku_id` 二选一时以 `sku_id` 为准）；`last_comment_time`（表列存在，仅已下线的 `Detail` 读，`sku_detail.py:312`；`Comment` 里该行内联脚本仍引用，但值为 `None` 时 `is_over_time` 落 `else True` 分支，不阻塞）；`gen_uuid`/`host_ip`/`modify_at`（平台维护列）；`cat1_name`/`cat2_name`/`cat3_name`/`cat3_id`/`panel_type`（本分组不读）；`$config`（只出现于 `sku_detail.py:615` 的回写 `{**seeds, "$config": 1}`，不被读取）；`$queue_id`（框架注入）。

---

## 待确认事项（按优先级）

1. **分组 3 的 `page` 用表外列能不能写进 `batchEditSeedField`（最高优先级）**
   - 依据：`ecommerce_fnac_base_seed_fdc` 14 列里没有 `page`，但 `sku_detail.py:317,484,561` 读它；分组 2 现有配置已有 `{"fieldName": "1", "fieldAliasName": "page"}` 这种“非表列 fieldName + 别名”先例。
   - 影响：若不允许 → 分组 3 只能提 `sku_id`/`seed_group_code`/`ct`/`batch_id` 4 个（保守版），`page` 靠翻页 `__next_step__` 自给，首轮恒为 1。
   - 操作：单分组单变量试探（只加一个 `page`），`batchEditSeedField` 后立刻 `getSeedFields` 回读；同时核对平台是否校验 `fieldName ∈ fieldMetaList`（参考 `acquisition/国内采集平台种子分组字段配置流程.md`「待确认」一节，删除/非表列字段未验证）。

2. **`0→$config` 和 `1→page` 这类常量别名是否被平台接受（分组 1/2 已在使用）**
   - 依据：分组 1 已配 `0→$config`、分组 2 已配 `1→page`，两个 fieldName 都不是表列名。若平台侧从不拒绝，说明该模式可用（分组 3 的 `page` 也可用 `1→page`）；若平台会静默丢弃非表列 fieldName，需要确认当前线上配置是否真的生效过（这会影响分组 1/2 的结论可信度）。
   - 这是“确认既有配置合法性”，不是要新增别名。

3. **`batch_id` 进平台配置后与 `self.batch_id` 的一致性（分组 2/3）**
   - `category_traver.py:261` 用 `seeds.get('batch_id')`，但 `self.batch_id` 是 spider 属性；`sku_detail.py:393` `row_keys` 用输出行自身的 `batch_id`（由 `put_batch_id` 注入 = `self.batch_id`）。若种子表 `batch_id` 与调度批次不同源，会出现 QC 日志与输出行 `batch_id` 不一致。需确认平台种子表 `batch_id` 列与调度 `self.batch_id` 同源。

4. **`seed_group_code` 在分组 3 的真实来源**
   - `from_seeds_group` 只注入 `$queue_id`，不注入 `seed_group_code`（`depends/packages/make_seeds.py:1444-1445`）；`add_seed_group_code_2_items`（`depends/packages/public.py:230-231`）是从 `items.request['seed_group_code']` 取值，它**不能**凭空产生。所以分组 3 的 `seed_group_code` 必须由平台字段配置下发，否则输出表该列为空。**这与“当前配置为空数组”直接相关，是本次最该改的一处。**

5. **`ct` 是否需要在分组 3 补上**
   - 表列存在、平台其余分组都配了它；spider 不读、`storage.py:240` 会用 `$upsert.ct` 覆盖。加与不加对运行无差别，建议随其它字段一起加齐，口径统一。

6. **`batchEditSeedField` 是覆盖还是合并，删字段是否生效**
   - 见 `acquisition/国内采集平台种子分组字段配置流程.md`「待确认」：目前只验证过单分组新增 2 个字段可回读；多分组批量、非空别名、字段顺序、删除字段均未验证。本方案的分组 3 是“从空到 4 个”，属新增语义；分组 1/2 的“无变更/新增 1 个”需回读核对。

7. **`page` 在 `seeds_group` 引擎下的真实首轮值**
   - `Comment` 的 `init` 里写了 `mapping: {'page': {'default': 1}}`（`sku_detail.py:341-348`），但 `engine=seeds_group` 分支（`depends/packages/make_seeds.py:1438-1446`）只额外加 `$queue_id`，不合并这段 mapping。需确认平台/引擎是否另有地方给 `page` 打默认 1（若无，`page` 只能靠字段配置或翻页 `__next_step__`）。

---

## 附：核对方法与框架行为依据

- 未调用平台接口、未写数据库、未修改任何爬虫代码、未 commit/push；结论来自阅读工作区代码与 `briefs/fnac.json`。
- 关键框架源码依据（`D:/envs/lego_312/Lib/site-packages/`）：
  - `lego/core/spider/deploy.py:220`：`make_request` 用 `seeds.get("$config", 0)` 选 `download` 段；`:67-71` 越界取 `index % len(config)`。
  - `lego/core/spider/deploy.py:295`：`parse` 用 `response.request["$config", 0]` 选 `parse` 段。
  - `lego/core/spider/deploy.py:263-286`：`make_request` 调 `make_request.config2request(config=..., base=__env__['seeds'], render=__env__['__render__'])`。
  - `lego/packages/make_request.py:5-25`：`config2request` → `render_template(..., errors='fill', null="convert")`。
  - `lego/utils/universal.py:191-230`：`template.format(**base)`；`errors == 'fill'` 时 `base.setdefault(e.args[0], "")`，缺字段渲染成空串。
  - `lego/core/spider/deploy.py:410-415`：parse 的 `mapping` 用 `universal.render_template(setting['mapping'], __env__['response'].request.seeds, errors="fill", null="convert")`（**本项目 3 个分组都没有 `parse.mapping`，此风险为 0**）。
  - `depends/packages/storage.py:183-194,240`：`get_topic(_seed_group_code)` 在 `$AUTO_TOPIC` 为真时用 `seed_group_code` 拼 `es_webscraping_sgc_{_seed_group_code}_{env}`；`row.pop("ct", None)` 后由 `$upsert.ct` 覆盖。
  - `depends/packages/public.py:223-242`：`add_seed_group_code_2_items` 从 `items.request['seed_group_code']` 取值并 `items.setdefault`。
  - `depends/packages/make_seeds.py:1438-1446`：`from_seeds_group` 只 `mapping['$queue_id'] = {"default": seeds_queue.queue_id}`（外加 group_config 的 `target_seed_group_code`/`seed_group_item_extras`），**不注入 `seed_group_code`**。
  - `depends/templates/v1.py:470-478`：`put_batch_id` 在 `before_put_seeds` / `before_save_status` 给 seeds `setdefault("batch_id", self.batch_id)`。
  - `lego/core/spider/air.py:2645`：`seeds.setdefault('batch_id', getattr(self.ins, 'batch_id', ''))`。
- 平台字段配置流程与已验证边界见 `acquisition/国内采集平台种子分组字段配置流程.md`；本文新增的动作**均未在平台实测**。
- 未知/未证实：`$config` 与 `1→page` 常量别名模式在本平台的有效性（待确认 2）；`page` 表外字段能否提交（待确认 1）；`batchEditSeedField` 覆盖语义（待确认 6）。
