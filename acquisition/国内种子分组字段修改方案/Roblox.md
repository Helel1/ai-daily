# Roblox 国内采集平台种子分组字段修改方案

最后核验：2026-12-16（基于本地工作区代码静态分析；未修改爬虫代码、未写数据库、未调用平台接口、未提交 git）

## 最终执行规则（2026-12-16 修订，覆盖下文旧建议）

1. **已经配置了的种子分组不再改动**：`acq_seed_field` 非空的分组保持现状，不新增、不删除、不改别名。
2. **待命种子池不配置 `batch_id`**：`standby_seed=1` 的分组不在平台字段配置里加 `batch_id`，统一放到代码中处理。

| 种子分组 | seedId | standby_seed | 当前配置 | 最终动作 |
| --- | --- | --- | --- | --- |
| 【Roblox】会员信息种子 | `2001490505113210881` | 0 | 已配置 3 个字段（本次补齐） | **已配置，后续不修改**；仍需确认实际跑 `Premium` 还是 `Premium_new` |
| 【Roblox】游戏列表种子 | `2001210132517031937` | 1 | 已配置 2 个字段 | **不修改** |
| 【Roblox】游戏搜索种子 | `2001210440483803137` | 1 | 已配置 2 个字段（本次补齐，未配 `batch_id`） | **已配置，后续不修改**；`keyword` 来源仍待确认 |
| 【Roblox】用户信息种子 | `2001211496424132610` | 1 | 已配置 1 个字段（本次补齐，未配 `batch_id`） | **已配置，后续不修改** |

> 下文旧方案中“已配置分组补 `batch_id`”“待命分组补 `batch_id`”等建议已废止，以本表为准。

## 结论

| # | 种子分组 / seedId | 当前配置 | 建议 | 变更量 |
| --- | --- | --- | --- | --- |
| 1 | 【Roblox】会员信息种子 `2001490505113210881` | 0 个字段 | 先确认 `Premium`/`Premium_new`；若为 `seeds_group`，补 `seed_group_code`、`batch_id`、`data_from` | 待确认 |
| 2 | 【Roblox】游戏列表种子 `2001210132517031937` | `ct`、`seed_group_code` | 已配置，**不修改** | 0 |
| 3 | 【Roblox】游戏搜索种子 `2001210440483803137` | 0 个字段 | 补 `seed_group_code`、`keyword`；**不配 `batch_id`** | 新增 2 |
| 4 | 【Roblox】用户信息种子 `2001211496424132610` | 0 个字段 | 补 `seed_group_code`；**不配 `batch_id`** | 新增 1 |

四个分组的字段缺口分两类：

**硬缺口（不补就会出错）**

1. `spiders/game_serch.py:72` 的 `"searchQuery": "{keyword}"` 是 download `params` 模板；分组 3 当前字段配置为空，`keyword` 只能靠 `errors='fill'` 渲染成空字符串，搜索请求会发空关键词。**本方案四个分组里唯一“字段配置为空 = 请求参数为空”的硬缺口，必须补 `keyword`。**
2. 三个分组的 `AUTO_TOPIC = True`（`templates/v1.py:30` 继承）依赖 `seed_group_code`（`depends/packages/storage.py:193-194`）。当前只有分组 2 配了 `seed_group_code`，分组 1/3/4 都缺。`AUTO_TOPIC` 拼不出 topic 时 `storage.py:263` 会 `assert _topic`。分组 3 的 `pipline` 用硬编码 `topic`（`game_serch.py:124`），但只要 items 里有 `seed_group_code`，`get_topic` 仍会优先拼 `es_webscraping_sgc_<seed_group_code>_prod` 而盖掉硬编码的 `topic`（见第 3 节说明）。
3. 分组 1 若跑 `Premium_new`（`user_info.py:389-391`，`seeds_group` 且无 `mapping`），`batch_id` 和 `data_from` 都是 `{batch_id}`/`{data_from}` parse mapping 模板（`user_info.py:521-522`）且无 `init.mapping` 兜底——但先要确认分组 1 到底跑 `Premium` 还是 `Premium_new`，见第 1 节与待确认 1。

**框架级依赖（有兜底，建议补齐）**

4. `batch_id` 被 `init.mapping`（`spiders/*.py` 里的 `'batch_id': {"factory": lambda x: self.batch_id}`）和基类 `put_batch_id`（`depends/templates/v1.py:470-478`）兜底，当前不配也能跑；但它出现在每个 spider 的 `row_keys` 里，属于框架级依赖，建议补齐。

---

## 仓库核对

| 项目 | 值 |
| --- | --- |
| 本地仓库 | `D:/projects/Roblox` |
| 本地 origin | `https://10.0.0.184/webscraping/gaming/Roblox.git` |
| 平台 git_url | `https://10.0.0.184/webscraping/gaming/Roblox.git` |
| remote 核对结论 | **完全一致**（主机 `10.0.0.184`、路径 `/webscraping/gaming/Roblox.git` 都相同），无需按别名解释 |
| 分支 | `master`，跟踪 `origin/master` |
| HEAD | `f317488` `refactor(clash): 订阅清单改从 Redis 读取，切换只调用 APIServer reboot_clash` |
| 暂存区 | 空（`git diff --cached` 为空） |
| working tree | 无已跟踪文件修改；8 项未跟踪，见下 |

未跟踪项（`git status --porcelain`）：

| 路径 | 状态 | 与本方案的关系 |
| --- | --- | --- |
| `.idea/` | 未跟踪 | IDE 配置，无关 |
| `docs/Roblox_OPS.md` | 未跟踪 | 运维文档，仅作参考佐证，非代码 |
| `docs/Roblox_OPS.md.draft` | 未跟踪 | 同上 |
| `logs/` | 未跟踪 | 运行日志，无关 |
| `roblox 运维文档.docx` | 未跟踪 | 运维文档，无关 |
| `templates/__pycache__/`、`utils/__pycache__/` | 未跟踪 | 字节码缓存，无关 |
| `utils/add_clash.py` | 未跟踪 | 新增脚本文件；`spiders/` 下没有任何模块导入它，不参与本方案 |

**没有已跟踪文件的未提交修改**，所以"以当前工作区代码为准"与 HEAD 一致，无需额外记录 diff。

> 说明：`git config --list` 里对 `1.14.197.109` / `10.0.0.184` 都配置了 `includeif` 的 `~/.gitconfig-internal`，但 `remote.origin.url` 与 brief 的平台 `git_url` 都是 `10.0.0.184`，结论不受影响。README 里写的 gitlab 地址是 `https://1.14.197.109/webscraping/gaming/Roblox.git`，那是同一仓库的另一访问入口（`docs/Roblox_OPS.md` 第 20 行也这么记），只作参考。

---

## 范围汇总表

| # | 种子分组 / seedId | seed_code | 调度 | spider 代码 | 当前字段 | 建议字段 | 变更 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 【Roblox】会员信息种子 `2001490505113210881` | `Roblox_weekly` | 0（停用） | `spiders/user_info.py` `Premium`（旧）/ `Premium_new`（新，见下） | 空 | `seed_group_code`, `batch_id`, `data_from` | 新增 3 |
| 2 | 【Roblox】游戏列表种子 `2001210132517031937` | `Roblox_hourly` | 1（启用） | `spiders/game_list.py` `V1` | `ct`, `seed_group_code` | 保留 2 + 新增 `batch_id` | 新增 1 |
| 3 | 【Roblox】游戏搜索种子 `2001210440483803137` | `Roblox_hourly` | 1（启用） | `spiders/game_serch.py` `V1` | 空 | `seed_group_code`, `batch_id`, `keyword` | 新增 3 |
| 4 | 【Roblox】用户信息种子 `2001211496424132610` | `Roblox_weekly` | 1（启用） | `spiders/user_info.py` `V1` | 空 | `seed_group_code`, `batch_id` | 新增 2 |

种子表 `webscraping_seed.gaming_roblox_base_seed_fdc` 共 12 列（来自 brief）：`batch_id`(date)、`gen_uuid`、`seed_group_code`、`config`、`user_id`、`data_from`、`ct`(bigint)、`host_ip`、`modify_at`(bigint)、`keyword`、`flag`(bigint)、`hour_flag`。

> 本方案所有 `fieldName` 都取自这 12 列，**没有**使用非表列别名（如 `$config`）。原因见下方"关于 `$config` 常量别名模式"。
>
> `spiders/game_info.py`、`spiders/user_states.py`、`spiders/auto_get_cookie.py` 不在 brief 的 4 个在线分组里，也不参与本方案；`game_info` 走 `init.engine=csv`（`game_info.py:53-61`），`user_states` 已弃用（`docs/Roblox_OPS.md` §3.5）。

### 四个分组共用的框架级依赖（先看清再逐项改）

| 依赖 | 位置 | 需要什么 |
| --- | --- | --- |
| `AUTO_TOPIC` 依赖 `seed_group_code` | `templates/v1.py:30`（`AUTO_TOPIC = True`）、`depends/templates/v1.py:190-207`（`put_log`/`items2kafka` 注入 `$TOPIC`/`$AUTO_TOPIC`）、`depends/packages/storage.py:185-196`（`get_topic`）、`depends/packages/storage.py:262-263`（`assert _topic`） | 每个分组都继承 `templates.v1.Spider`，`AUTO_TOPIC` 恒为 True |
| `add_seed_group_code_2_items` 读 `items.request['seed_group_code']` | `depends/packages/public.py:223-242`；`depends/templates/v1.py:318`（挂在 `before_pipline`） | 同上 |
| `from_seeds_group` 统一注入 `$queue_id` | `depends/packages/make_seeds.py:1444-1445`：`mapping['$queue_id'] = {"default": seeds_queue.queue_id}` | 这是 `$queue_id`，**不是** `seed_group_code`；`make_seeds.py:1462-1463` 的 `init_kwargs.setdefault('seed_group_code', ...)` 只在 engine 是 `from_doris` 时生效，且进的是导出任务参数，不是每条种子 dict 的键 |
| `init.mapping` 合并规则 | `lego/utils/universal.py:1081`：`value = obj.get(field_name, default)` | **种子表里已有的键优先，mapping 只补缺**。所以平台字段配置是"决定种子带不带这个键"的第一道闸，`init.mapping` 是兜底 |
| 模板渲染缺失变空串 | `lego/packages/make_request.py:5-25` `render_template(..., errors='fill', null="convert")`；`lego/utils/universal.py:191-225`（`fill` 时 `base.setdefault(e.args[0], "")`）；`lego/core/spider/deploy.py:410-415`（parse mapping 同样 `errors="fill"`） | download/parse 里所有 `{field}` 缺失都会被当成 `""`，不报错 |

**关于 `seed_group_code` 从哪来**：`depends/packages/make_seeds.py:1363` 的 `make_seeds_by_seeds_group` 里，`init_config = seeds_queue.init_config`；`:1365-1378`：`engine = init_config.get('engine')`，没值时回落 `from_doris`；有值时如果 `engine` 不以 `from_` 开头，就 `engine = 'from_' + engine` 再 `getattr(spider, engine)`。也就是：**平台可见的 `seeds_group` 在工具链里对应 spider 实例上的 `from_seeds_group` 方法，不是队列组**；`from_seeds_group`（`make_seeds.py:1225`）接受 `seeds_queue`，遍历组内每个子队列、用 `seeds_queue.queue_id` 充当 `$queue_id` + `seed_group_code`，再调真正的种子源（`from_doris`/`from_doris_by_cycle`/`from_kafka_by_cycle`…）。`lego/core/spider/air.py:1570` 也走 `resolve_seed_group_code_from_seeds(_seeds)`。

但 **`init` 阶段带的 `seed_group_code` 是导出任务参数，不等于每一条种子 dict 里都有 `seed_group_code` 键**：`from_seeds_group` 里 `mapping['$queue_id'] = {"default": seeds_queue.queue_id}`（`make_seeds.py:1444-1445`）是注入给 `mapping.modify` 的默认值；`if getattr(engine,'__name__') == 'from_doris': init_kwargs.setdefault('seed_group_code', ...)`（`make_seeds.py:1462-1463`）是给 `from_doris` 的 `seed_group_code` 入参（最终到 `submit_doris2kafka`，`make_seeds.py:890`）。种子 dict 里的 `seed_group_code` 只来自：种子表行本身带出（平台字段配置决定），或队列的 `seed_group_item_extras`/`target_seed_group_code` 映射项（`make_seeds.py:1447-1461`，4 个分组都没配）。`depends/libs/queues.py` 里没有把 `queue_id` 翻成 `seed_group_code` 的逻辑。所以 **`AUTO_TOPIC` 要拼 `es_webscraping_sgc_<seed_group_code>_prod`，就必须在平台字段配置里配上 `seed_group_code`**。

**关于 `$config` 常量别名模式**：本仓库 4 个分组的种子表没有 `$config` 列，也不需要 `{fieldName:"0", fieldAliasName:"$config"}` 这种写法：
- `spiders/game_list.py:352-368` 的 `match` 用 `request["$config",0]` / `request["$config"]`，但 `$config` 键由 `spiders/game_list.py:475,479` 的 `is_sort_success` 直接写进 `put_seeds` 的 seeds 里（`{**response.request.seeds, ..., "$config": 1}` / `"$config": 0`），不依赖平台字段配置；`lego/core/spider/deploy.py:220` 取 `seeds.get("$config", 0)` 缺省 0 即可。
- `spiders/game_serch.py`、`spiders/user_info.py` 完全不读 `$config`。

所以本方案**不推荐任何 `$config`/`page`/`$queue_id` 平台别名**。

**关于 `fieldName 1` alias `page` 这类模式**：`spiders/game_serch.py:136-142` 的 `page_seeds` 把 `'page': 1` 写进 seeds，`turn_page` 又回写 `page`，全在运行时 self-contained，种子表也没有 `page` 列。综上，除 `keyword`、`data_from`、`batch_id`、`seed_group_code` 这 4 个表内列之外，本方案不给任何分组加平台字段。

---

## 1. 【Roblox】会员信息种子 `Roblox_weekly`（seedId `2001490505113210881`，`schedule_run_flag = 0` 停用中）

### 当前平台配置

```json
[]
```

（`getSeedFields` 返回 `fields: []`；该分组 `msg_types` 声明写 `webscraping_gaming_roblox_user_info_daily` 和 `webscraping_gaming_roblox_user_statistics_daily` 两张表。）

### 代码依赖定位

**先确定是哪个 spider**：调度名是"【Roblox】用户会员信息"，`docs/Roblox_OPS.md` §3.4.1 记"会员信息 = `spiders.user_info.Premium`（旧）/ `Premium_new`（新）"。两者都继承 `templates.v1.Spider`（`user_info.py:22` `class V1(Spider)`、`user_info.py:175` `class Premium(Spider)`、`user_info.py:332` `class Premium_new(Spider)`），启动参数示例见 `user_info.py:541-561`。

| 种子字段 | 代码位置 | 关键片段 | 是否已有配置 |
| --- | --- | --- | --- |
| `user_id` | `user_info.py:261` | `"url": "https://premiumfeatures.roblox.com/v1/users/{user_id}/validate-membership"` | 无 |
| `user_id` | `user_info.py:303` | `"user_id": {"default": "int::{user_id}"}`（parse mapping） | 无 |
| `user_id` | `user_info.py:403` | `'profileId': '{user_id}',`（`Premium_new` download `json`） | 无 |
| `user_id` | `user_info.py:520` | `"user_id": {"default": "int::{user_id}"}` | 无 |
| `batch_id` | `user_info.py:304` | `"batch_id": {"default": "{batch_id}"}`（parse mapping） | 无 |
| `batch_id` | `user_info.py:312` | `'row_keys': ["user_id", "batch_id"]`（`Premium` pipline） | 无 |
| `batch_id` | `user_info.py:521,529` | 同上（`Premium_new`） | 无 |
| `data_from` | `user_info.py:305` | `"data_from": {"default": "{data_from}"}`（parse mapping） | 无 |
| `data_from` | `user_info.py:522` | 同上（`Premium_new`） | 无 |
| `seed_group_code` | `templates/v1.py:30` + `depends/packages/storage.py:193-194` | `AUTO_TOPIC = True` 继承；`get_topic(seed_group_code)` 拼 `es_webscraping_sgc_<...>_prod` | 无 |
| `seed_group_code` | `depends/packages/public.py:230` | `items.request['seed_group_code']`（`before_pipline` 默认挂 `add_seed_group_code_2_items`，`depends/templates/v1.py:318`） | 无 |
| `seed_group_code` | `templates/v1.py:158` | `"seed_group_code": request.seeds.get("seed_group_code"),`（`take_samples` 写 `user_statistics` 表；`Premium` 不调 `take_samples`，`V1` 才调，见 `user_info.py:26-31`） | 无（本分组用不到） |
| `$config` | — | 不读 | 无 |

`Premium` / `Premium_new` 的 `init`（`user_info.py:230-235`、`user_info.py:384-392`）：

- `Premium` 用 `{"engine": "doris", "path": "select user_id, batch_id , data_from from webscraping_seed.gaming_roblox_user_id_daily_fdc where batch_id like '{self.batch_id}%'"}`（`user_info.py:231-235`）。它选出的列就是 `user_id`、`batch_id`、`data_from` 三列。**注意这条 SQL 写死了 `batch_id like '{self.batch_id}%'`，靠的是 `self.batch_id`（`BATCH_ID_ALIAS` 缺省 → `from_settings('batch_id')`），不走平台字段配置**。
- `Premium_new` 的 `doris` 分支被注释（`user_info.py:386-388`），实际是 `{"engine": "seeds_group"}`（`user_info.py:389-391`）且**没有** `mapping`。这跟 `Premium` 不同。

> ⚠️ **这是本分组最需要向负责人确认的点**：`Premium`（`user_info.py:233-234`）的 `init.engine` 是 `doris`，不是 `seeds_group`；如果这个分组实际跑的是 `Premium`，那它根本不读平台种子分组的种子，**平台字段配置对它无效**，而且 `data_from` 由 SQL 的 `select ... batch_id , data_from` 带出。如果实际跑的是 `Premium_new`（`user_info.py:390` `seeds_group`），平台字段才生效。必须确认清楚再动手，否则加字段可能完全没用。见"待确认事项 1"。
>
> `Premium_new` 的 `init` 用的 `seeds_group` 是**不带 mapping**的（`user_info.py:389-391`）：`{"engine": "seeds_group"}`，注释掉了两条 `doris` 分支。所以 `$config`/`batch_id` 的 `mapping` 兜底对 `Premium_new` 不生效 —— 它的 `{batch_id}`、`{data_from}` 全靠 `seeds_group` 从表里行带出，或 `from_seeds_group` 的 `mapping` 兜底（那里只有 `$queue_id`）。因此 `batch_id`、`data_from` 在 `Premium_new` 下是**硬依赖**。

`download` 结构（`Premium`：`user_info.py:259-294`；`Premium_new`：`user_info.py:393-512`）：

- `Premium`：GET `https://premiumfeatures.roblox.com/v1/users/{user_id}/validate-membership`，`pass_code: [404,401]`，`headers` 是字面量 cookie（含 `.ROBLOSECURITY`），无 `body`/`json`。
- `Premium_new`：POST `https://apis.roblox.com/profile-platform-api/v1/profiles/get`，`json` 里 `'profileId': '{user_id}'`，其余是固定组件列表。
- `parse`：`Premium` `user_info.py:295-307` 的 `mapping` 有 `{user_id}`、`{batch_id}`、`{data_from}` 三处模板；`Premium_new` `user_info.py:513-524` 同样三处。
- `events`：`Premium` 有 `before_request`（`self.get_cookie`，不读 seeds）、`after_request`（`scripts.is_success` + `__pre_scripts__`/`__callback__`，读 `response.request['user_id']`，不读 seeds 键）、`before_pipline`（`self.test`，不读 seeds）；`Premium_new` 只有 `after_request`（读 `response.request['user_id']`）。**没有 `factory`、`int::`/`eval::` 在 seeds 上、也没有 `before_pipline`/`after_pipline` 读 seeds 的代码。**

### 建议字段清单

```json
[
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "batch_id", "fieldAliasName": ""},
  {"fieldName": "data_from", "fieldAliasName": ""}
]
```

### 逐项动作

| fieldName | fieldAliasName | 动作 | 原因与依据 |
| --- | --- | --- | --- |
| `seed_group_code` | `""` | **新增** | `templates/v1.py:30` 的 `AUTO_TOPIC = True` 继承自 `templates/v1.Spider`；`depends/packages/storage.py:193-194` 的 `get_topic` 要 `seed_group_code`，`storage.py:263` `assert _topic` 否则任务直接失败。当前配置为空 → 自动 topic 永远拼不出 `es_webscraping_sgc_..._prod`，除非 `seed_group_item_extras` 或种子表行本身带；4 个分组都没配 extras。 |
| `batch_id` | `""` | **新增** | `user_info.py:304`/`user_info.py:521` 的 parse `mapping` 模板 `{batch_id}`、`user_info.py:312`/`user_info.py:529` 的 `row_keys` 含 `batch_id`。`Premium_new` 的 `seeds_group` init 无 `mapping`（`user_info.py:389-391`），没有 `{"factory": lambda x: self.batch_id}` 兜底；缺了 `errors='fill'` 渲染成 `""` → `row_keys` 的 `batch_id` 为空。种子表有 `batch_id` 列（date 注释 `date`）。 |
| `data_from` | `""` | **新增** | `user_info.py:305`/`user_info.py:522` 的 parse `mapping` `{data_from}`。`Premium` 的 `init` SQL 显式 `select user_id, batch_id , data_from`（`user_info.py:234`），说明表里希望带出该列；`Premium_new` 没有 SQL/init mapping，只能靠 seeds 自带。种子表有 `data_from` 列（varchar，无注释）。 |
| `user_id` | — | **不新增** | 表面看 `download` 模板 `{user_id}`（`user_info.py:261`、`:403`）和 parse `mapping` `int::{user_id}`（`user_info.py:303`、`:520`）都要它，但种子表的 `user_id` 列在 `gaming_roblox_base_seed_fdc` 里是**给其它用途预留的通用列**（见下方待确认 2）：`Premium` 的 init SQL 从 `gaming_roblox_user_id_daily_fdc` 取 `user_id` 走的是 doris 导出，不经过 `seeds_group` 行；`Premium_new` 的 `seeds_group` 若真从 `gaming_roblox_base_seed_fdc` 取种子，`user_id` 列有没有值完全取决于平台清洗。**不建议现在加**，先确认该列在表里是否有实际值。 |
| `ct` | — | **不新增** | 种子表有 `ct`（bigint），但 `Premium`/`Premium_new` 不读 `ct`；`templates/v1.py:158-160` 的 `take_samples` 写 `user_statistics` 时才写 `ct`，那是 `V1` 才走的路径（`user_info.py:26-31`），不涉及本分组。`ct` 是平台通用列，现状没有也能跑，不必多配一项 |
| `config` / `gen_uuid` / `host_ip` / `modify_at` / `flag` / `hour_flag` | — | **不加** | 平台维护列/清洗列，spider 全仓库 grep 无读取（`templates/v1.py:157-159` 写的 `modify_at`、`ct` 是 `take_samples` 输出，非种子读取） |
| `keyword` | — | **不加** | `Premium`/`Premium_new` 不读 `keyword`；它是 `game_serch` 的字段 |

### 可直接用于 batchEditSeedField 的 fields 数组

```json
[
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "batch_id", "fieldAliasName": ""},
  {"fieldName": "data_from", "fieldAliasName": ""}
]
```

`seedFieldDTO` 其余属性（`seedId` / `seedName` / `seedDeliveryType` / `datasourceName` / `frequency` / `tableName`）取该分组 `getSeedFields` 当前返回值，不要复用别的分组。

---

## 2. 【Roblox】游戏列表种子 `Roblox_hourly`（seedId `2001210132517031937`）

### 当前平台配置

```json
[
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""}
]
```

### 代码依赖定位

对应 spider：`spiders/game_list.py` 的 `V1` 类（`AUTO_TOPIC = True`，第 336 行；`init` 是 `seeds_group` + `mapping`，第 377-383 行）。

| 种子字段 / 概念 | 代码位置 | 关键片段 | 是否已有配置 |
| --- | --- | --- | --- |
| `$config` | `game_list.py:352,358,362,368` | `"match": 'request["$config",0] in [0]'` / `'request["$config"] in [1]'` | 不是平台字段；由 `game_list.py:475,479` 运行时写入 seeds |
| `$config` | `game_list.py:475` | `seeds = {**response.request.seeds, "sort_id": ..., "sort_token": "", "sort_name": ..., "$config": 1}` | 同上 |
| `$config` | `game_list.py:479` | `seeds = {**response.request.seeds, "$config": 0, "nextSortsPageToken": response.get("nextSortsPageToken")}` | 同上 |
| `batch_id` | `game_list.py:378-380` | `"engine": "seeds_group", 'mapping': {'batch_id': {"factory": lambda x: self.batch_id}}`（init mapping 兜底） | 无（走 init mapping） |
| `batch_id` | `game_list.py:440-442` | `"mapping": {"batch_id": {"default": self.batch_id}}`（parse mapping） | 无（parse 用 `self.batch_id`，不渲染 `{batch_id}`） |
| `batch_id` | `game_list.py:452-456` | `"row_keys": ['game_id', 'batch_id']`（`eskafka` pipline） | 无 |
| `sort_id` / `sort_name` | `game_list.py:475,487` | `request["sort_id"]`（`game_list.py:489`）、`sort_name` 写进 seeds | 不是表列；运行期写入 |
| `nextSortsPageToken` | `game_list.py:464-466` | `request.seeds.get("nextSortsPageToken", None)` → `request.params["sortsPageToken"]` | 不是表列；运行期写入（`game_list.py:479`） |
| `nextPageToken` | `game_list.py:491-493`、`:501` | `request.seeds.get("nextPageToken", None)` → `request.params["pageToken"]` | 不是表列；运行期写入（`game_list.py:501`） |
| `seed_group_code` | `templates/v1.py:30` + `depends/packages/storage.py:193-194` | `AUTO_TOPIC = True`、`get_topic(seed_group_code)` | **有** |
| `seed_group_code` | `depends/packages/public.py:230` | `items.request['seed_group_code']` | 有 |
| `ct` | 无读取 | 平台通用时间列 | 有（保留） |

`download` 结构（`game_list.py:384-421`）：两段：
1. GET `https://apis.roblox.com/explore-api/v1/get-sorts`，`params` 是字面量（`sessionId` 用 `self.session_sort_id`、`sortsPageToken` 空串），无 `{field}` 模板；
2. GET `https://apis.roblox.com/explore-api/v1/get-sort-content`，`params` 整段被注释（`game_list.py:411-415`），`headers` 是字面量 cookie。

`parse`（`game_list.py:422-445`）：`rules` 是 `games.$` 静态映射；`mapping` 只有 `{"batch_id": {"default": self.batch_id}}`（`self.batch_id`，不是 `{batch_id}` 占位符）。

`events`：`after_request` 的 `match` `request["$config",0] in [0]` → `is_sort_success`；`before_request` 两段 match（`$config` 0/1）→ `set_sort_token` / `set_token`（读 `request.seeds.get("nextSortsPageToken")`/`request.seeds.get("nextPageToken")`）；`after_pipline` match `request["$config"] in [1]` → `turn_page`（`game_list.py:498-501`，读 `nextPageToken`/`nextSortsPageToken`）。**无 `factory`、无 `int::`/`eval::`。**

> ⚠️ `game_list.py:445-449` 的 `pipline` 里还挂了一个调试用 `{'engine': lambda items: print(items)}`（`game_list.py:447-449`），它不读 seeds，本方案不动它。

### 建议字段清单

```json
[
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "batch_id", "fieldAliasName": ""}
]
```

### 逐项动作

| fieldName | fieldAliasName | 动作 | 原因与依据 |
| --- | --- | --- | --- |
| `ct` | `""` | **保留** | 表列 `ct` (bigint)；spider 不读，平台/下游按列约定使用；现状无相关问题，不动 |
| `seed_group_code` | `""` | **保留** | `AUTO_TOPIC=True`（`game_list.py:336`）+ `add_seed_group_code_2_items`（`depends/packages/public.py:230`）；不能删 |
| `batch_id` | `""` | **新增（建议）** | `game_list.py:378-380` 的 init mapping `{"factory": lambda x: self.batch_id}` 兜底 + `depends/templates/v1.py:470-478` 的 `put_batch_id` 在 `before_put_seeds`/`before_save_status` 补 `seeds.setdefault("batch_id", self.batch_id)`，所以缺了也能跑。但 `game_list.py:452-456` 的 `row_keys` 明确要 `batch_id`，`game_list.py:440-442` 的 parse mapping 也要它（用的是 `self.batch_id`，不依赖 seeds 键）。补平台字段让 seeds 在工作进程侧直接带 `batch_id`，属可选加固，不是硬缺口。种子表有 `batch_id` 列 |
| `sort_id` / `sort_name` / `sort_token` | — | **不加** | 不是种子表列（12 列里没有）；由 `is_sort_success`（`game_list.py:475`）运行时写 seeds，靠的是 `{**response.request.seeds}` 合并。**不要**因为 `match`/`params` 里出现这些名字就把它当种子字段 |
| `nextSortsPageToken` / `nextPageToken` | — | **不加** | 不是种子表列；运行期写入（`game_list.py:479`、`:501`）。种子表没有对应列 |
| `$config` | — | **不加** | 见上文"关于 `$config` 常量别名模式"；运行期由 `game_list.py:475,479` 写入 |
| `keyword` / `user_id` / `data_from` / `config` / `gen_uuid` / `host_ip` / `modify_at` / `flag` / `hour_flag` | — | **不加** | `game_list.py` 全仓库 grep 无读取；`keyword` 属 `game_serch`；`config`/`gen_uuid`/`host_ip`/`modify_at`/`flag`/`hour_flag` 平台维护列。**不要把 `parse.rules` 里的 `universe_id`/`game_id`/`games_name` 等业务输出字段当种子字段加进来**（`game_list.py:426-438` 是输出） |

### 可直接用于 batchEditSeedField 的 fields 数组

```json
[
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "batch_id", "fieldAliasName": ""}
]
```

---

## 3. 【Roblox】游戏搜索种子 `Roblox_hourly`（seedId `2001210440483803137`）

### 当前平台配置

```json
[]
```

### 代码依赖定位

对应 spider：`spiders/game_serch.py` 的 `V1` 类（`BATCH_ID_ALIAS = 'hourly'` 第 17 行、`TOPIC = 'es_webscraping_gaming_roblox_search_game_list_hourly_vid'` 第 18 行，但它被 `pipline` 的 `topic` 硬编码覆盖，实际不生效；`init` 是 `seeds_group` + `mapping`，第 59-64 行）。

| 种子字段 | 代码位置 | 关键片段 | 是否已有配置 |
| --- | --- | --- | --- |
| `keyword` | `game_serch.py:72` | `"searchQuery": "{keyword}",`（**download `params` 模板，硬缺口**） | **无** |
| `keyword` | `game_serch.py:117` | `"keyword": {"default": "{keyword}"},`（parse mapping） | 无 |
| `keyword` | `game_serch.py:46-58` | 被注释的 doris 种子来源：`select keyword from webscraping_seed.gaming_roblox_keywords_hourly_fdc ...` | — |
| `batch_id` | `game_serch.py:60-63` | `'mapping': {'batch_id': {"factory": lambda x: self.batch_id}}`（init mapping 兜底） | 无（走 mapping） |
| `batch_id` | `game_serch.py:116` | `"batch_id": {"default": self.batch_id}`（parse mapping） | 无 |
| `batch_id` | `game_serch.py:125-128` | `'row_keys': ['root_place_id', 'batch_id']` | 无 |
| `page` | `game_serch.py:136-142` | `page_seeds` 把 `'page': 1` 写进 seeds（挂 `before_put_seeds`，`game_serch.py:39-43`） | 无（运行期写入） |
| `page` | `game_serch.py:155,167` | `page = items.request.seeds.get("page", None)`；翻页 `{**..., "nextPageToken": ..., "page": page}` | 无（运行期写入） |
| `nextPageToken` | `game_serch.py:146-149`、`:159`、`:167` | `request.seeds.get("nextPageToken", "")` → base64 解码后设 `request.params["pageToken"]` | 无（运行期写入） |
| `seed_group_code` | `templates/v1.py:30` + `depends/packages/storage.py:193-194` | `AUTO_TOPIC` 继承；`get_topic(seed_group_code)` | **无** |
| `seed_group_code` | `depends/packages/public.py:230` | `items.request['seed_group_code']` | 无 |

`download` 结构（`game_serch.py:66-94`）：GET `https://apis.roblox.com/search-api/omni-search`，`params` 里 `searchQuery: "{keyword}"` 是唯一 `{field}` 模板（`sessionId` 用 `self.session_sort_id`、`pageToken` 空串、`pageType: "all"` 都是字面量），`headers` 全字面量，无 `body`/`json`。

`parse`（`game_serch.py:95-121`）：`rules` 是 `searchResults.$` 静态映射；`mapping` 有 `{"batch_id": {"default": self.batch_id}, "keyword": {"default": "{keyword}"}}`。

`events`：`before_request` → `set_token`（读 `nextPageToken`，不读 keyword）；`before_pipline` → `turn_page`（读 `page`/`nextPageToken`，读 `items["player_count"]` 是输出）；`before_put_seeds` → `page_seeds`（写 `page: 1`）。**无 `factory`、无 `int::`/`eval::`。**

`pipline`（`game_serch.py:122-133`）：`eskafka`，`topic` 硬编码 `"es_webscraping_gaming_roblox_search_game_list_hourly"`（注意**没有**用 `self.TOPIC`，也**没有**用 `AUTO_TOPIC` 的拼法），`mapping: True`，`row_keys` 含 `batch_id`。

> 说明：**分组 3 的 `pipline` topic 实际以 `seed_group_code` 为准**。`game_serch.py:124` 写了硬编码 `topic: "es_webscraping_gaming_roblox_search_game_list_hourly"`，但 `depends/templates/v1.py:199-209` 的 `items2kafka` 会把 `$TOPIC` 和 `$AUTO_TOPIC`（True）一起塞进 `storage.items2kafka`，而 `depends/packages/storage.py:186-195` 的 `get_topic` 判断顺序是：`platform_ac_request_log`/`platform_ac_init_log` → `elif kwargs.get('$AUTO_TOPIC', False) and _seed_group_code:` → `else kwargs.get('$TOPIC')`。即 **items 里有 `seed_group_code` 时走 `es_webscraping_sgc_<seed_group_code>_prod`，硬编码 `topic` 被盖掉**；没有 `seed_group_code` 时才会用到 `$TOPIC`（`game_serch.py:18` 的 `TOPIC` 常量）或 `topic`。所以分组 3 也必须配 `seed_group_code`，否则：要么 topic 变回 `es_webscraping_gaming_roblox_search_game_list_hourly_vid`/硬编码值，下游按 topic 对应的表就不是预期那张（`docs/Roblox_OPS.md` §3.3.7 记写入表是 `webscraping_gaming_roblox_search_game_list_hourly`）；要么 items 没有 `seed_group_code`，topic 为 `$TOPIC`（非空，不触发 assert，但 topic 名不对）。`game_serch.py:18` 的 `TOPIC` 常量与 `depends/templates/v1.py:65` 的缺省不同，`AUTO_TOPIC` 拼出的 topic 与 `docs/Roblox_OPS.md` 记录的表名不一致——**这也是需要向平台/负责人确认的一点**（见待确认 5）。

### 建议字段清单

```json
[
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "batch_id", "fieldAliasName": ""},
  {"fieldName": "keyword", "fieldAliasName": ""}
]
```

### 逐项动作

| fieldName | fieldAliasName | 动作 | 原因与依据 |
| --- | --- | --- | --- |
| `keyword` | `""` | **新增（硬缺口）** | `game_serch.py:72` 的 `"searchQuery": "{keyword}"` 是 download `params` 模板。**分组 3 当前配置为空** → `render_template(..., errors='fill')` 会把 `{keyword}` 渲染成 `""`（`lego/packages/make_request.py:18-24`），请求变成 `searchQuery=` 空串。这是全仓库 4 个分组里唯一"字段配置为空就会实打实发错请求"的地方。种子表有 `keyword` 列（varchar，注释空）。**优先补这一项。** |
| `keyword`（parse mapping） | — | （同上字段，双向引用） | `game_serch.py:117` 的 `"keyword": {"default": "{keyword}"}` 也渲染同一个 seeds 键 |
| `seed_group_code` | `""` | **新增** | 见上"关于 `seed_group_code` 从哪来"。`AUTO_TOPIC` 在 `templates/v1.py:30` 恒为 True；`depends/packages/public.py:230` 的 `add_seed_group_code_2_items` 会把 `seed_group_code` 写进 items，没配就是空。当前配置为空 |
| `batch_id` | `""` | **新增** | `game_serch.py:125-128` 的 `row_keys` 含 `batch_id`；init mapping 有 `{"factory": lambda x: self.batch_id}` 兜底（`game_serch.py:60-63`）。和分组 2 一样，属可选加固；种子表有 `batch_id` 列 |
| `page` | — | **不加** | 不是种子表列；`page_seeds`（`game_serch.py:136-142`）和 `turn_page`（`game_serch.py:155,167`）全在运行时读写。**不要**因为 `seeds.get("page", None)` 就加平台字段 |
| `nextPageToken` | — | **不加** | 不是种子表列；运行时写入/读取 |
| `ct` | — | **不加（待确认）** | 种子表有 `ct`，但当前配置为空，且 `game_serch.py` 不读 `ct`。分组 2 配了 `ct` 是现状保留，不是必须。**建议保持和分组 2 一致（也配 `ct`）还是保持空**，见待确认 4 —— 本方案按"不读就不加"处理，列为可选项 |
| `user_id` / `data_from` / `config` / `gen_uuid` / `host_ip` / `modify_at` / `flag` / `hour_flag` | — | **不加** | `game_serch.py` 不读；`data_from`/`user_id` 属用户信息侧；其余平台维护列。`parse.rules` 的 `root_place_id`/`creator_id`/`games_name` 等是业务输出（`game_serch.py:98-112`），不是种子字段 |

### 可直接用于 batchEditSeedField 的 fields 数组

```json
[
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "batch_id", "fieldAliasName": ""},
  {"fieldName": "keyword", "fieldAliasName": ""}
]
```

---

## 4. 【Roblox】用户信息种子 `Roblox_weekly`（seedId `2001211496424132610`）

### 当前平台配置

```json
[]
```

### 代码依赖定位

对应 spider：`spiders/user_info.py` 的 `V1` 类（`user_info.py:22`；`templates.v1.Spider` 继承，默认 `BATCH_ID_ALIAS=""` → 用 settings 的 `batch_id`，`init` 是 `seeds_group` + `mapping`，`user_info.py:66-76`）。

| 种子字段 | 代码位置 | 关键片段 | 是否已有配置 |
| --- | --- | --- | --- |
| `user_id` | `user_info.py:79` | `"url": self.APIS.user_info_web`（`templates/v1.py:50`：`https://www.roblox.com/users/{user_id}/profile`） | 无 |
| `user_id` | `user_info.py:86` | `"url": self.APIS.user_info_api`（`templates/v1.py:51`：`https://users.roblox.com/v1/users/{user_id}`） | 无 |
| `user_id` | `user_info.py:27` | `if not request.seeds.get("user_id"):`（`custom_put_seeds`：没有则 `take_samples` 撞库） | 无 |
| `user_id` | `user_info.py:45` | `"str(response.url).__contains__(str(response.request['user_id']))"`（`after_request` match） | 无 |
| `user_id` | `user_info.py:98-100` | `'user_id': lego.Rules(exprs='./@data-profileuserid', factory=int)`（xpath 规则，输出用） | — |
| `user_id` | `user_info.py:167` | `'row_keys': ["user_id", "batch_id"]`（pipline） | — |
| `batch_id` | `user_info.py:71-73` | `"engine": "seeds_group", 'mapping': {'batch_id': {"factory": lambda x: self.batch_id}}`（init mapping 兜底） | 无（走 mapping） |
| `batch_id` | `user_info.py:153-157` | `"mapping": {"data_from": {"default": f"{self.batch_id}"}}`（parse mapping，用的是 `self.batch_id` 不是 `{batch_id}`） | 无 |
| `batch_id` | `user_info.py:163-167` | `'fields = ("friends_number", ..., "batch_id", "display_name")'`；`'items[fields] = items.request[[*fields]]'`；`row_keys` 含 `batch_id` | 无 |
| `data_from` | `user_info.py:133-137` | `"data_from": {"default": f"{self.batch_id}"}`（xpath parse mapping） | 无 |
| `data_from` | `user_info.py:153-157` | 同上（json parse mapping） | 无 |
| `seed_group_code` | `templates/v1.py:30` + `depends/packages/storage.py:193-194` | `AUTO_TOPIC` 继承 | **无** |
| `seed_group_code` | `templates/v1.py:158` | `"seed_group_code": request.seeds.get("seed_group_code"),`（`take_samples` 写 `user_statistics` 表，`V1` 确实调 `take_samples`，`user_info.py:26-31`） | 无 |
| `seed_group_code` | `depends/packages/public.py:230` | `items.request['seed_group_code']` | 无 |
| `$config` | — | 不读 | 无 |

`download` 结构（`user_info.py:77-90`）：两段 GET（`APIS.user_info_web`、`APIS.user_info_api`），`pass_code: [404]`，`headers` 是 `{'user-agent': 'user_agent.chrome'}` 字面量；`url` 取的是 `templates/v1.py:50-51` 的 `APIS.user_info_web = 'https://www.roblox.com/users/{user_id}/profile'`、`user_info_api = 'https://users.roblox.com/v1/users/{user_id}'`，`{user_id}` 是**下载 URL 模板占位符**，由 `config2request` 用 seeds 渲染（`lego/packages/make_request.py:18-24`）。所以 `user_id` 是硬依赖。

`parse`（`user_info.py:93-158`）：xpath 规则（`:95-101`）+ `mapping: {"data_from": {"default": f"{self.batch_id}"}}`（`user_info.py:133-137`）；第二段 json 规则（`:145-148`）+ 同样的 `data_from` mapping（`user_info.py:153-157`）。**parse mapping 用 `f"{self.batch_id}"`，是 Python 侧的 `self.batch_id`，不渲染种子。**

`events`：`after_request` → `scripts.is_success`（`__pre_scripts__` 里 `user_does_not_exist = response.status_code == 404`，match 读 `response.request['user_id']`）；`before_request` → `self.custom_put_seeds`（读 `request.seeds.get("user_id")`；为空则 `take_samples` 撞库，`templates/v1.py:132-193`，会用 `{**request.seeds, "user_id": tag}` 写新 seeds）。**无 `factory`、无 `int::`/`eval::`。**

`pipline`（`user_info.py:160-172`）：`engine: "eskafka"`，`row_keys` 含 `batch_id`，`topic: "es_" + self.Tables.user_info`，`factory` 里 `items[fields] = items.request[[*fields]]` 读 `items.request`（即 seeds）取 `batch_id` 等；`success: True`。

> ⚠️ **`user_id` 的种子来源是 `take_samples` 撞库，不是平台字段配置**：`custom_put_seeds`（`user_info.py:26-31`）在 `request.seeds.get("user_id")` 为空时调 `take_samples`，后者用 `{**request.seeds, "user_id": tag}`（`templates/v1.py:190`）自己造 `user_id` 并 `self.put_seeds`。也就是说**这个分组即使平台字段配置为空，`user_id` 也能被撞库注入**，但注入的 seeds 是 `{**request.seeds, "user_id": tag}` —— 即原始 seeds 里有的键会一并带过去（包括 `seed_group_code`、`batch_id`、`data_from` 等）。**这也是为什么本分组必须配 `seed_group_code`**：`take_samples` 的 `put_log(topic=user_statistics, msg={... "seed_group_code": request.seeds.get("seed_group_code"), ...})`（`templates/v1.py:158`）写 `seed_group_code`，如果原始 seeds 不带，这一列就是 `None`。

`seed_group_code` 还出现在 `templates/v1.py:158` 的 `put_log` 写 `user_statistics` 表，分组 4 的 `msg_types` 声明了 `webscraping_gaming_roblox_user_statistics_daily`，所以这条是**实际输出字段**，不是瞎配。

### 建议字段清单

```json
[
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "batch_id", "fieldAliasName": ""}
]
```

### 逐项动作

| fieldName | fieldAliasName | 动作 | 原因与依据 |
| --- | --- | --- | --- |
| `seed_group_code` | `""` | **新增** | `AUTO_TOPIC=True` 继承（`templates/v1.py:30`）+ `add_seed_group_code_2_items`（`depends/packages/public.py:230`）+ `take_samples` 写 `user_statistics` 表时 `request.seeds.get("seed_group_code")`（`templates/v1.py:158`）。分组 4 的 `msg_types` 明确包含 `webscraping_gaming_roblox_user_statistics_daily`，不配就是 `None`。当前配置为空 |
| `batch_id` | `""` | **新增（建议）** | `user_info.py:71-73` 的 init mapping `{"factory": lambda x: self.batch_id}` 兜底；`user_info.py:167` 的 `row_keys` 含 `batch_id`；`user_info.py:163` 的 `fields` 里有 `batch_id`。属可选加固；种子表有 `batch_id` 列 |
| `user_id` | — | **不加** | `user_info.py:27` 的 `custom_put_seeds` + `take_samples` 自己撞库注入；`download` URL 模板 `{user_id}`（`templates/v1.py:50-51`）由撞库后的 seeds 提供。种子表的 `user_id` 列是通用预留列（见待确认 2），**不建议**用它给本分组供数，除非确认该列在 `gaming_roblox_base_seed_fdc` 里对本分组有值 |
| `data_from` | — | **不加** | `user_info.py:133-137`/`153-157` 的 parse mapping 用 `f"{self.batch_id}"`（Python 侧），不渲染 seeds 键；`user_id` 的 `custom_put_seeds` 也不读 `data_from`。种子表有 `data_from` 列但本分组不消费 |
| `ct` | — | **不加** | 本分组不读 `ct`；`templates/v1.py:158-160` 的 `take_samples` 写 `user_statistics` 的 `ct` 是 `time.time_ns()`，不是种子字段 |
| `keyword` / `config` / `gen_uuid` / `host_ip` / `modify_at` / `flag` / `hour_flag` | — | **不加** | `user_info.py` V1 不读；平台维护列。`parse.rules` 的 `username`/`display_name`/`is_premium`/`created`/`is_banned` 等是业务输出（`user_info.py:125-147`），不是种子字段 |

### 可直接用于 batchEditSeedField 的 fields 数组

```json
[
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "batch_id", "fieldAliasName": ""}
]
```

---

## 待确认事项

1. **分组 1 到底跑哪个 spider**（最高优先）：`Premium`（`user_info.py:175-330`，`init.engine = doris`，`path` 选 `gaming_roblox_user_id_daily_fdc` 的 `user_id, batch_id, data_from`）与 `Premium_new`（`user_info.py:332-539`，`init.engine = seeds_group` 且无 mapping）。若跑 `Premium`，平台种子字段配置对该分组**完全无效**（种子来自 doris SQL，不走 `seeds_group`）；若跑 `Premium_new`，`seed_group_code`/`batch_id`/`data_from` 三个字段才直接生效。**先向项目负责人（`docs/Roblox_OPS.md` §1.1 的 开发负责人）确认，再决定是否提交分组 1 的字段。** 另外 `Premium` 的 `init` SQL 写死 `batch_id like '{self.batch_id}%'`，也要确认 `self.batch_id` 的来源（`BATCH_ID_ALIAS` 缺省 → `from_settings('batch_id')`，`depends/templates/v1.py:457-466`）。

2. **种子表的 `user_id` 列有没有对本分组的值**：`gaming_roblox_base_seed_fdc` 的 `user_id` 列（varchar，无注释）在 4 个分组里只有分组 4 `V1` 的 `download` URL 模板和 `user_info.py:27` 的 `custom_put_seeds` 会读，但那条路径是"读不到就撞库"的兜底（`user_info.py:27-31`）。如果该列在表里为空（无值），平台字段配置加不加 `user_id` 都一样渲染成 `""`。**需要确认该列在 `gaming_roblox_base_seed_fdc` 里的实际取值和用途**（很可能是通用预留列或其它项目共用列）。本方案的处理：**本次不加 `user_id`**；若确认该列有值且想省撞库，再加。

3. **分组 4 的 `data_from` 是否也该加**：`user_info.py:133-137`/`153-157` 的 parse mapping 用 `f"{self.batch_id}"` 直接把 `data_from` 设成 batch_id，不读 seeds 键；但 `parse.mapping` 的值是 Python 字符串 `f"{self.batch_id}"`，不是 `{data_from}` 占位符 —— 所以现在配不配 `data_from` 对这条路径无影响。若下游或种子表对本分组有 `data_from` 需求，需确认是平台字段配置供数还是代码改写。本方案**不加**。

4. **`ct` 要不要在分组 2 之外也补**：分组 2 当前配了 `ct`（spider 不读），分组 1/3/4 为空。`ct` 是平台通用时间列，配了不影响 spider（没人读），不配也可能被平台按默认处理。**建议统一**：要么都给这 4 个分组配上 `ct`（和分组 2 现状一致、便于平台/下游按列约定消费），要么都不配（只留 spider 真读的）。本方案按"net-change 最小"原则：分组 2 保留，其余不主动加；待平台负责人确认口径后再统一。

5. **`keyword` 字段在分组 3 的值从哪来**：分组 3 的当前配置为空，`game_serch.py:46-58` 的 doris 种子来源被注释（原 `select keyword from webscraping_seed.gaming_roblox_keywords_hourly_fdc`），`docs/Roblox_OPS.md` §3.3.2 也记"种子: `gaming_roblox_keywords_hourly_fdc`（代码注释引用）"。这意味着**当前 `keyword` 可能不是从 `gaming_roblox_base_seed_fdc` 的 `keyword` 列来**。若实际种子表是 `gaming_roblox_keywords_hourly_fdc`，那本方案给分组 3 配 `keyword` 要配合确认"这个分组的种子表到底是哪张"。**brief 给的种子表 `gaming_roblox_base_seed_fdc` 有 `keyword` 列，本方案据此推荐 `keyword`；但这条依赖必须在平台确认后才能落地。** 若种子表确实不是 `base_seed_fdc`，`keyword` 字段配置可能无效。

6. **字段配置是覆盖还是合并**：`国内采集平台种子分组字段配置流程.md` 只验证过单分组新增 2 字段可回读（`ct`、`seed_group_code` 那一次），`batchEditSeedField` 是全量覆盖还是增量合并没有验证。**本方案落地时，先挑分组 3（只加 3 个字段）做单变量提交 + `getSeedFields` 回读**，确认无副作用，再推其它分组。

7. **`schedule_run_flag = 0` 的分组 1 是否要现在改**：分组 1 调度停用中。若确认它是 `Premium`（doris 种子），本次不要提交字段；若确认是 `Premium_new` 且将来要启用，再一起提交。

8. **`spiders/game_list.py:447-449` 的调试 pipline**：`{'engine': lambda items: print(items)}` 未包裹在注释里（HEAD 内代码），属调试残留，它不读 seeds、本方案不动；但在 `pipline` 里每次都会 `print(items)`。如要清理需另开任务，**不在本方案范围**（只读分析，未建议改代码）。

---

## 附：核对方法与只读检查

- 未执行平台接口调用、未写数据库、未修改任何爬虫代码、未 commit 或 push；结论均来自静态阅读工作区代码与 brief 数据。
- 关键框架行为依据：
  - `D:/envs/lego_312/Lib/site-packages/lego/core/spider/deploy.py:220`：`make_seeds` 用 `seeds.get("$config", 0)` 选配置段；`:274-300`：`make_request` 用 `make_request.config2request(config=..., base=__env__['seeds'], ...)`。
  - `D:/envs/lego_312/Lib/site-packages/lego/packages/make_request.py:5-25`：`config2request` 用 `render_template(..., errors='fill', null="convert")`，缺字段渲染成空字符串。
  - `D:/envs/lego_312/Lib/site-packages/lego/core/spider/deploy.py:410-415`：parse 的 `mapping` 用 `universal.render_template(mapping, response.request.seeds, errors="fill", null="convert")`。
  - `D:/envs/lego_312/Lib/site-packages/lego/utils/universal.py:132-230`：`render_template` 的 `format(**base)` 与 `errors='fill'` 时 `base.setdefault(e.args[0], "")`。
  - `D:/envs/lego_312/Lib/site-packages/lego/utils/universal.py:1081`：`process_dict_objects` 里 `value = obj.get(field_name, default)` —— 种子已有键优先于 `init.mapping` 默认值（这决定了"配平台字段后以表行为准，`init.mapping` 只补缺"）。
  - `D:/envs/lego_312/Lib/site-packages/depends/packages/storage.py:185-196`：`AUTO_TOPIC` 依赖 `seed_group_code`；`:262-263` `assert _topic`。
  - `D:/envs/lego_312/Lib/site-packages/depends/packages/public.py:223-242`：`add_seed_group_code_2_items` 从 `items.request['seed_group_code']` 取。
  - `D:/envs/lego_312/Lib/site-packages/depends/templates/v1.py:470-478`：`put_batch_id` 在 `before_put_seeds`/`before_save_status` 给 seeds 打 `batch_id`。
  - `D:/envs/lego_312/Lib/site-packages/depends/packages/make_seeds.py:1444-1445`：`from_seeds_group` 注入 `mapping['$queue_id']`；`:1462-1463`：`from_doris` 时 `init_kwargs.setdefault('seed_group_code', seeds_queue.queue_id)`。
  - `D:/envs/lego_312/Lib/site-packages/lego/core/spider/deploy.py:198-203`：`init.engine` 的字符串值交给 `make_seeds.load_engine`；`depends/packages/make_seeds.py:1367-1376` 的 `make_seeds_by_seeds_group` 会把它变成 `getattr(spider, 'from_<engine>')`，而 `depends/templates/v1.py:173-179` 已经把 `from_seeds_group` 接回 `_make_seeds.from_seeds_group`。
- 平台字段配置流程与已验证边界见 `acquisition/国内采集平台种子分组字段配置流程.md`；本文新增动作未在平台实测。
- `docs/Roblox_OPS.md` 提供 spider 与调度的对应（§2.3、§3.2、§3.3、§3.4），与本方案结论一致（会员信息=`user_info.Premium` 系列、搜索=`game_serch.V1`、用户信息=`user_info.V1`、游戏列表=`game_list.V1`）。
