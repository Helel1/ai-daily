# 第 10 章 Depends 的业务组件和存储

安装包根目录：`D:/envs/lego_312/Lib/site-packages/`
版本：`lego-swa 2.3b70`（`lego_swa-2.3b70.dist-info`）、`depends-swa 2.3b43`（`depends_swa-2.3b43.dist-info`；`depends/VERSION` 内容为 `2.3.beta43`）。

本章范围：`depends/packages/` 下全部 `.py`，含子目录 `downloader/`。全部文件逐行静态读取至 EOF，未导入执行、未访问外部服务、未做任何修改。文中出现的“事实”均来自源码，“待测假设”需运行验证。为避免泄漏，本章不复述 `depends/settings.py` 中的真实主机地址、`SECRET_KEY`、示例 webhook 等凭证原文，只描述其存在位置与信任边界含义。

---

## 10.1 这个包在系统中的位置

`depends` 是“采集平台业务层”，`lego` 是“框架层”。`depends/packages/` 是业务组件层，向上被 `depends/templates/v1~v5.py`、`depends/utils/*` 调用，向下依赖 `lego` 基础设施（Kafka、Redis 队列、ES、COS、Client sockets）与 `depends/libs/*`（`factory`、`network`、`queues`、`log`）。

全量文件 13 个、共 3657 行：

| 相对路径（相对 `depends/`） | 行数 | 职责一句话 |
|---|---|---|
| `packages/__init__.py` | 6 | 空包标记 |
| `packages/db.py` | 90 | ES / Doris 取数门面（`fetch_many` / `fetch_one` / `iter_data`） |
| `packages/db_platform.py` | 286 | 数据基础平台 HTTP 接口封装（doris→kafka、doris→cos、元数据、topic 状态、表锁、清洗任务状态） |
| `packages/downloader/__init__.py` | 10 | 空包标记 |
| `packages/downloader/xposed_rpc.py` | 154 | 基于 Redis 队列 + 外部 RPC 执行器的下载器 |
| `packages/logs.py` | 118 | 日志/请求记录/历史记录写 Kafka |
| `packages/make_seeds.py` | 1275 | 种子初始化引擎全家桶（kafka / cos / sql / doris / 分组 / 实时清洗） |
| `packages/makeup_task.py` | 217 | 补爬任务管理器 |
| `packages/notice.py` | 73 | 告警分发（slack / sms / 微信）+ 告警留痕 |
| `packages/public.py` | 232 | 元数据→mapping、topic 消费等待、种子表加锁、seed_group_code 注入 |
| `packages/reporting.py` | 755 | 状态上报管理器（指纹、队列统计、种子分组终态） |
| `packages/storage.py` | 279 | `items2kafka`：字段清洗 → 主键 → 版本化消息体 → Kafka |
| `packages/tls.py` | 163 | 随机 TLS 指纹注入到请求 |

依赖方向（静态阅读所得）：

```
depends/templates/v1.py  ──┬─> packages.storage.items2kafka
                           ├─> packages.logs.put_log
                           ├─> packages.make_seeds.*
                           ├─> packages.makeup_task.MakeupTaskManager
                           ├─> packages.public.(add_seed_group_code_2_items, lock_table)
                           └─> packages.reporting.ReportingManager
packages.*  ──> depends.libs.{factory, network, queues, log}  ──> lego.*
packages.db, packages.tls ──> depends.libs.factory.default_elasticsearch / db_platform
packages.make_seeds ──> depends.libs.queues.SeedsQueue(Group) + lego.packages.*
```

---

## 10.2 `packages/__init__.py`（6 行）

只有编码头与作者注释（`packages/__init__.py:1-6`），无可执行语句。**它是一个纯粹的包标记文件**，不导出任何符号。因此 `from depends.packages import db_platform`（`db.py:15`、`public.py:19`、`make_seeds.py:32`）这种写法依赖 Python 的子模块导入语义，而不是 `__init__` 的再导出。

维护含义：新增业务模块无需改此文件；反之，如果有人期望 `depends.packages` 有聚合导出（比如 `depends.packages.items2kafka`），会直接失败。

---

## 10.3 `packages/db.py`（90 行）——取数门面

### 10.3.1 `fetch_many`（`db.py:18-43`）

```python
def fetch_many(sql, source=None, retry=-1) -> Iterator[Dict[str, Any]]:
    if retry == -1:
        _retry = itertools.repeat(retry)
    else:
        _retry = range(retry)
    source = source or "es"
    if source == "es":
        es = factory.default_elasticsearch
        for rows in es.run_sql(sql):
            for row in rows:
                yield row
    else:
        for row in db_platform.query_doris_data(sql):
            yield row
```

关键事实：

1. **`retry` 参数是死参数**。`_retry`（`db.py:27-30`）构造后从未被引用，两个分支都不用它。`db.py:24` 的 docstring 声称“重试次数，-1 表示无限重试”，与实现不符；`db.py:41` 的注释“doris 数据源重试由 `db_platform.query_doris_data` 内部处理”也不成立——`query_doris_data`（`db_platform.py:144-166`）只调用一次 `network.ac_platform`，重试完全依赖 `network.ac_platform` 的默认 `retry=-1`（`libs/network.py:189`、`256-303`）。也就是说：**ES 源完全没有重试，Doris 源的重试来自 HTTP 层无限重试**。
2. ES 分支的 `for rows in es.run_sql(sql)`（`db.py:36`）说明底层返回的是“分页批次”，函数把它压平成逐行。异常处理全部缺失——`es.run_sql` 抛错会直接冒泡到调用方生成器。
3. 这是一个生成器，**任何调用方不消费就不会发起请求**，这一点对 `fetch_one` 的语义至关重要。

### 10.3.2 `fetch_one`（`db.py:46-55`）

`return next(fetch_many(sql, source, retry), {})` —— 取第一条，空结果返回 `{}`。副作用：只消费一行的生成器被丢弃，ES 侧已取到的分页其余行被丢弃；且生成器被 GC 时若未被 `close()`，`finally` 类清理不会在同栈执行。这是“取首行”模式的固有代价，注释（`db.py:53`）已说明返回空字典而不是 `None`。

### 10.3.3 `iter_data`（`db.py:58-89`）

```python
if source == 'doris':
    count_sql = f"select count(1) as cnt from ({sql}) t"
    result = fetch_one(count_sql, source='doris')
    cnt = result['cnt']                      # KeyError 会记日志后 re-raise
    if cnt <= 100000:
        for row in fetch_many(sql, source='doris'): yield row
    else:
        for rows in from_one_data(cos=factory.cos, path=sql,
                                  history={"start_at": int(time.time() * 1000)}):
            for row in rows: yield row
else:
    for row in fetch_many(sql, source='es'): yield row
```

关键事实与边界：

- 阈值硬编码 `100000`（`db.py:79`）：小结果集走在线查询，大结果集改走 **doris→COS 导出后从 COS 读**（`lego.packages.make_seeds.from_one_data`，见 `lego/packages/make_seeds.py:578`）。
- 注意第 84 行把 **SQL 本身当作 `path`** 传给 `lego.packages.make_seeds.from_one_data`。对照本包自己的同名实现（`packages/make_seeds.py:454`），那里的 `path` 就是 SQL，语义一致；这是一个“约定式重载”的参数名，容易误读。
- `history={"start_at": ...}` 是一次性的、不落盘的字典，**不会产生断点续投能力**：每次调用都会重新提交导出任务。真正的断点续投需要调用方自带持久化 history（见 10.6 `from_one_data`）。
- 错误路径：`result['cnt']` 缺失时 `logger.error` 打印 `result` 全文后 `raise`（`db.py:72-77`）。日志里会带出整段平台响应，属于“可观测性 vs 敏感信息”的权衡点。
- 空 SQL / 非 SELECT 语句不会有静态校验，只会在平台侧报错，再被 `fmt_res_for_db_platform` 的 `assert ... code in passcode` 变成 `AssertionError`（`libs/network.py:77-83`）。

### 10.3.4 调用方

- `packages/tls.py:48-52`：`db.fetch_many(sql=..., source='doris')`，并 `list()` 物化。
- `depends/utils/track.py:328`：同样只用 `fetch_many`。
- `iter_data` 在本安装树中**没有实际调用方**（`depends/utils/tracking_integration.py:211`、`tracking_manager.py:305` 里都是被注释掉的埋点名）。→ 结论：`iter_data` 是提供给使用方脚本的公共 API，若在平台外被使用，其阈值与大结果集路径缺少回归覆盖。

---

## 10.4 `packages/db_platform.py`（286 行）——数据基础平台客户端

### 10.4.1 统一形态

整个文件是同一模板的重复：组装 `tag` + `body`/`params`，交给 `network.ac_platform`，并用 `fmt_res_for_db_platform(passcode)` 校验响应 `code`。函数与 tag 一览：

| 函数 | 行号 | tag | 载荷 |
|---|---|---|---|
| `submit_doris2kafka` | 16-47 | `SUBMIT-DORIS-2-KAFKA` | JSON body（`exportSql`/`important`/`topics`/可选 `seedGroupCode`） |
| `query_doris2kafka` | 50-64 | `QUERY-DORIS-2-KAFKA` | params `task_id` |
| `delete_doris_data` | 67-85 | `DELETE-DORIS-DATA` | JSON list of topics |
| `delete_topics` | 88-106 | `DELETE-TOPIC` | JSON list of topics |
| `submit_doris2cos` | 109-124 | `SUBMIT-DORIS-2-COS` | SQL 原文（bytes） |
| `query_doris2cos` | 127-141 | `QUERY-DORIS-2-COS` | params `taskId` |
| `query_doris_data` | 144-166 | `QUERY-DORIS-DATA` | SQL 原文（bytes），生成器 |
| `query_metadata` | 169-181 | `QUERY-METADATA` | params `tableName`，passcode `(0,150012)` |
| `query_topic_status` | 184-231 | `QUERY-TOPIC-STATUS` | params `bizCode`/`groupId`/`topic` |
| `query_cycle_task_status` | 234-249 | `QUERY-CYCLE-TASK-STATUS` | dict body |
| `aquire_lock_for_table` | 252-282 | `ACQUIRE-LOCK-FOR-TABLE` | JSON body，passcode `None` |

### 10.4.2 值得注意的实现细节

**(1) topic 命名规则（`db_platform.py:29-31`）**

```python
if not topic: topic = f'{secrets.token_hex(8)}-{time.time_ns()}'
topic = f'ws_exp_{topic.ljust(36, "0")}'
```

- 未指定 `topic_prefix` 时用“随机 hex + 纳秒时间戳”生成，天然隔离；
- `ljust(36, "0")` 是**右填充**（不是 `rjust`），且不截断——超长前缀不会被裁剪。这与 `from_doris` docstring 里“固定格式 `ws_exp_{topic_prefix.ljust(36,'0')}`”一致（`make_seeds.py:658`）。
- 潜在坑：`ljust` 不截断意味着超过 36 字符的前缀会原样进入 topic 名，平台侧对 topic 长度/字符集的约束（例如是否允许大写、点号）在本仓库内无法静态确认 → 待测假设。

**(2) `query_doris_data` 是生成器 + 一次性 HTTP（`db_platform.py:144-166`）**

`resp['data']` 缺失时记日志并 `raise`。注意：函数体里 `resp` 已经拿到完整响应，**没有分页/流式**，所以“逐行 yield”只节省下游内存，不节省上游。大结果集必须走 `submit_doris2cos` / `submit_doris2kafka`（`db.py:79-86` 与 `make_seeds.from_doris` 正是这么做的）。

**(3) `query_topic_status` 的语义（`db_platform.py:184-231`）**

- 前缀补全：`if not topic.startswith(prefix): topic = prefix + topic`（`197-198`），默认 `prefix='es'`，即“传裸 topic 名会自动补 `es`”。这与 `storage.items2kafka` 里 `if path.startswith('es_'): path = path[3:]`（`storage.py:192-193`）是**两套不同方向的前缀约定**，是历史包袱，改名前必须同时看这两处。
- `bizCode` 硬编码为 `'webscraping'`（`204`）。
- 完成判定：`"completed" if response['total'] == response['success'] else "running"`（`221`）。**没有 `failed` 状态**：只要有失败消息，`total != success` 就永远显示 `running`，于是 `public.wait_for_consumer` 会一直等到 `pending == 0` 才退出（`public.py:145-148`），并不会因为失败而提前结束。这是一个重要的语义边界。
- 依赖字段 `total/success/pending`（`222-224`），任一缺失即 `KeyError` 并 re-raise（`226-231`）。

**(4) `aquire_lock_for_table` 的 `passcode=None`（`db_platform.py:281`）**

`fmt_res_for_db_platform(None)` 生成的校验函数里 `passcode is not None and ...`（`libs/network.py:80`）恒为 `False`，因此**任何 code 都被接受**，包括“加锁失败”。加锁是否成功要由调用方自己看 `code`——`public.lock_table` 正是这么做的（`public.py:198-207`）。这是有意的设计（否则失败即抛错，无法进入重试循环），但非常容易被误用：**任何直接用 `aquire_lock_for_table` 而不检查 `code` 的代码，都会把“没拿到锁”当成“拿到了”**。

**(5) 函数名拼写**：`aquire_lock_for_table`（`db_platform.py:252`）拼写为 `aquire`，调用方 `public.py:189` 跟着这个拼写。属于既成事实，重命名需要跨包同步。

**(6) 文件末尾 `if __name__ == '__main__': print(query_topic_status("2023-01-00"))`（`284-286`）**：调试残留，会真实请求平台。对维护者的含义：这个模块“可独立运行做冒烟”，但同时也意味着任何 `runpy`/`python -m` 方式误触发都会打真实接口。

### 10.4.3 上游/下游

- 上游：`packages/db.py`、`packages/public.py`、`packages/make_seeds.py`、`depends/utils/curl2spider.py:14`（只用 `query_metadata`）。
- 下游：`depends/libs/network.py::ac_platform`（`186-303`）。该函数的关键行为（影响本文件所有调用）：
  - 主机选择：`$is_qa` → qa，`$is_dev` → dev，否则按 `USE_PRIVATE` 选 intranet/extranet（`network.py:222-231`）；intranet 是**列表随机挑一个**（`213-215`）。
  - 超时阶梯：30s → 120s → 300s 后封顶 300s（`network.py:23-30`、`265`）。
  - `retry=-1` 时无限重试，退避 `min(30*(n+1), 600)`（断言失败）或 `min(5*(n+1), 300)`（其他异常）（`network.py:286-294`）。
  - `code:505` 被特判为 **OAuth token 过期 → 刷新后重试**（`network.py:282-285`）。
  - 因此：**`db_platform` 的所有函数都是“可能永远不返回”的**。任何“提交任务后必须继续推进”的流程，都要像 `make_seeds.from_doris` 那样自己维护状态机，而不能指望调用超时。

---

## 10.5 `packages/downloader/` —— 外部执行器下载器

### 10.5.1 `downloader/__init__.py`（10 行）

纯空包标记（`1-10`），只有文件头与 `if __name__ == '__main__': pass`。**不导出 `XposedRpcDownloader`**，使用方必须写全路径 `depends.packages.downloader.xposed_rpc.XposedRpcDownloader`（`depends/utils/tracking_manager.py:247` 里正是全路径字符串）。这是有意的“按需加载”设计。

### 10.5.2 外部下载执行器

`xposed_rpc.py` 将请求交给独立执行器并等待结果。定位问题时应分别观察入队、外部消费、结果关联和超时。
## 10.6 `packages/logs.py`（118 行）——写日志/记录

### 10.6.1 `put_log`（`20-51`）

薄封装：`if not (msg and topic): return`（`40-41`）后直接转 `storage.items2kafka`。所有 `**kwargs` 原样透传，因此 `$TOPIC`、`$AUTO_TOPIC`、`batch_size`、`timeout` 等全部可达（这是模板 `v1.put_log` 注入 `$TOPIC`/`$AUTO_TOPIC` 的通道，见 `templates/v1.py:173-187`）。

两个短路点值得注意：
- `msg` 为空（`{}`/`[]`/`None`）直接返回，**不会产生任何日志**，排查“为什么没数据”时要先想到这一层。
- `topic` 为空直接返回，不会 fallback 到 `$TOPIC`。

### 10.6.2 `record_history`（`54-86`）

```python
kwargs.setdefault('$TOPIC', 'es_platform_ac_init_log')     # 66
batch_id_value = str(datetime.date.today())                # 68
if this is not None and hasattr(this, 'batch_id'):
    batch_id_value = this.batch_id or batch_id_value       # 69-70
put_log(msg={...}, topic="platform_ac_init_log", miss_ok=True, **kwargs)   # 71-86
```

- 字段映射：`history['queue_name'] → target`、`start/total/success/update/finish/history` 一一改名，并追加 `modify_at`（`81`）。
- `$TOPIC` 的默认值是 `es_platform_ac_init_log`（`66`），而 `storage.get_topic` 对 `path in ("platform_ac_request_log","platform_ac_init_log")` 有**特殊分支**（`storage.py:175-176`）会无视 `$TOPIC` 直接拼成 `es_webscraping_platform_ac_log_vdi_{env}`。两者叠加的含义：`record_history` 的 `$TOPIC` 实际上只是兜底，真正决定 topic 的是 `path`。
- `hasattr(this, 'batch_id')` 的防御（`69`）说明历史上有对象没有该属性导致 `AttributeError`——这是“已修过的坑”，不要回退。

### 10.6.3 `record_ac`（`89-118`）

```python
try:
    if isinstance(body, bytes): body = body.decode()
    elif isinstance(body, dict): body = json.dumps(body, ensure_ascii=False)
except Exception as e:
    logger.error(...); body = base64.b64encode(...).decode()      # 91-97
data = {'api_tag','start_time','end_time','result','error','body','env_tag','batch_id'}
if result:
    if hasattr(result, 'status_code'): data['response_status'] = result.status_code
    if hasattr(result, 'text'): data['result'] = result.text       # 108-113
put_log(topic='webscraping_platform_depends_acq_api_record', msg=data, **{'$TOPIC': TOPIC})  # 114-118
```

- `env_tag` 实际接收的是 `api_key` 参数（`105`），**参数名与字段名语义不一致**，阅读配置时容易误解。
- `batch_id` 用 `lego.batch_id.daily()`（`106`），而 `record_history` 用 `date.today()` 或 `this.batch_id`——两套批次口径。
- 注意 `data['result']` 会被 `result.text` **覆盖**（`113`），原始 `result` 参数值（可能是布尔/状态码）丢失。若下游按“result 是 bool”解析，会得到字符串。
- `body` 落到 Kafka 后**没有长度截断**：大响应体会整段落库。这是存储成本的隐性来源（见 10.13 优化候选）。

---

## 10.7 `packages/make_seeds.py`（1275 行）——种子初始化引擎

本包最重的文件。结构：`from_kafka`（56-451）→ `from_one_data`（454-582）→ `from_sql`（585-635）→ `from_doris`（638-861）→ `from_doris_by_cycle`（864-957）→ `from_kafka_by_cycle`（960-1014）→ `from_seeds_group`（1017-1247）。

先看文件级约定：

```python
class MakeSeedsInitError(Exception):
    """init 阶段致命错误，主流程不应重试"""
    fatal = True                                          # 36-38

def _signal_init_failure(history, reason):                # 41-48
    if history is not None:
        history['init_failure_msg'] = reason
        if not isinstance(history.get('task_queue'), SeedsQueue):
            G['$InitFailure'] = reason
    else:
        G['$InitFailure'] = reason
    logger.error(reason)

KAFKA_WATERMARK_RETRY_MAX_SECONDS = 3600                  # 52
KAFKA_WATERMARK_RETRY_INTERVAL_MINUTES = 5                # 53
```

`_signal_init_failure` 是一个**双通道信号**：写 `history['init_failure_msg']`（会被上报模块读到并作为终态上报，见 `reporting.py:403-405`、`490-493`），同时写全局 `G['$InitFailure']`。例外条件 `not isinstance(history.get('task_queue'), SeedsQueue)`（`44`）意味着：当历史上挂着 `SeedsQueue` 实例时不写全局变量——因为分组场景要按子队列独立判定，不能互相污染。这个区分是理解整个文件错误传播的钥匙。

`MakeSeedsInitError.fatal = True` 在文件内**没有被 `raise`**，只在语义上标记“这类错误不要重试”。搜索本树可见其上游依赖通过 `fatal` 属性决定不重试 → 属约定式契约（详见 10.14 待测假设）。

### 10.7.1 `from_kafka`（56-451）

内部辅助函数（全部闭包，捕获 `path/group_id/consumer/partitions`）：

| 辅助 | 行号 | 作用 |
|---|---|---|
| `_to_positive_timeout` | 88-93 | 非法/非正 timeout 归一到 5 |
| `_next_poll_timeout` | 95-102 | 空轮询自适应放大，上限 `min(base*3, 30)` |
| `_partition_offsets` | 104-124 | 取 committed / position；committed 异常单独保存 |
| `_safe_commit` | 126-162 | 仅当 position 相对 committed 前进才 `commit(asynchronous=False)` |
| `loads_data` | 164-171 | 坏消息返回 `{}` 并 warning |
| `init_partitions` | 173-187 | 无限重试拉元数据直到 topic 可用 |
| `_ensure_breakpoint_offsets` | 189-197 | 初始化 `G['$BreakPointOffset']`，缺失分区填 -1 |
| `_refresh_partitions` | 199-218 | 分区集合变化时刷新（`assign` 模式下重新 assign） |
| `_topic_watermark_total` | 220-231 | Σ(hi-lo)，异常分区跳过 |
| `_breakpoint_consumed_total` | 233-246 | Σ(breakpoint_offset+1) 及有效分区数 |
| `is_finished_consumption` | 248-316 | 核心完成判定 |
| `get_data` | 318-330 | 过滤断点 + `stage_pending_breakpoint` |
| `empty_offset_commit` | 332-334 | 空轮询时尝试提交 |

**初始化段（336-358）**：

```python
group_id = group_id or f'expr_seed_group_{uuid.uuid4()}'
base_timeout = _to_positive_timeout(timeout, default=5)
consumer = factory.get_kafka_consumer(**{
    'group.id': group_id,
    'auto.offset.reset': auto_offset_reset,
    'max.poll.interval.ms': 12 * 3600 * 1000,       # 12 小时
    **(consumer_options or {}),
})
partitions = init_partitions()
_ensure_breakpoint_offsets()
G['$KafkaWatermarkTotal'] = _topic_watermark_total()
```

`max.poll.interval.ms = 12h`（`343`）是为了容纳“单批处理很慢”的场景；`consumer_options` 可以覆盖它（`344` 在后）。

**主循环（360-451）**的行为矩阵：

- 有数据 → `SimpleItems(data).modify(fields, mapping, filters)` → `yield rows.data` → `_safe_commit(reason="data_consumed")`（`379-385`）。**关键顺序**：先 `yield` 给上层投放，再提交 offset。上层投放失败会抛异常跳出循环，此时 offset **未提交**，下次重投 → 这是“至少一次”语义的来源。
- 无数据 → `empty_rounds += 1`；`empty_offset_commit()`（`389-390`）；每 10 轮打一次节奏日志（`391-396`）。
- `is_wait` 为可调用对象（`398-414`）：`is_wait()` 为真则 `continue`（等待生产者），为假则判断 `is_finished_consumption()`，完成则 **更新 `G['$KafkaWatermarkTotal']` 并 `return`**。`from_doris` 正是靠这个回调在导出任务结束后收口（`make_seeds.py:670-682`、`779`）。
- `is_wait` 为真值常量（`416-418`）：永远 `continue`，即“常驻消费者”。
- 两者皆否（`420-433`）：完成则 return；否则打“正在消费”并继续。

**完成判定 `is_finished_consumption`（248-316）是本文件最需要理解的逻辑**：

```python
committed = committed_offsets.get(p) / position_offsets.get(p)
if committed 有效: effective = committed
elif position 有效: effective = position; fallback_by_position = True
else:  # 双无效
    if hi > lo: invalid_count += 1; lag += hi - lo
    else:       empty_invalid_count += 1        # 空分区不阻塞
    continue
lag += max(hi - effective, 0)
...
return lag <= 0 and invalid_count == 0
```

- 双无效分区的处理（`282-292`）是有意为之：注释 `284-285` 明确说明“空分区即使无有效位点，也不应导致永不完成”。这是**修过的死锁**（否则新建 topic 的空分区会永远卡住）。
- 分区不存在（`UNKNOWN_TOPIC_OR_PART`）时置 `need_refresh_partitions` 并在循环后 `_refresh_partitions(...)` 且**返回 False**（`304-306`）——即“刷新一次，本次不算完成”，避免刚建分区就误判结束。
- 整体 `except cimpl.KafkaException` → warning + `return False`（`314-316`）：**任何 Kafka 异常都表现为“未完成”**，即保守地继续等。

**断点续投（318-330 + `lego/utils/seed_breakpoint.py`）**

```python
offset = msg.offset()
p_key = f"{msg.topic()}_{msg.partition()}"
breakpoint_offset = G.get("$BreakPointOffset", {}).get(p_key)
if offset > breakpoint_offset:            # 注意：breakpoint 为 None 时此处 TypeError
    _data.append(loads_data(msg)); _offsets[p_key] = offset
if _offsets: stage_pending_breakpoint(_offsets, len(_data))
```

- `_ensure_breakpoint_offsets`（`189-197`）保证 `partitions` 内的每个分区都有 `-1` 兜底，所以正常路径不会出现 `None`；但**若 `_refresh_partitions` 新增了分区而 `_ensure_breakpoint_offsets` 未被调用**（`208-209` 中有调用，OK）或外部直接篡改 `G['$BreakPointOffset']` 为非 dict（`190-193` 有重置保护），仍可能 `TypeError`。属“已被防御但依赖调用顺序”的脆弱点。
- `stage_pending_breakpoint`（`lego/utils/seed_breakpoint.py:18-25`）只是**暂存**，真正推进要等 `commit_pending_breakpoint_if_put`（同文件 `28-43`），即“非空 put 之后才推进断点”。这就是“消费成功但投放为空（全被去重）”时断点仍然推进的设计，注释 `32-34` 已说明。
- 由此得到端到端语义：**Kafka offset 提交（consumer 层）与业务断点（G 变量 → history）是两套进度**，前者可能已提交而后者未推进（进程崩溃在 put 与 commit 之间），重放时会靠断点过滤掉重复消息。

**错误分支（435-448）**：
- `UNKNOWN_TOPIC_OR_PART` → `_refresh_partitions` + `sleep(30)` + continue（`437-441`）；
- `Commit failed: Local: No offset stored` → **直接 `return`**（`443-445`）。注意这是“字符串匹配异常消息”的判定，Kafka 客户端文案变化即失效。
- 其余 → `logger.exception` + `sleep(5)`（`447-448`）。
- `finally: consumer.close()`（`450-451`）——唯一的资源清理点。生成器被 `close()`/GC 时也会走这里（GeneratorExit 路径）。

### 10.7.2 `from_one_data`（454-582）

流程：**doris → COS 导出 → 从 COS 读**。

- `wait_for_task_finish`（489-519）：轮询 `query_doris2cos`，逐层校验 `data`/`data.data`/`queryStatus`，缺失即抛 `KeyError`（含完整响应）。状态 2=完成、3=失败（`515-517`）；否则 `sleep(10)`。完成/失败时把 `queryStatus` 写回 `history`。
- 幂等键（526-532）：
```python
rkey = " and ".join([f"engine='from_one_data'", f'path={path!r}', f'query={query!r}', f'sort={sort!r}', f'fields={fields!r}'])
```
**`rkey` 里包含 `repr` 后的 SQL 全文**，SQL 改一个空格就变成新任务。这是“断点续投”的隐性脆弱点：改 SQL 会重新导出，但也意味着历史记录里 `history` 字典的 key 会无限膨胀。
- 有历史 → 复用 `query_task_id`；无历史或取用失败 → 提交新任务，并在 `545-552` 逐层校验响应，缺失抛 `KeyError`。
- 外层 `while True`（`554-582`）：成功（2）则从 `f"{exportDir}{taskId}/"` 读 COS（`558-574`），并在每批 `yield` 后写 `_history[rkey]`；失败（3）则 `sleep(60)` **重新提交任务**（`578-582`）。注意 `else` 分支（579）覆盖的是 `queryStatus` 非 2 的所有值，包括状态 3。
- `skip='auto'`（`521-523`）：有 history 时自动续读，交给 `lego.packages.make_seeds.from_cos` 处理。
- 边界：`query_doris2cos` 的响应层级是三层 `data`（`data.data.data`），这是平台既有结构，改接口会直接炸这里（`498-505`、`546-552`）。

### 10.7.3 `from_sql`（585-635）

```python
sql = sql or path
count_sql = f"select count(1) as cnt from ({sql}) t"
cnt = db.fetch_one(count_sql, source=source).get('cnt') or 0
if cnt < 100000 or source != "doris":     # 小结果 或 非 doris：一次性全量
    def sgen(): rows = list(db.fetch_many(sql, source=source)); 分批 yield
else:                                      # 大结果 + doris：走 COS
    def sgen(): for rows in from_one_data(...): yield rows
```

- **`list(db.fetch_many(...))`（615）是全量物化**：`cnt < 100000` 时最多 10 万行进内存，配合宽表可能上百 MB。这是最明显的内存热点。
- 阈值常量与 `db.iter_data` 一致（`100000`），但两处**独立硬编码**，改一处不会同步。
- `source != "doris"` 时不会走 COS（docstring `596` 已说明 ES 不支持断点续投）。
- 分词歧义：`cnt < 100000 or source != "doris"` 与 `db.py:79` 的 `cnt <= 100000` **边界值不一致**（10 万整行在两处走不同路径）。属可忽略但应记录的差异。

### 10.7.4 `from_doris`（638-861）——最常用的生产路径

参数说明（652-668）里有两条硬约束必须传达：
- SQL **必须带 `ID` 字段**用于去重（否则“不可行”，`657`）；
- `topic` 固定格式 `ws_exp_{topic_prefix.ljust(36,'0')}`（`658`）。

流程分解：

1. **状态字典前置（736-746）**：`sdesc` 定义 0..8 的状态名（`un_commit/commit_dolphin/commit_yarn/running/success/fail/read_stop/stop/recovery`）。注意它定义在 `wait_for_task_finish`（670-682）**之后**、首次调用之前（`748-750`），是靠闭包晚期绑定才没报 `NameError`——如果有人在 `736` 之前调用 `wait_for_task_finish` 就会 `UnboundLocalError`。属易碎结构。
2. **历史复用（684-734）**：`rkey` 为 `path` + `topic_prefix` 的 repr 拼接（684-687）；从 `_history.get(rkey)` 取 `query_task_id/group_id/topics`，三者缺一即抛异常进入“提交新任务”分支。新提交的响应同样逐层校验 `data`/`task_id`/`topics`（717-725）。
3. **写回历史（728-734）**：把 `query_task_id/topics/group_id` 写进 `_history[rkey]`。注意此处 `_history` 是 `history.setdefault("history", {})` 的结果（`690`），**只有调用方把 `history` 持久化（写入 Redis record），断点才生效**；`from_seeds_group` 会做这件事（`1147-1149`）。
4. **状态机（748-861）**：

| 条件 | 行号 | 行为 |
|---|---|---|
| `export_count == 0` | 761-766 | `_signal_init_failure(...)` 并 **直接 return**（无数据即失败，不重试） |
| `status in (3,4)` | 768-846 | 进入 Kafka 消费；成功后 `delete_doris_data(topics.split(','))` 清理导出 topic |
| `status == 5` | 848-857 | `logger.error('[失败] ...')`（**注意 849 行的 f-string 未加前缀，`{state["exportMsg"]}` 不会被插值**）→ 重新提交任务，覆盖 `query_task_id/topics` |
| 其他 | 859-861 | `sleep(10)` 继续等 |

5. **watermark 兜底重试（798-846）**：这是本文件最精巧也最容易误解的一段。

```python
def _is_kafka_watermark_empty():
    return consume_state['total'] == 0 and int(G.get('$KafkaWatermarkTotal') or 0) == 0
...
for seeds in _kafka_consume_gen(): yield seeds
if not _is_kafka_watermark_empty():
    db_platform.delete_doris_data(topics.split(",")); return
retry_start = time.time(); retry_deadline = retry_start + 3600; retry_attempt = 0
while time.time() < retry_deadline:
    retry_attempt += 1
    sleep_minutes = 5 * retry_attempt            # 5,10,15,...
    if sleep_minutes*60 > remaining: break
    time.sleep(sleep_minutes*60)
    for seeds in _kafka_consume_gen(): yield seeds
    if not _is_kafka_watermark_empty():
        delete_doris_data(...); return
_signal_init_failure(...)   # 累计约 1 小时后判定失败
```

   - 触发条件：平台称“有 `export_count` 条”，但本端 **消费到 0 条且 watermark 总量为 0**（即 topic 当时还没有任何可读数据/尚未可见）。
   - 等待序列 5、10、15… 分钟，累计封顶 3600s（`52`、`812`）；`if sleep_seconds > remaining: break` 保证不越界。
   - **每次重试都重新跑一遍 `from_kafka` 并 `yield` 给上层**：如果第一次其实已部分消费，第二批会继续投。`consume_state['total']` 会在 `_kafka_consume_gen` 开头被清零（`785`），所以判定只看“本轮是否消费到东西”。
   - 注意 `G['$KafkaWatermarkTotal']` 是**全局**的，由 `from_kafka` 在初始化与完成时写入（`349`、`413`、`430`）。多 topic 并发时会相互覆盖 → 若同进程并行跑多个 `from_doris`，此判定可能读到别人的 watermark。属并发假设风险（见 10.14）。
6. **清理路径**：成功路径调用 `delete_doris_data(topics.split(","))`（`808`、`835`）；**失败路径（`839-846`）不删除 topic**，留给平台/人工清理。`from_doris_by_cycle` 也不会删。这意味着异常退出会留下 `ws_exp_*` topic 垃圾。

### 10.7.5 `from_doris_by_cycle`（864-957）——实时清洗联动

- `REPLACE_FLAG = "$REPLACE"`（`884`），SQL 模板里用占位符，运行时替换为 `f'{replace_str} > {ts} and {replace_str} <= {ts3}'`（`890-892`）。**替换是纯字符串拼接，不转义**；`ts/ts3` 都是内部时间戳，风险可控，但若 `replace_str` 来自配置就需校验。
- `get_task_status`（894-904）：`query_cycle_task_status(batch_id, table_name, topic_name, seed_group_code=group_id)`，`code==0` 且有 `data` 才返回数据，否则 `False`。**`seed_group_code` 传的是 `group_id`**（899）——参数名与语义错位，读代码时极易误判。
- `have_cycle_data`（906-913）：
  - `is_finished` 且 `etl_version_time <= ts` → `raise StopError`（正常终止信号）；
  - `etl_version_time > ts` → 返回数据（有新数据）；
  - 否则 `False`。
- 主循环（917-957）：
  - `ts = history.get('cycle_time', ts)`（923）——断点由 history 携带；
  - 有数据则把 `$REPLACE` 替掉（927-930），调 `from_doris`（931-943）；每批后写 `history['last_cycle_put_time'] = ts2`（944）；
  - 一轮结束后**归档旧 history**（946-950）：`history.pop('history')` → 字符串化 → 追加到 `history_list`（去重）；再 `history['cycle_time'] = ts3`（951），并 `yield`（**一个 `None`**，作为“轮次结束”标记，952）；
  - `next_time = Arrow.now().shift(seconds=cycle_wait_time)`（953），每轮 3600s；
  - 始终 `sleep(10)`（954-955），`StopError` 终止（956-957）。
- 边界：`history_list` 会随轮次**无限增长**（每轮 append 一个 JSON 串），且写进 Redis record（`from_seeds_group:1147`）。长跑任务必然膨胀，属确定性缺陷。

### 10.7.6 `from_kafka_by_cycle`（960-1014）

```python
group_id_exists = bool(_history) and _history.get(topic) and _history.get(topic).get("group_id")
if group_id_exists: group_id = _history[topic]['group_id']
else:
    base64_id = base64.b64encode(f"{topic}_{batch_id}".encode()).decode()
    group_id = f'expr_seed_group_{base64_id}'
if is_last_cycle: seeds_queue.set_is_last_cycle(is_last_cycle=True)   # 983-984
while True:
    if not is_last_cycle: is_last_cycle = seeds_queue.get_is_last_cycle()   # 987-988
    for seeds in from_kafka(..., is_wait=False, ...): 记录 history; yield seeds
    if is_last_cycle:
        seeds_queue.set_is_cycle_finished(is_finished=True); return          # 1009-1011
    logger.info('[休眠 10 秒] ...'); time.sleep(10)
```

- 消费组名由 `topic + batch_id` 的 base64 派生（`980-981`），**确定性**，因此同一批次重启可续消费；也意味着**同一 topic+batch 的两个进程会组成同一消费组并分摊分区**（不是并行复制）。
- `from_kafka(is_wait=False)`（`998`）：空轮询且 lag 归零 → `from_kafka` 直接 return，于是外层每 10 秒重开一个 consumer。这是“轮询式实时消费”，代价是**每 10 秒重建 consumer（`consumer.close()` 于 `451`）**。
- `is_last_cycle` 由外部通过 `SeedsQueue` 标志位翻转（`lego`/平台侧 `set_is_last_cycle`，见 `templates/v1.py:842-847`）。这是**跨进程控制通道（Redis 标志）**：控制面与数据面解耦，但停止语义依赖最多 10 秒的轮询延迟。

### 10.7.7 `from_seeds_group`（1017-1247）——分组初始化 + 主从锁

这是唯一带**分布式主从选举**的引擎。

**入口校验（1027-1029）**：`if not isinstance(task_queue, SeedsQueueGroup): return` —— 非分组任务静默返回（不抛错）。注意 `SeedsQueueGroup`/`SeedsQueue` 在函数内部延迟导入（`1027`），避免循环导入。

**`renew_lock`（1035-1057）**：后台线程，`while lock_status_dict.get(lock_key, True)`：
- `seeds_queue.renew_master(lock_key, init_lock_time, lock_cid=lock_cid)`，失败即 `lock_status_dict[lock_key] = False` 并 return（`1041-1048`）；
- 休眠 `init_lock_time/3 + random.random()`（`1051`）。注释（`1038-1050`）解释了两处调参依据：TTL 从 15s 提到 60s、续锁间隔从 TTL/2 改为 TTL/3 + 抖动，目的是在高负载下留 2-3 次续锁机会。**这是经验性参数，改动需带压测证据。**
- `except Exception` 只 `sleep(1)` 继续（`1055-1057`），即瞬时 Redis 抖动不会放弃主身份。

**`make_seeds_by_seeds_group`（1059-1187）**：
1. 引擎选择（1062-1072）：
```python
engine = init_config.get('engine')
if engine and not engine.startswith('from_') and '.' not in engine:
    engine = getattr(spider, 'from_' + engine)
elif engine: engine = load_object(engine)
else: engine = from_doris
```
   - `engine` 为 `'kafka'` → `spider.from_kafka`；为 `'a.b.c'` → `load_object`；为空 → `from_doris`。**注意 `getattr` 未做存在性校验**，写错名字会抛 `AttributeError`；而 1072 行的 `if not engine: raise ImportError(...)` 实际上**永远不成立**（前面必然已赋值或抛错）。死分支。
2. 参数合并（1074-1083）：`init_args/init_kwargs` 来自配置，`kwargs`（外层透传）以 `setdefault` 方式补位，然后强制补 `batch_id/batch_size/auto_offset_reset/subscribe_type`。
   - `if init_config.get('sql') != init_kwargs.setdefault('path', init_config.get('sql')): logger.warning('检测存在 path, 将不使用种子分组的种子')`（`1078-1079`）：这是一段**总是为 False 的比较**（`setdefault` 返回值就是新写入的 `sql`，除非调用方已传了不同 `path`）。实际效果正确（提示 path 覆盖 sql），但写法极易读错。
3. 分组专用参数（1084-1090）：`from_kafka_by_cycle` 额外补 `topic/is_last_cycle/seeds_queue`。
4. `init_history`（1085-1101）：`get_record(...)` 或空字典；再 `update` 主机、公网 IP、队列名、`task_queue`、`seed_task_id=q.task_id`（注意 `q` 是外层循环变量，靠闭包捕获，见 1197）；`setdefault("start", str(Arrow.now()))`。
5. 断点解析（1102-1122）：`breakpoint_offset` 可能是 dict 或 JSON 字符串，非法则空字典；然后 `G["$BreakPointOffset"] = breakpoint_offset`（**全局覆盖**，多分组/多队列并行时会互相踩，见 10.14）。
6. `mapping['$queue_id'] = {"default": seeds_queue.queue_id}`（1126-1127）：把子队列 ID 注入每条种子，后续 `before_pipline` 再把它补到 items（`public.add_seed_group_code_2_items`），形成“种子里带队列身份”的链路。
7. `if engine.__name__ == 'from_doris': init_kwargs.setdefault('seed_group_code', seeds_queue.queue_id)`（1128-1129）：让平台侧导出与分组绑定。**注意用的是 `engine.__name__` 而非 `is from_doris`**，`functools.partial`/装饰过的引擎会失配。
8. 投放循环（1131-1151）：
```python
for seeds in result(func=engine, args=init_args, kwargs=init_kwargs):
    if not lock_status_dict.get(lock_key, False) or not seeds_queue.renew_master(lock_key, init_lock_time, lock_cid=lock_cid):
        logger.warning('[from_seeds_group] 检测到锁已丢失，停止当前节点投放'); return
    seeds_queue.set_record(name=queue_name, record={k:v for k,v in init_history.items() if k not in task_queue.cannot_directly_setting_fields})
    yield seeds
```
   - **每批投放前都用 `renew_master`（Lua 原子校验 cid）再确认一次主身份**（注释 1136：“避免 Python 侧校验竞态”）。这是本文件最重要的正确性设计：主从切换时旧主最多再多投一批。
   - `cannot_directly_setting_fields` 过滤（1148-1149）防止把 `task_queue`、`sockets` 之类非序列化字段写进 Redis。注意这里用的是**外层** `task_queue` 的字段集，而 1174-1176 用的是 `seeds_queue` 自己的——两处不一致，属潜在 KeyError 来源（若两个类的字段集不同）。
9. 收尾（1172-1185）：
   - 有 `init_failure_msg` → 写 finish/queue_id、`set_record`、`delete_record`、return（**不上报平台**？实际 1177 只 delete，没有 `init_history_report_platform`；失败态上报由 `reporting._report_seeds_group_to_platform` 用 `init_failure_msg` 走 `state="failure"`，见 `reporting.py:490-493`）；
   - 正常 → `log_seed_init_finish_reconcile(queue_name, init_history)`（对账日志，`lego/packages/seed_put_reconcile.py:85-110`）、`set_record`、`delete_record`、`init_history_report_platform(msg, sockets=kwargs.get('sockets'))`。
   - `finally: lock_status_dict[lock_key] = False`（1186-1187）——停止续锁线程。
10. 注意 `yield seeds` 之后紧接的统计更新（1153-1167）在**下一轮才执行**（生成器语义），即最后一批的统计不会被记录到 `init_history`；这是“尾部丢失 last batch 统计”的已知行为。

**队列调度主循环（1189-1247）**：

```python
threshold = (spider and spider.from_settings('init.threshold')) or 0
init_lock_time = spider.from_settings('init.lock_time') or 60
queue_list = deque([q for q in task_queue.queue_list])
while queue_list:
    q = queue_list.popleft()
    is_cycle = True if re.search('by_cycle$', q.init_config.get('engine')) else False
    if not q.active_flag: continue                     # 未激活跳过
    elif not q.is_make_up:
        if not is_cycle and q.get_record(q.queue_name, exprs='history'): continue      # 已投放完
        elif is_cycle and q.get_is_cycle_finished(): continue
        _lock_key = 'lock'
    else:                                              # 补爬队列
        spider.task_queue.set_queue_active(q.queue_id, flag=True, msg=q.active_msg, task_id=q.task_id)
        _lock_key = 'make_up_lock'
        threshold = spider.from_settings('make_up.threshold') or threshold
        q.set_active(True)
    lock_cid = str(uuid.uuid4())
    if q.is_master(q.queue_name, threshold=threshold, lock_key=_lock_key, lock_cid=lock_cid, lock_ttl=init_lock_time) == 1:
        ...
        spider.add_background_task(renew_lock, args=(q, q_lock_key, lock_cid), task_worker_name=f'{q.queue_id}-renew_master')
        history.update(now_group=q.queue_id)
        for _ in make_seeds_by_seeds_group(q, lock_key=q_lock_key, lock_cid=lock_cid): yield _
    else:
        q_lock_key = q.name2key(q.queue_name, _lock_key)
        q.wait_lock(q_lock_key); time.sleep(5)
        if not q.is_make_finished(q.queue_name): queue_list.insert(0, q)          # 非主：排队重试
        elif is_cycle and not q.get_is_cycle_finished(): queue_list.insert(0, q)
```

要点：
- `is_cycle` 用正则 `by_cycle$` 匹配引擎名（`1198`），**必须写 `from_xxx_by_cycle`**；`engine` 为 `None` 时 `q.init_config.get('engine')` 返回 None → `re.search` 会 `TypeError`。属边界（分组配置必须显式给 engine，或依赖 `from_doris` 默认——但默认分支恰好不会让 `is_cycle` 判断报错吗？`re.search('by_cycle$', None)` 确实会抛 TypeError）→ **待测假设：分组配置省略 `engine` 时此处是否报错**。
- 非主节点策略：`wait_lock` + `sleep(5)` + 把队列 `insert(0, q)` **放回队首**，形成“同一队列优先重试”的顺序；若长时间不释放锁则是 5 秒一次的忙等（`1235-1239`）。
- `threshold` 是**跨队列共享的可变变量**：补爬分支会覆盖它（`1214`），且不会为后续普通队列还原。属隐蔽状态泄漏。
- `make_up` 队列开跑前 `q.clear(...)`（`1220-1223`）——**清空补爬队列是破坏性操作**，清空范围 `qtypes` 默认含 `current/temp/lock/record/failure`（`queues.py:565`），`is_cycle` 时额外清 `cycle_info`。这是“补爬=重投”的语义前提，任何在此处的异常都会造成数据丢失。
- 终止条件：`queue_list` 空。没有整体超时。

### 10.7.8 文件末尾（1250-1275）

`if __name__ == '__main__'` 段是**带真实库表名的调试脚本**（`1254-1266`），会把 `os.environ['$is_qa']='1'`（`1253`）并跑 `from_doris_by_cycle`。维护者注意：**不要在生产机上 `python -m depends.packages.make_seeds`**，它会以 QA 模式打真实平台接口。若要冒烟，请用独立的空 history + 只读 SQL。

---

## 10.8 `packages/makeup_task.py`（217 行）——补爬任务管理器

`class MakeupTaskManager` 唯一方法 `run_seeds_group_init`（30-216）。它是模板的组合成员（`templates/v1.py:115`），模板只是转发（`v1.py:329-359`）。

**(1) 同步校验（60-78）**

```python
if not isinstance(self.spider.task_queue, SeedsQueueGroup):
    return {"success": False, "result": "当前任务非种子分组任务"}
group_config = kwargs.get('group_config', None)
if not group_config:
    return {"success": False, "result": "未识别下发的分组任务"}
```

返回值是 `{"success": bool, "result": str}` 契约（平台侧按此解析）。

**(2) 异步主体 `start_make_seeds`（80-206）**

1. 新建队列实例（93-96）：`factory.get_task_queue(self.spider.TASK_QUEUE_ALIAS, **{**TASK_QUEUE_KWARGS, 'group_config': group_config})`。**注意没有把 `queue_cls` 覆盖回 SeedsQueueGroup**——依赖 `TASK_QUEUE_KWARGS` 已被 `v1.__init__` 写脏（`v1.py:99-105` 在首次传入 `group_config` 时 `update` 了 `queue_cls`）。若进程内先有普通任务再有补爬，`TASK_QUEUE_KWARGS` 可能已无 `group_config`，属**共享可变类属性**风险（待测假设）。
2. 队列名与容量（100-107）：
```python
queue_name = spider.from_settings('init.queue_name', default=spider.queue_name)
init_queue_size = spider.from_settings("make_up_size") or spider.from_settings("init.queue_size") or spider.from_settings('queue_size') or 100000
init_queue_size = max(init_queue_size, spider.task_queue.size()) * 2
spider.put_settings('make_up_size', init_queue_size)
```
   - `max(配置值, 当前队列大小) * 2` 是**优先级与运算顺序的陷阱**：`max(a, b) * 2` 等价 `max(2a, 2b)`，语义是“至少是当前的 2 倍”。但若 `size()` 很大而配置值很小，结果会被 `size()` 支配。
   - `put_settings('make_up_size', ...)` 把结果**写回配置**，形成跨调用累积膨胀（每次补爬容量 ×2 起步）。这是确定性副作用。
3. 历史初始化（111-125）：`init.history` → `task_queue.get_record(queue_name, qtypes=None)` → `{}`；再合并 `host/client/queue_name/task_queue/seeds_queue_names`；`setdefault('make_up_start', now)`。
4. 主循环（130-179）：`universal.result(func=self.spider.make_seeds, kwargs={history, task_queue, queue_name, sockets})` 遍历批次：
   - 每批先 `task_queue.set_record(...)`（过滤 `cannot_directly_setting_fields`，144-146）；
   - `spider.put_seeds(seeds=..., maxsize=init_queue_size, where="init", task_queue=task_queue, queue_name=queue_name, update_cnt=True)`（151-158）；
   - `isinstance(fettle, FETTLE)`：
     - `STATUS.Shutdown` → 直接 `return init_history`（**不写收尾记录、不上报**，161-165）；
     - `STATUS.Success` → `spider.remove_seeds(seeds)` 从源队列移除已投放种子，避免重复（166-168）；
     - 其他 `FETTLE`（如 `SetAside`）→ 什么都不做，静默跳过该批；
   - 非 `FETTLE`（字典）→ 读 record 打统计日志（169-178）。
5. `for...else`（180-197）：循环正常结束（无 break/return）后：写 `finish/queue_id`、`set_record`、`delete_record`、`init_history_report_platform(msg, sockets)`。
6. 异常路径（199-206）：写 `exception=universal.fmt_stack(e)`、`queue_id`、`set_record`、上报、**re-raise**。由于该函数跑在后台任务里，re-raise 最终由 `add_background_task` 的兜底处理（异常不会传回 `run_seeds_group_init` 的调用方）。

**(3) 并发/状态要点**
- `run_seeds_group_init` 立即返回 `{"success": True, "result": "已成功提交任务"}`（213-216），**调用方无法得知后台是否真的成功**，只能通过 record/上报观察。
- 与 `from_seeds_group` 的关系：补爬用的是 `spider.make_seeds`（模板方法，通常指向 `from_seeds_group`），而锁键在 `from_seeds_group` 内由 `q.is_make_up` 选为 `make_up_lock`（`make_seeds.py:1213`）。即“补爬锁”与“初始化锁”是两把不同锁，可并行。
- 收尾阶段 `delete_record(queue_name, qtypes=None)`（193）**删除全部 record**，包括 `statistics`。这意味着补爬结束后队列统计被清零，而 `reporting` 刚写入的 `total_number_of_requests` 也随之消失 → 上报口径会出现“补爬后归零”（待测假设）。

---

## 10.9 `packages/notice.py`（73 行）——告警分发

```python
def alert(msg: dict, alerts: List[dict], title: str = None):
    for _alert in universal.iterable(alerts):
        ntype = _alert.get("type")
        if ntype == 'slack':  factory.get_slack(**_alert.get('cls_option', {})).send_msg(msg, title=..., receivers=..., remind=...)
        elif ntype == 'sms':  factory.get_sms(...).send_msg(recievers=..., msg="提示信息", project=title or "采集平台")
        else:                 factory.get_wechat(...).send_msg(msg, title=..., receivers=..., remind=...)
        data = {'msg','title','receivers','remind','notice_type','batch_id'}
        put_log(msg=data, mapping=True, topic='webscraping_platform_depends_notice_record', **{"$TOPIC": TOPIC})
```

关键事实与风险：

1. **未知类型走 `else` 分支发微信**（`46-53`）。这意味着 `type` 拼错（如 `'Slack'`、`'wechat_work'`）会**静默降级为微信**而不是报错——告警链路最怕这种“看起来发了其实发错地方”。
2. `ntype` 未做规范化，大小写敏感。
3. `sms` 分支的参数名 `recievers`（`41`）拼写错误，且与 slack/wechat 的 `receivers` 不一致——必须与 `factory.get_sms(...).send_msg` 的签名对齐，不能“修正”。
4. `put_log(..., mapping=True)`（`64`）：会触发 `get_mapping(path)` → `get_metainfo` → `db_platform.query_metadata(tableName='webscraping_platform_depends_notice_record', passcode=(0,))`。**该表必须已在平台注册**，否则 `assert code in (0,)` 失败并进入 `network.ac_platform` 的无限重试（`network.py:280-303`）——即**告警函数可能永久阻塞**。这是“监控依赖监控对象”的循环依赖，属架构级风险。
5. `factory.get_batch_id('daily')`（`60`）：告警留痕的 batch_id 用“天”粒度，与爬虫批次不同源。
6. 告警发送本身**没有 try/except**：任一渠道抛错会中断后续渠道和留痕（`26-67` 全程无保护）。多渠道路由时“一个坏渠道吃掉全部告警”。
7. 文件末尾 `if __name__ == '__main__'`（`70-73`）**硬编码了一个真实企业微信 webhook 地址**。这是明确的凭证泄漏面（任何能读到安装包的人都能拿到）。改进方向：改为读取环境变量/密钥管理，并轮换已暴露的 key（具体处置不在本章范围，仅指出位置与风险等级）。本章不复述该值。

---

## 10.10 `packages/public.py`（232 行）——元数据映射与共享工具

### 10.10.1 `_JSONEncoder`（22-39）

```python
def encode(self, o):
    if isinstance(o, (datetime.datetime, Arrow)): return o.strftime("%Y-%m-%d %H:%M:%S")
    elif isinstance(o, datetime.date):            return o.strftime("%Y-%m-%d")
    elif isinstance(o, (set, tuple)):             return super().encode(list(o))
    elif isinstance(o, (int, str, float, bytes, type(None))): return o     # ← 返回非 str
    else: return super().encode(o)
```

事实：`JSONEncoder.encode` 的契约是返回 `str`，而 `35-36` 行**原样返回标量**。由于 `json.dumps(obj, cls=_JSONEncoder)` 直接返回 `encode(obj)` 的结果，**当顶层对象本身就是标量时会返回非字符串**，调用方若假定 str（例如 `storage.with_kafka` 里 `json.dumps(...)` 之后直接当字符串用）会得到错误类型。这条分支主要被 `get_mapping` 的 `json_str` 工厂（`65`）和兜底工厂（`93`）间接触发，实际触发条件是“某个字段值是标量且该字段被当作 json_str 处理” → 影响面小但确实是类型契约违背。

`bytes` 分支同理：`encode(b'x')` 返回 `bytes`，`json.dumps` 会把它当结果返回。这是一个“看似方便、实则埋雷”的覆盖。

### 10.10.2 `get_mapping`（42-98，`lru_cache(maxsize=None)`）

- 类型映射表（57-67）：`int/bigint→int`、`double/decimal→float`、`date→'%Y-%m-%d %H:%M:%S'` 格式化、`varchar→str`、`boolean→bool`、`json_str→json.dumps`。**未知类型走兜底 json.dumps**（91-95）。
- `date` 工厂是 `f'{x:%Y-%m-%d %H:%M:%S}'`（61），**不是 `lambda`**，依赖对象 `__format__`；对字符串输入会抛 `ValueError`（`x` 若不是日期类型）。
- `require` 一律为 `key != "reserve_field" and with_require`（89、94）——`reserve_field` 永远不 required。
- **缓存语义（关键）**：`@functools.lru_cache(maxsize=None)` 以 `(table_name, with_require, miss_ok)` 为键**永久缓存**。后果：
  1. `miss_ok=True` 且当时表不存在 → 缓存一个**空 mapping** `{}`，此后该进程内该表的字段清洗**永久失效**，直到进程重启。这是最难排查的一类 bug（“新加了字段但数据里没有”）。
  2. 平台侧加字段后，运行中的进程不会感知。
  3. `maxsize=None` 无上限，表名多时会缓慢增长（量级可控）。
- `get_mapping` 在 `miss_ok` 且 `metainfo` 为空时提前返回 `{}`（71-72），不抛错。

### 10.10.3 `get_metainfo`（101-129，同样 `lru_cache`）

- 表名去 `es_` 前缀（113）；`passcode` 选 `(0,150012)`（miss_ok）或 `(0,)`（117）。
- `result['data']` 缺失 → 记日志 + re-raise（120-127）；`return mi or {}`（129）把 `None` 归一为空字典。
- **缓存与 `miss_ok` 组合**：由于 `get_mapping` 和 `get_metainfo` **各有一层缓存**，两层都可能命中陈旧数据。

### 10.10.4 `wait_for_consumer`（132-159）

```python
def main(tpc):
    while True:
        try:
            state = db_platform.query_topic_status(topic=tpc)
            if state.get('pending') == 0:
                lego.logger.info(f"[已完成] topic: {tpc}, state: {state}")
                time.sleep(35)      # 完成后仍再等 35 秒
                break
            else: logger.info(...); time.sleep(5)
        except Exception as e: logger.info(...); time.sleep(5)
ts = [threading.Thread(target=main, args=[t]) for t in topics]
for t in ts: t.start()
for t in ts: t.join()
```

- **每个 topic 一个线程**，`join()` 无超时 → 调用方可能永久阻塞。
- 完成后额外 `sleep(35)`（147）：给下游落库留缓冲，是经验值。
- 异常只打 info 并 5 秒重试（152-154）**永不放弃**，配合 `query_topic_status` 的“有失败也显示 running”（10.4.2），会形成“永远等不完”的沉默阻塞。
- 用 `lego.logger` 而不是本模块的 `logger`（`146`、`150`、`153`）——日志通道不一致。

### 10.10.5 `lock_table`（162-220）

```python
if not all([batch_id, lock_list, schedule_id]): return True      # 参数不全 → 视为成功
start_time = time.time()
while timeout is None or (time.time() - start_time) <= timeout:
    response = db_platform.aquire_lock_for_table(...)
    code, msg = response["code"], response['msg']
    assert code == 0, msg
    callback and callback()
    return True
    except (KeyboardInterrupt, SystemExit): raise
    except Exception as e: logger.error(...); time.sleep(60)
errback and errback()
return False
```

- **`assert code == 0` 是唯一判定**，而 `aquire_lock_for_table` 的 `passcode=None` 允许任何 code 通过（10.4.2）。二者配合：失败不抛错、显式断言 → 进入 60 秒重试。
- **`assert` 可被 `-O` 关闭**：`python -O` 下 `assert code == 0` 不执行，**任何响应都被当作加锁成功**。这是生产部署必须注意的点（不要用 `-O` 跑采集任务）。
- 参数不全返回 `True`（183-184）——“没配置就当成功”的宽容默认，会让“忘记配置”表现为“静默跳过加锁”，而不是报错。
- `timeout=None` 时无限重试，每 60 秒一次；`errback` 只在超时后调用一次。
- 加锁成功后 `logger.debug`（209）——默认日志级别下不可见，生产排查需要临时提级。

### 10.10.6 `add_seed_group_code_2_items`（223-232）

```python
if (seed_group_code := items.request['seed_group_code']) and items:
    items.setdefault(seed_group_code=seed_group_code)
return items
```

- 挂在 `before_pipline` 事件上（`templates/v1.py:306-310`），给每条产出数据补 `seed_group_code`，是“数据归属到分组”的关键一步。
- **`items.request['seed_group_code']` 用下标访问**：`request` 若不支持 `__getitem__` 或键不存在会抛错（`lego.Request` 通常支持，但属性为 `None` 时 `and items` 短路）。顺序上先取值再判 `items` 是否非空，若 `items` 为空对象且 `request` 无该键则白白抛错。

---

## 10.11 `packages/reporting.py`（755 行，末行无换行）——状态上报管理器

`class ReportingManager` 是模板的组合成员（`templates/v1.py:116`），由 `before_start` 起后台线程跑 `_report`（`v1.py:416-420`、`738-744`）。

### 10.11.1 常量与状态（48-70）

| 常量 | 值 | 含义 |
|---|---|---|
| `DEFAULT_REPORT_INTERVAL` | 5 | 上报间隔（秒） |
| `EXECUTION_TIME_WARNING` | 3 | 单次上报超 3 秒告警 |
| `SAFE_FINISHED_CHECK_DELAY` | 2 | 完成判定的二次确认等待 |
| `REDIS_STATISTICS_EXPIRE` | 30 天 | statistics key TTL |
| `UPDATE_FAILURE_WARNING_TIME` | 30 | 指纹更新失败告警阈值 |
| `PERCENTAGE_MULTIPLIER` / `DEFAULT_SUCCESS_RATE` | 100 / 0 | 成功率计算 |

实例状态：`_last_total_request_cnt` / `_last_failure_request_cnt`（按 `statistics_id` 记上次值，用于算增量）、`_update_lock`（线程锁）、`_last_update_time`、`_last_update_success`。

注意 `HAS_FCNTL` / `HAS_MSVCRT` 的探测（27-42）在 Windows 上 `HAS_MSVCRT=True`，但 `_lock_file`（712-727）**只在 `HAS_FCNTL` 时加锁**，注释（719-721）说明 Windows 依赖“临时文件 + `os.replace`”的原子性。结论：Windows 下的并发写同一 `fingerprint_{task_id}.json` 只靠 rename 原子，不加锁。

### 10.11.2 `report`（74-102）

```python
while True:
    try:
        if not getattr(self.spider, 'statistics', False):
            logger.debug("spider.statistics不可用"); return       # 86-88
        self.report_fingerprint(is_safe_finished=True)             # 91
        time.sleep(interval)
    except KeyboardInterrupt: raise                                # 96-98
    except Exception as e: logger.error(...); time.sleep(interval)  # 99-102
```

- `spider.statistics` 为假 → **整个上报线程退出**（不是跳过一轮）。这是“关闭上报”的唯一开关，且是**不可恢复**的。
- 每轮只调一次 `report_fingerprint`，`sleep` 在 `try` 内：若 `report_fingerprint` 抛错，会走 `except` 再 sleep，节奏仍约 5 秒。

### 10.11.3 `report_fingerprint`（104-174）

流程：
1. `_update_queue_statistics()`（122）→ 把 spider 计数器的**增量** `hincrby` 到 Redis statistics。
2. `_calculate_total_request_stats()`（123）→ `(total, failure, success)`。
3. `elapsed = int(now - self._task_start_time)`，`number_of_per_seconds = round(total/elapsed, 2)`（125-126）。`_task_start_time` 在构造时固定（`65`），**不会因重连/续跑重置**。
4. `queue_names = self.spider.SEEDS_MONITOR.pop('monitor_queues', [self.spider.queue_name])`（128）——**`pop` 是有意的一次性消费**：`monitor_queues` 被读走后从字典移除，下一轮退回默认队列名。这个副作用很容易被忽略（若别处也读 `SEEDS_MONITOR['monitor_queues']`，第二轮就没了）。
5. `self.spider.SEEDS_MONITOR.setdefault('task_queue', self.spider.task_queue)`（129）。
6. 组装 `info`（138-149）：`req_count/req_failed/req_success/req_speed/req_success_rate/current_queue_id/update_time` + `factory.get_seeds_info(queue_names, **SEEDS_MONITOR)` + `factory.get_requirements_info()` + `seeds_group_info`。
   - 这几个 `**` 展开**可能互相覆盖键**（例如 `get_seeds_info` 也返回 `req_count` 就会覆盖）。字典字面量的后者胜出，顺序即优先级：`get_requirements_info()` 覆盖前面，`seeds_group_info` 覆盖所有。
7. `_update_fingerprint(info)`（155）。
8. 若 `task_queue` 是 `SeedsQueueGroup` → `_report_seeds_group_to_platform(info, is_safe_finished)`（158-159）。
9. 异常：全部 `raise`（161-166）；`finally` 里超过 3 秒则告警，并**再调一次 `_get_all_queues()`**（170-174，只为拿队列数）。

### 10.11.4 `_update_fingerprint`（176-212）

- `_validate_fingerprint_available`（214-243）的四种不可用情形：无 `sockets` 属性（**静默** return）、`sockets is empty`（**静默**，本地直启）、`sockets` 假值（debug）、无 `fingerprint` 属性（error）。前两种是“本地开发不上报”的正常路径。
- 加 `_update_lock` 后 `sockets.fingerprint.update({"extra": info})`，然后**回读校验**：`updated_extra != info` 则 warning 并置 `_last_update_success=False`（187-196）。这是一次“写后读一致性”校验，说明历史上出现过写入丢失。
- 本地文件写（198-204）：`task_id = fingerprint.get('task_id')`，有才写。
- `except AttributeError` 与 `except Exception` 分开（205-212）：后者才触发 `_check_update_failure()`。注意 **AttributeError 分支不会更新 `_last_update_time`，也不会触发失败检查**——静默降级。

### 10.11.5 队列统计（257-317）

```python
statistics_id = queue.get_statistics_id()
total_request_cnt, failure_request_cnt, _ = self._get_queue_request_stats(statistics_id, total_counters, failure_counters)
increment_total  = total_request_cnt  - self._last_total_request_cnt.get(statistics_id, 0)
increment_failure = failure_request_cnt - self._last_failure_request_cnt.get(statistics_id, 0)
if increment_total:   queue.set_record(queue_name, {"key": "total_number_of_requests", "amount": increment_total}, qtypes="${hincrby}", exprs="statistics")
self._last_total_request_cnt[statistics_id] = total_request_cnt
...
queue.expire(name2key(queue_name, "statistics"), 30 天)
```

- **进程重启后计数器会重算一次全量**：`_last_*` 是内存字典，重启后为 0，于是第一次上报会把“累计值”当作“增量”写进 Redis → statistics 被放大。这是已知的“重启即膨胀”语义（待测假设：是否有外部幂等键抵消；静态看不到）。
- 增量为负（计数器被重置）也会写负值，**没有 clamp**。
- `expire` 每轮刷新 30 天，永不自然过期（只要还在跑）。

### 10.11.6 种子分组信息（319-461）

`_get_seeds_group_info`（319-360）：
- 非分组返回 `{}`；
- `worker_addr_dict = dict(Counter(self.spider.dispatcher.get_worker_addr()))`（350）——统计各 worker 归属的 queue_id；
- 遍历 `queue_list` 调 `_collect_queue_info`，结果以 `queue_id` 为键。

`_collect_queue_info`（362-431）返回字段：`queue_id/queue_name/queue_seeds_count/total_seeds/success_seeds/queue_req_count/queue_req_failed/queue_req_success/task_req_count/task_req_failed/task_req_success/used/active/active_msg/finished/init_failure_msg/is_make_up/start_time/config{host,database}`。

- `init_failure_msg` 从 `get_record(queue_name, exprs='history')` 读（404-405），是 `_signal_init_failure` 写的同一个字段。
- `_check_queue_finished`（433-461）：
```python
if not self.spider.make_seeds_started: return False          # 450-451
finished = queue.finished_reportable(queue.queue_name)
if is_safe_finished and finished:
    time.sleep(2)                                            # 458
    finished = queue.finished_reportable(queue.queue_name)
return finished
```
   - `finished_reportable`（`queues.py:201-224`）= “lock/make_up_lock/record/current/temp/failure 全不存在**且** history 存在”。
   - **`time.sleep(2)` 阻塞整个上报线程**：分组模式下每个“看似完成”的队列都会额外 2 秒，队列多时单轮上报会显著变慢（配合 `EXECUTION_TIME_WARNING=3` 会频繁告警）。这是确定性性能特征。
   - `make_seeds_started` 由 `SeedsQueueGroup.is_master` 置位（`queues.py:358-359`），即“投放过种子”才算真正开始。

`_report_seeds_group_to_platform`（463-499）：
```python
last_active_queue_id = None
if is_safe_finished:
    for q in task_queue.queue_list:
        if getattr(q, "_get_active_flag", lambda: False)(): last_active_queue_id = q.queue_id   # 481-483
for q in task_queue.queue_list:
    res = info["seeds_group_info"][q.queue_id]
    is_reported = q._get_reported()
    if res.get("init_failure_msg") and res["finished"] and not is_reported: → state="failure"
    elif res["active"] and res["finished"] and not is_reported:            → state="finish"
    elif not res["active"] and not is_reported:                            → state="stop"
```
- **三个状态的优先级**：failure > finish > stop；`stop` 不要求 `finished`（未激活即报 stop）。
- **“最后一个 active 队列”在定时上报时被刻意跳过**（491-492、495-496），留到 `after_close` 的 `report_fingerprint(is_safe_finished=False)` 再报（`v1.py:437-439`、`322-326`）。目的是避免“最后一队列还在收尾就报完成”。副作用：若进程在 `after_close` 前被杀，最后一队列永远不会上报终态。
- `q.report_platform` 是**后台线程 + 提前置 `reported=True`**（`queues.py:244-280`）：即使上报失败也不会重试（注释 248-250 明示）。所以**平台侧漏一条上报是不可恢复的**。
- 直接访问私有成员 `_get_reported` / `_get_active_flag`（488、482）——跨类耦合，改 `SeedsQueue` 内部命名会连带破坏。

### 10.11.7 工具方法与已知不一致

- `_get_spider_info_field`（503-523）：`get_record(queue_name, exprs='spider_info')` 取字段，异常降级为 `default`（静默）。
- `_get_current_queue_id`（525-545）：分组时返回**第一个**有 `current_queue_id` 的子队列；否则读主队列。
- `_get_counter_value`（585-595）：`counter.value if counter and hasattr(counter,'value') else 0`。
- `_get_all_queues`（597-606）：非分组返回 `[task_queue]`。
- `_calculate_seeds_stats`（608-645）：优先级 `history 中 export_count 之和` > `record.total/current_total` > `record.finish` → `fallback_total`，否则 `None`。`None` 的语义是“平台约定不更新”（615 docstring），**不是 0**。这是防止把“未知”上报成“0 条”的重要约定。
- `_calculate_total_request_stats`（647-665）：遍历 `total_counters`，`failure` 只累加存在对应 failure counter 的项 → 若某 `statistics_id` 只有 total 没有 failure，success 会被高估。
- `_write_fingerprint_to_file`（667-710）：`tempfile.gettempdir()/task_fingerprints/fingerprint_{task_id}.json`，字段含 `extra/file_update_timestamp/heartbeat_time/pid`，写 `.tmp` 再 `os.replace`，异常时删临时文件。
   - **`task_id` 直接拼进文件名**：若 `task_id` 含路径分隔符（外部可控的 fingerprint 字段），存在**路径穿越写文件**风险。当前 `task_id` 来自平台下发的 fingerprint，属受信来源，但这是明确的输入校验缺口（防御改进点：白名单字符或 `uuid` 化命名）。
- `get_update_status`（742-754）：返回 `last_update_time/last_update_success/time_since_last_update`，供监控。

**模板层的不一致（跨文件发现）**：`templates/v1.py` 的公开包装方法调用了**不存在的方法名**：

| 模板方法 | 行号 | 调用的名字 | `ReportingManager` 实际名字 |
|---|---|---|---|
| `BasicSpiderTemplates.report_seeds_group_to_platform` | `v1.py:760` | `report_seeds_group_to_platform` | `_report_seeds_group_to_platform`（`reporting.py:463`） |
| `BasicSpiderTemplates.seeds_group_info` | `v1.py:819` | `seeds_group_info` | `_get_seeds_group_info`（`reporting.py:319`） |
| `BasicSpiderTemplates.update_queue_statistics` | `v1.py:825` | `update_queue_statistics` | `_update_queue_statistics`（`reporting.py:257`） |

全仓搜索确认这三个公开名在 `lego/` 与 `depends/` 内**没有其他定义**（只有 `v1.py` 的调用点）。静态结论：**这三个包装方法一旦被调用必抛 `AttributeError`**。它们未被内部流程使用（内部直接用私有名），所以是“对外 API 的空壳”。维护建议：或在 `ReportingManager` 补三个公开别名，或删掉模板包装（见 10.13 优化候选）。

---

## 10.12 `packages/storage.py`（279 行）——`items2kafka`

本包最关键的数据出口。函数体内定义了 3 个闭包类/函数与 3 个工具函数。

### 10.12.1 内部结构

| 成员 | 行号 | 说明 |
|---|---|---|
| `class Future` | 76-98 | `get(timeout)` 用 `kafka.poll(0.01)` 忙等直到 `_state==1`；`set_result` 置结果 |
| `class Result` | 100-104 | `msg` + `error` 容器 |
| `with_kafka` | 106-135 | 序列化 key/value → `produce(on_delivery=...)` → `future.get(timeout)` |
| `on_delivery` | 137-160 | 失败调 `errback` 并 `raise RuntimeError`；成功在**最后一条**触发 `items.success()`，调 `callback`；`finally` 必 `future.set_result` |
| `generate_key` | 162-167 | 有 `row_keys` 则拼接并正则清洗，否则 `uuid4` |
| `get_topic` | 169-181 | 环境前缀 + 特殊表 + `$AUTO_TOPIC` 分支 |

### 10.12.2 主流程（183-266）

```python
row_keys = row_keys or []; extension = extension or {}; default_fields = default_fields or {}
host_ip = ip.get_host_ip(); counter = itertools.count()
kafka = factory.default_kafka if kafka is None else kafka
if not path and topic: path = topic
if path.startswith('es_'): path = path[3:]          # 192-193
if not isinstance(items, Items): items = Items(items)
if not items: success and items.success()
if drop_duplicates: items = items.drop_duplicates()
if mapping is True: mapping = get_mapping(path, miss_ok=miss_ok)     # 201-203
mapping = mapping or {}
if items:
    default_fields.setdefault('modify_at', int(time.time()*1000))
    items.setdefault(**default_fields)
    items = items.modify(mapping=mapping, fields=fields, filters=filters)
if not items: success and items.success()
total_size = math.ceil(len(items)/batch_size)         # 220
for rows in universal.cut(items, batch_size=batch_size):
    keys = "$batch_v2_" + uuid.uuid4().hex             # 223 每批一个 key
    record_list = []
    for row in rows:
        row.pop("ct", None)
        row.update({"$key": generate_key(row), "host_ip": host_ip,
                    "$upsert": {"ct": time.time_ns(), **{uk: row.pop(uk, None) for uk in (upsert_keys or [])}}})
        record_list.append(row)
    else:                                              # 237 内层 for 的 else
        if not record_list: continue
        _topic = get_topic(record_list[0].get("seed_group_code"))
        assert _topic, 'TOPIC 不能为空'                 # 243
        values = {"$row_key": row_keys, "$table_name": path, "$batch_id": ..., "$seed_group_code": ...,
                  "$extension": json.dumps(extension,...), "$record_list": record_list}
        if fingerprint := os.environ.get('$fingerprint'):
            try: values.update(json.loads(fingerprint))
            except: logging.warning(...)                # 254-260
        future = Future(_kafka=kafka)
        with_kafka(kafka, _topic, keys, values)
else:
    timeout == 0 and flush and kafka.flush()           # 266
```

### 10.12.3 必须理解的 12 个点

1. **`path` 可以是 `None`**：`if not path and topic` 之后直接 `path.startswith('es_')`（192），若两者都空 → `AttributeError: 'NoneType'`。调用方不传 `topic` 又不传 `path` 就崩。
2. **`es_` 前缀被剥掉**（192-193）：`path` 只在消息体的 `$table_name` 里出现，**真正的 Kafka topic 由 `get_topic` 决定**。
3. **topic 三级优先（169-181）**：
   - `path in ("platform_ac_request_log","platform_ac_init_log")` → `f"es_webscraping_platform_ac_log_vdi_{env}"`（固定聚合表）；
   - `$AUTO_TOPIC and seed_group_code` → `f"es_webscraping_sgc_{seed_group_code}_{env}"`（按分组隔离）；
   - 否则 `$TOPIC`（可能为 `None` → 触发 243 行断言）。
   - `env` 由 `$is_dev` / `$is_qa` 环境变量决定（170-174），**默认 prod**。本地误跑会写生产 topic（trust boundary：靠环境变量而非白名单）。
4. **`seed_group_code` 取自批次第一行**（242）：同一批内若混入不同 `seed_group_code` 的行，会**全部投到第一行的 topic**。这是批处理假设（同批同分组），上游 `cut` 按插入顺序切分，不保证同质。
5. **`$batch_id` / `$seed_group_code` 也只取第一行**（248-249）。同上。
6. **`assert _topic`（243）可被 `-O` 关闭**：`python -O` 下 `$TOPIC` 为 None 会带着 `topic=None` 调 `produce`，行为取决于 confluent_kafka（大概率异常）。与 10.10.5 同类风险。
7. **`$upsert` 结构（230-233）**：`ct = time.time_ns()`（纳秒）作为版本号，`upsert_keys` 指定的字段被 `row.pop` **移出主字段**放进 `$upsert`。注意 `row.pop(uk, None)` 的默认 None 会把缺失键也写进去。
8. **`$key` 由 `row_keys` 拼接**（162-167）：`_re_sc = re.compile(r'\s|\||\n|\r')`（23）把空白和 `|` 都替换成空格再 `strip()` → **`|` 不能作为字段值内容**（否则主键歧义）。`splice` 默认 `'|'`。无 `row_keys` 时用 `uuid4`（即“不可去重”）。
9. **成功回调的“最后一条”判定（150）**：
```python
if total_size in [0, 1] or next(counter) == total_size - 1:
    success and items.success()
```
   - `counter` 是**整个函数调用**共享的 `itertools.count()`（187），`total_size` 是批数。当 `total_size > 1` 时，第 `total_size-1` 次成功回调触发 `items.success()`。由于 `counter` 跨批次共享，**多批场景下计数正确**；但若某批失败（走 `errback` 分支），`counter` 不递增，可能导致 `items.success()` **永不触发**。
   - `total_size in [0,1]` 的“0 批”分支实际不可达（有 items 才进循环）。
10. **失败路径（137-147）**：`errback` 逐个调用（`strict=False` 吞异常），然后 `raise RuntimeError`。这个 `raise` 发生在 **confluent_kafka 的回调线程**里，不会传回 `items2kafka` 调用方；效果是“记一条错误 + 回调 + 该消息丢失”。真正让调用方感知失败只能靠 `future.get()` 返回的 `Result.error`——但 `with_kafka` **丢弃了返回值**（135 行 `return future.get(timeout=timeout)`，而调用点 263 行不接收）。→ **事实：`items2kafka` 对调用方永不报错（除了参数类异常）**，投递失败静默。这是最重要的失败处理结论。
11. **`Future.get` 的忙等（83-94）**：`while self._state == 0: kafka.poll(0.01)`。`timeout=None`（默认）时**无限等到回调**。若 Kafka 不可达且回调永远不来，`items2kafka` **永久阻塞**。`timeout=0` 时 `time.time()-t > 0` 立即成立 → 一次 poll 后返回 `None`，即“纯异步”。
12. **`for...else` 结构（222-266）**：`else` 挂在**内层** `for row in rows` 上，所以每批都会执行；`continue`（240）作用于外层。这是能用但非常隐晦的写法，任何人在 222-237 之间插入 `break` 都会让整批数据被静默丢弃。末尾 `else:`（265）挂在外层 `for` 上，只在“没有任何批次”时执行 flush。

### 10.12.4 调用方

- `logs.put_log`（`logs.py:43-51`）→ 所有日志/记录链路。
- `templates/v1.py:189-197` 注入 `$TOPIC`/`$AUTO_TOPIC`；`v3.py:14` 覆写为 `flush=False`（批量场景）。
- 数据侧调用方在业务爬虫的 pipeline 里（不在本包内）。

---

## 10.13 `packages/tls.py`（163 行）——随机 TLS 指纹

`random_tls(request, browser, version_from, version_end, device, sql=...)`：从 Doris 读出 TLS 指纹表，随机选一条，把 UA 与 cipher 列表写进 `request`。

**(1) 数据来源（41-54）**

```python
_res = db.fetch_many(sql=sql, source='doris')
return list(_res)      # 全量物化
```
`except Exception` → `RuntimeError('[请求失败] 失败原因: 获取 tls指纹信息 失败...')`。默认 SQL 是 `select * from webscraping_acquisition_platform_tls_info where on_delete = 0`（28）——**全表扫描 + 全量进内存**。

**(2) 版本比较（56-89）**

```python
list1 = list(map(int, version1.split(".")))
return list1 > list2
```
- 纯数值元组比较：`'120.0' > '99.0'` 正确（因为 `[120,0] > [99,0]`），但 `'1.10' > '1.9'` 在这种表示下是 `[1,10] > [1,9]` = True，正确。**问题在于长度不等**：`[1] > [1,0]` 为 False（短列表更小），`'1'` vs `'1.0'` 会被判为更小。
- 非数字段（如 `'120.0.6099 beta'`）→ `int()` 抛 `ValueError`，**整个 `random_tls` 崩溃**，没有兜底。
- 过滤边界是**严格不等**（85、87）：`isv1gtv2(v, min_version)` 要求 `v > min`，即 `version_from` 本身被排除；同理 `max_version`。参数命名是 `from/end` 但语义是“开区间”。这是最容易踩的边界。

**(3) 缓存与锁（103-117）**

```python
while not G['$tls_info']:
    if lock.acquire():
        try: G['$tls_info'] = get_tls_info()
        finally: lock.release()
    else:
        logger.debug('等待 TLS 指纹获取')
        time.sleep(5)
```

- **`else` 分支不可达**：`threading.Lock.acquire()` 是阻塞调用，成功返回 True、失败只在 `blocking=False`/超时时返回 False。这里无参数 → 永远 True。于是 `logger.debug('等待 TLS 指纹获取')` + `sleep(5)`（112-114）是**死代码**。
- **缺双重检查**：线程 A 在 `while` 判空后阻塞在 `acquire`，A 放锁后线程 B 立刻拿到锁并**再次全表查询**（不检查 A 是否已填好）。高并发启动时会产生 N 次全表查询（N=首轮同时在途的线程数）。这是明确的优化点。
- **缓存永不过期且无失效入口**：`G['$tls_info']` 一旦填充，此后整个进程不再刷新。平台侧下架某条指纹不会生效。
- `G` 是 `lego.state` 的变量容器（`lego/state.py:726`），`G['$tls_info']` 首次访问返回空值而非抛 `KeyError`（基于 `Property`/`VariableG` 的取默认实现）→ **待测假设**：若实际抛 `KeyError`，则 `random_tls` 首次调用即崩。静态看不到 `_VariableG.__getitem__` 对缺失键的确切行为，需实测。

**(4) 筛选与注入（116-159）**

- 版本筛选（120-126）→ 浏览器筛选（129，`filter_type` 走 `.lower()` 比较）→ 设备筛选（131）。
- `assert tls_info != []`（133）：**空列表断言**，同样受 `-O` 影响；正常会给出一条可读的错误信息，`-O` 下会变成 `random.choice([])` 的 `IndexError`。
- UA 注入（136-150）：先猜 header 键名（`'User-Agent'` 或 `'_'→'-'` 变体），**不区分大小写地精确匹配**。若请求头里写的是 `'user-agent'`（小写），两个 handle 都不匹配 → 走默认 `'User-Agent'`，于是**请求里会同时存在两个 UA 头**（原小写 + 新大写）。这是一个真实的注入缺口（HTTP 层对重复头处理不一致，可能被目标侧识别）。
- cipher 注入（153-157）：`json.loads(one['ciphers'])` 解析失败会抛 `JSONDecodeError`（无兜底）；随后**过滤掉以 `TLS_GREASE` 开头的 cipher**（157）。注释只说“非法的 tls cipher 需要过滤”，实际过滤规则是 GREASE 占位符（浏览器会发送但不应被显式指定）。这个过滤器是**按字符串前缀**实现，与具体 TLS 库的常量命名耦合。

**(5) 失败处理总结**：`random_tls` 无 try/except，任何一步失败（Doris 不可达、字段缺失、JSON 坏、版本非数字、筛选为空）都会向上抛，由调用方（下载器 `before` hook）决定是否中断请求。这是“宁可失败也不降级”的选择，需与业务预期对齐。

**(6) 反自动化语境下的边界**：本模块的目的是让客户端 TLS 特征与常见浏览器一致；它的正确性依赖“指纹数据表内容真实、版本区间合理”。**本节只描述架构与数据流**：数据表来自平台维护的静态字典，选择是**均匀随机**（`random.choice`，134），没有做“UA 与 cipher 版本一致性校验”，也不校验 `device_type` 与 `driver` 是否匹配同一浏览器大版本。若表中存在不一致行，会产出“自相矛盾的指纹”（例如 UA 版本与 cipher 集不匹配），这类不一致属于数据质量问题，改进方向是入库时做强约束校验，而非在客户端做猜测。

---

## 10.14 状态、错误、清理的横切整理

### 10.14.1 全局状态清单（`lego.state.G`）

| 键 | 写入点 | 读取点 | 风险 |
|---|---|---|---|
| `$tls_info` | `tls.py:109` | `tls.py:105`、`117` | 永不过期，无失效 |
| `$BreakPointOffset` | `make_seeds.py:1122`（分组）、`lego/utils/seed_breakpoint.py:42`（推进） | `make_seeds.py:237`、`324` | **进程级单一字典，多 topic/多队列并行会互相覆盖** |
| `$PendingBreakPointOffset` / `$PendingBreakPointKafkaCount` | `lego/utils/seed_breakpoint.py:24-25` | 同上 | 同上 |
| `$KafkaWatermarkTotal` | `make_seeds.py:349`、`413`、`430` | `make_seeds.py:349`、`801`、`833` | 同上；`from_doris` 的 watermark 重试判定依赖它 |
| `$InitFailure` | `make_seeds.py:45`、`47` | 平台/上层 | 与 history 双写，可能不同步 |

**结论**：本包的核心进度状态（断点、watermark）都是**进程全局**的，而 `from_seeds_group` 会**串行**处理多个子队列（`make_seeds.py:1196-1247`）。在串行场景下安全；若业务方把多个 `from_doris`/`from_kafka` 并行跑在同一进程，进度会串味。这是架构约束，不是 bug，但必须写进使用说明。

### 10.14.2 环境变量清单

| 变量 | 读取点 | 作用 |
|---|---|---|
| `$is_qa` / `$is_dev` | `storage.py:171-174`、`db_platform`（经 `network.py:222-227`）、`make_seeds.py:1253` | 选择环境（topic 后缀 / 平台 host / OAuth token 变体） |
| `$TOPIC` | `storage.py:180` | 默认 topic |
| `$AUTO_TOPIC` | `storage.py:177` | 按 `seed_group_code` 自动派生 topic |
| `$fingerprint` | `storage.py:254`、`templates/v1.py:124` | 消息体附加字段；`xposed_rpc.py:65` 取 `task_pid` |
| `$task_start_time` | `templates/v1.py:130` | 任务起始时间 |

**信任边界**：环境变量是区分 prod/qa/dev 的**唯一开关**，没有二次校验（例如“prod 环境下禁止写入 dev topic”）。`storage.get_topic` 默认 `env='prod'`（`170`），即**忘设变量就写生产**。防御改进：在 `items2kafka` 入口对 prod 增加显式确认（如 `$ALLOW_PROD_WRITE`），或让 topic 必须显式带 env 后缀。

### 10.14.3 清理路径汇总

| 资源 | 清理点 | 缺失的清理 |
|---|---|---|
| Kafka consumer | `make_seeds.py:450-451`（`finally`） | 无（健全） |
| Doris→Kafka 导出 topic | `make_seeds.py:808`、`835`（仅成功） | 失败/异常路径不删 → 遗留 `ws_exp_*` |
| Redis 任务 key | `xposed_rpc.py:82`（TTL） | 集合成员从不 `srem` |
| Redis record/history | `make_seeds.py:1177`、`1184`（`delete_record`）、`makeup_task.py:193` | 失败路径只 `set_record` 不删（是有意留证） |
| 后台线程 | `make_seeds.py:1186-1187`（`lock_status_dict=False`） | 线程本身不 join，进程退出靠 daemon |
| 本地 fingerprint 临时文件 | `reporting.py:700`（`os.replace`）、`703-707`（异常删除） | 进程被杀时 `.tmp` 残留 |
| 上报线程 | `reporting.py:86-88`（`statistics` 假则退出） | 无主动停机接口 |

### 10.14.4 重复上报 / 幂等

- `SeedsQueue.report_platform` 先置 `reported=True` 再起线程（`queues.py:244-250`）：**失败也不重试**。
- `reporting._report_seeds_group_to_platform` 用 `q._get_reported()` 去重（`reporting.py:488`）：跨轮次去重。
- `notification` / `record_ac` 无去重，重复调用即重复写。
- `storage.items2kafka` 的 `keys = "$batch_v2_" + uuid4`（`storage.py:223`）：**每批一个新 key**，因此 Kafka 层无法按 key 幂等压缩重复批次；真正去重发生在消费端（`row_keys` + `$key`）。

---

## 10.15 离线推演（不执行，仅按源码逐步推导）

### 推演 A：`from_doris` 正常路径一次完整闭环

假设：`history={}`，`path=<带 id 的 SQL>`，平台返回 `task_id=T1`、`topics="ws_exp_x000...0"`，`export_count=3`，Kafka 有 3 条。

1. `rkey` = `path='...' and topic=''`（`make_seeds.py:684-687`）。
2. `_history = history.setdefault("history", {})` → `{}`（`690`）；`metainfo=None` → `raise KeyError("metainfo is None")` 被捕获（`694-711`）。
3. `submit_doris2kafka(sql, topic='', seed_group_code=None)` → topic 变成 `ws_exp_<随机hex>-<ns>` 右填充到 36 位（`db_platform.py:29-31`）。响应取 `data.task_id`、`data.topics`（`717-725`）。
4. 写 `_history[rkey] = {query_task_id, topics, group_id}`（`728-734`）。**注意此处尚未持久化到 Redis**，只在内存。
5. 轮询 `query_doris2kafka(T1)`：`status=3(running)`、`export_count=3` → 走 `768` 分支，`logger.info('[开始] ...')`。
6. `from_kafka(path=topics, is_wait=wait_for_task_finish, group_id=..., batch_size=10000, ...)`：
   - `init_partitions()` 拉分区；`G['$KafkaWatermarkTotal']` = 3（`349`）。
   - `consumer.subscribe([topics])`（`358`）。
   - `consume()` 拿到 3 条 → `get_data` 过滤断点（`$BreakPointOffset` 全 -1，全部通过）→ `stage_pending_breakpoint({...: 2}, 3)`（`329`）。
   - `yield rows.data` → 上层 `put_seeds` 投递 → 回到生成器 → `_safe_commit(reason="data_consumed")`（`385`）。
   - 下一轮 `consume()` 空 → `empty_rounds=1` → `empty_offset_commit()` → `is_wait()` 为 callable → 调 `wait_for_task_finish()`：`status` 现在可能仍是 3 或已变 4。
     - 若返回 `None`（既不在 `(3,)` 也不在 `(4,5,6,7)`，例如 0/1/2/8）→ `if is_wait():` 为假 → 继续走 `is_finished_consumption()`。
     - `is_finished_consumption` 读 committed=3、hi=3 → `lag=0`、`invalid_count=0` → True → 打印“消费总结”+“完成消费”，写 `G['$KafkaWatermarkTotal']`（此时 `_topic_watermark_total()` 仍是 hi-lo=3，因为 hi 不会因为消费而减少）→ `return`。
7. 回到 `from_doris`：`_is_kafka_watermark_empty()` = `consume_state['total']==0 and watermark==0`。`consume_state['total']` 在 `_kafka_consume_gen` 里从 0 累加到 3（`785`、`795`）→ 为 3 → 非空 → `delete_doris_data(topics.split(","))`（`808`）→ `return`。

**结论**：正常路径闭环干净，导出 topic 被删除。**关键依赖**：`consume_state['total']` 必须被累加——它只在 `_kafka_consume_gen`（`784-796`）里更新，而 `from_doris` 的两次调用（`804`、`827`）都用的这个闭包，所以正确。

### 推演 B：`export_count>0` 但 Kafka 暂无数据的兜底

假设第 6 步 `G['$KafkaWatermarkTotal']=0`（topic 刚建、消息尚未可见），`consume()` 全空，`is_finished_consumption()` 里 `hi==lo==OFFSET_INVALID`?? 

- 若分区存在但 `hi==lo`：`effective_offset` 双无效 → `hi > lo` 为假 → `empty_invalid_count += 1`，`continue`（`make_seeds.py:282-292`）。最终 `lag=0`、`invalid_count=0` → **返回 True（判定完成）**，`from_kafka` return。
- 回到 `from_doris`：`consume_state['total']==0` 且 `G['$KafkaWatermarkTotal']==0` → `_is_kafka_watermark_empty()` 为 True → 进入重试循环（`811-846`）：
  - 第 1 次：`retry_attempt=1`、`sleep_minutes=5`、`remaining≈3600` → sleep 300s → 重跑 `_kafka_consume_gen`（`total` 归零重算）。
  - 若仍为空：第 2 次 sleep 600s，第 3 次 900s，第 4 次 1200s → 累计 3000s；第 5 次需要 1500s > 剩余 600s → `break`（`819-820`）。
  - `elapsed_min ≈ 50`，`_signal_init_failure(...)` 写 `history['init_failure_msg']` 并 return（`838-846`）。
- 后续由 `reporting._report_seeds_group_to_platform` 读到 `init_failure_msg` + `finished` → 报 `state="failure"`（`reporting.py:490-493`）。**前提是该队列在 `SeedsQueueGroup` 下**；非分组场景没有任何人消费 `init_failure_msg`，只能靠 `G['$InitFailure']`。

**边界结论**：兜底总等待约 50 分钟（不是 60 分钟），因为 `sleep_seconds > remaining` 的保护会提前 break。这是一个容易被误读的常量语义（`KAFKA_WATERMARK_RETRY_MAX_SECONDS=3600` 只是上界）。

### 推演 C：`items2kafka` 一条数据的一生

`items2kafka(items=[{...}], path="demo_table", row_keys=["id"], topic="demo", **{"$TOPIC":"es_x"})`：

1. `path` 非空 → 不覆盖；`"demo_table"` 不以 `es_` 开头 → 保持（`190-193`）。
2. `Items(list)` 包装；`success=False` 所以不调 `items.success()`。
3. `mapping is None` → `mapping = {}`（205）。
4. `default_fields['modify_at']=now_ms`；`items.setdefault(modify_at=...)`；`items.modify(mapping={}, fields=None, filters=None)`（208-217）。
5. `total_size = ceil(1/100) = 1`。
6. 进入 `for rows in cut(...)`：`keys = "$batch_v2_<hex>"`；行内 `$key` = `splice.join([_re_sc.sub(" ", str(row['id'])).strip()])`；`$upsert = {"ct": ns, **{}}`（`225-236`）。
7. `get_topic(seed_group_code=None)` → `path` 不是那两个特殊表 → `$AUTO_TOPIC` 缺省 → `mkwargs['$TOPIC']="es_x"` → `_topic="es_x"`（`169-181`）。
8. `values = {"$row_key": ["id"], "$table_name": "demo_table", "$batch_id": None, "$seed_group_code": None, "$extension": "{}", "$record_list": [...]}`；若 `$fingerprint` 存在则 `values.update(...)`。
9. `future = Future(kafka)`；`with_kafka(...)` → `produce(topic="es_x", key="$batch_v2_...", value=<json>, on_delivery=...)` → `future.get(timeout=None)`：**阻塞直到回调**。
10. 回调：`err is None` → `total_size in [1]` 为真 → `success and items.success()`（success=False 跳过）→ 遍历 `callback`（None）→ `finally`：`future.set_result(Result(msg, None))`。
11. 返回。**若回调是 err**：`errback` 遍历 → `raise RuntimeError`（在回调线程，被 confluent 吞）→ `finally` `set_result(Result(msg, err))`；`with_kafka` 把这个 Result 丢给 `return`，调用点 `263` 不接 → **调用方以为成功**。

**结论**：`items2kafka` 的失败是“日志可见、返回值不可见”。要可靠投递，调用方必须自己传 `errback` 做补偿。

---

## 10.16 优化候选（均附验证方式，未执行）

| # | 候选 | 证据 | 验证方式 |
|---|---|---|---|
| 1 | `tls.random_tls` 加双重检查锁，避免并发首调重复全表查询 | `tls.py:105-114`（`acquire` 后无二次判空） | 单测：mock `get_tls_info` 计数，10 线程并发调用，期望调用次数=1（当前预期 >1） |
| 2 | 去掉 `tls.py:112-114` 死分支或改 `lock.acquire(timeout=...)` | `threading.Lock.acquire()` 无参数恒真 | 静态确认 + 覆盖测试；或改成 `with lock:` 更清晰 |
| 3 | `db.fetch_many` 删除死参数 `_retry`，或真正实现重试并修正 docstring | `db.py:27-30`、`24` | 单测：注入会抛错再成功的 stub，断言重试次数 |
| 4 | `public.get_mapping`/`get_metainfo` 缓存加 TTL 或提供 `clear_cache()` | `public.py:42`、`101`（`lru_cache(maxsize=None)`） | 单测：先 `miss_ok=True` 取空，再让元数据可用，断言仍为空（复现陈旧）；加 TTL 后断言刷新 |
| 5 | `reporting._get_seeds_group_info` 的 2 秒二次确认改为非阻塞（延后一轮复核） | `reporting.py:457-459` 阻塞上报线程 | 计时测试：N 个已完成队列，测单轮耗时 ≈ 2N；改造后应 ≈ 常数 |
| 6 | 修复 `templates/v1.py` 三个公开包装的方法名 | `v1.py:760/819/825` vs `reporting.py:463/319/257` | 单测：调用三个包装，当前必抛 `AttributeError`；改名后通过 |
| 7 | `xposed_rpc.fetch` 把 pending 重置计时改为“首次开始时间只记一次” | `xposed_rpc.py:126-127` 导致超时永不触发 | 单测：mock redis 恒返回 `pending`，断言 `fetch` 在 `timeout` 后返回 500（当前预期挂起） |
| 8 | `xposed_rpc` 统一 task_id 计算（`rpc_result`/`rpc_task_id`/`fetch` 三处） | `xposed_rpc.py:31`、`42`、`75` | 单测：同一 request，期望三者一致；当前 `31` 行抛 `TypeError` |
| 9 | `storage.items2kafka` 把 `future.get()` 结果返回给调用方（或用 `errback` 默认抛错） | `storage.py:135`、`263` 丢弃 Result | 单测：模拟 produce 回调带 err，断言调用方能感知失败（当前感知不到） |
| 10 | `make_seeds.from_doris` 失败路径也清理导出 topic | `make_seeds.py:839-846` 无 `delete_doris_data` | 集成：让状态停在 5 并最终超时，检查 topic 残留 |
| 11 | `from_doris_by_cycle` 的 `history_list` 加上限（环形/截断） | `make_seeds.py:946-950` 无界 append | 长跑模拟：100 轮后测 record 体积线性增长 |
| 12 | `from_sql` 用迭代批处理替代 `list(db.fetch_many(...))` | `make_seeds.py:615` 全量物化 | 内存剖析：10 万行宽表峰值内存；改造后应 ≈ batch_size 量级 |
| 13 | `notice.alert` 未知 `type` 改为显式报错而非默认微信；每渠道 try/except | `notice.py:46-53`、`26-67` 无保护 | 单测：`type='Slack'` 断言抛错（当前会静默发微信） |
| 14 | `reporting._write_fingerprint_to_file` 对 `task_id` 做安全字符校验 | `reporting.py:682` 直接拼路径 | 单测：`task_id='../../x'`，断言不写到目录外（当前会穿越） |
| 15 | `public._JSONEncoder.encode` 标量分支改 `return super().encode(o)` | `public.py:35-36` 违反 `encode -> str` 契约 | 单测：`json.dumps(1, cls=_JSONEncoder)` 期望 `"1"`（当前返回 `1`） |
| 16 | topic 前缀约定统一（`db_platform` 补 `es` vs `storage` 剥 `es_`） | `db_platform.py:197-198`、`storage.py:192-193` | 契约测试：给定裸名/带前缀名，断言两处得到同一 topic |
| 17 | 生产写入护栏：`storage.get_topic` 默认 `env` 不应是 prod | `storage.py:170` | 单测：无环境变量时断言抛出（当前返回 prod topic） |

---

## 10.18 待测假设（静态无法确认，需实测）

1. `G['$tls_info']` 首次访问是否抛 `KeyError`（影响 `tls.random_tls` 是否可用）——`lego/state.py` 的 `_VariableG.__getitem__` 语义。
2. `SeedsQueue.get_record(..., qtypes=None, exprs='record')` 在 key 不存在时返回 `None` 还是 `{}`（影响 `makeup_task.py:112`、`make_seeds.py:1092` 的 `or {}` 兜底是否必要）。
3. `SeedsQueue` 与 `SeedsQueueGroup` 的 `cannot_directly_setting_fields` 是否相同（`make_seeds.py:1149` 用 `task_queue.`、`1174-1176` 用 `seeds_queue.`）。
4. `make_seeds_by_seeds_group` 中 `q.init_config.get('engine')` 为 `None` 时，`make_seeds.py:1198` 的 `re.search('by_cycle$', None)` 是否抛 `TypeError`。
5. `lego` 侧是否有人读取 `MakeSeedsInitError.fatal` 来做“不重试”决策（本包内无 `raise MakeSeedsInitError`）。
6. `reporting._update_single_queue_statistics` 的“重启后首轮全量计入增量”是否被平台侧幂等抵消。
7. `makeup_task` 收尾 `delete_record(qtypes=None)` 是否真的清掉 `statistics`，以及它是否在 `reporting` 之后执行（时序竞争）。
8. `xposed_rpc` 的 `redis.hget` 是否 `decode_responses=True`（`status == 'finish'` 是字符串比较，`35` 行直接返回原始值）。
9. `reporting.report_fingerprint` 里多个 `**` 展开的键冲突实际发生在哪些环境（取决于 `factory.get_seeds_info` / `get_requirements_info` 的返回字段）。

---

## 10.19 文件清单与实际读取行号

以下为本次**实际读到行号**，全部为“读到 EOF”。本包无空文件；`downloader/` 目录下无 `.pyi`/无空模块。

| 相对路径（相对 `depends/`） | 总行数 | 实际读至 | 状态 |
|---|---|---|---|
| `packages/__init__.py` | 6 | 1–6 | 全读 |
| `packages/db.py` | 90 | 1–90 | 全读 |
| `packages/db_platform.py` | 286 | 1–286 | 全读 |
| `packages/downloader/__init__.py` | 10 | 1–10 | 全读 |
| `packages/downloader/xposed_rpc.py` | 154 | 1–154 | 全读 |
| `packages/logs.py` | 118 | 1–118 | 全读 |
| `packages/make_seeds.py` | 1275 | 1–200、199–340、341–432、431–660、661–900、901–1130、1131–1275 | 全读（区间重叠覆盖，无跳跃） |
| `packages/makeup_task.py` | 217 | 1–217 | 全读 |
| `packages/notice.py` | 73 | 1–73 | 全读 |
| `packages/public.py` | 232 | 1–232 | 全读 |
| `packages/reporting.py` | 755 | 分页至文件尾 | 末行无换行 |
| `packages/storage.py` | 279 | 1–279 | 全读 |
| `packages/tls.py` | 163 | 1–163 | 全读 |

**未读完的范围**：无（`depends/packages/` 下 13 个 `.py` 全部读至 EOF）。

为核对调用方/下游而**部分读取**的文件（不属于本章穷尽范围，仅列已读区间）：

| 文件 | 读取区间 | 用途 |
|---|---|---|
| `depends/settings.py` | 1–80、末行 234 | 确认 `TOPIC`、`AC_PLATFORM_HOST`/`API_CONFIG` 结构（值不复述） |
| `depends/libs/network.py` | 1–140、186–307 | `ac_platform`、`fmt_res_for_db_platform` 的重试/超时/认证语义 |
| `depends/libs/queues.py` | 196–290、340–380 | `finished_reportable`、`report_platform`、`is_master` |
| `depends/libs/factory.py` | 仅符号清单（`grep "def "`，25–444） | 确认 `default_kafka`/`cos`/`get_task_queue` 等入口存在 |
| `depends/templates/v1.py` | 60–220、220–360、730–880 | 事件钩子、组合成员、公开包装（发现三处方法名不一致） |
| `lego/packages/make_seeds.py` | 451–470、578–590（`from_cos`/`from_one_data` 签名） | `db.iter_data` 的下游契约 |
| `lego/utils/seed_breakpoint.py` | 18–43 | `stage_pending_breakpoint` / `commit_pending_breakpoint_if_put` |
| `lego/packages/seed_put_reconcile.py` | 85–110 | `log_seed_init_finish_reconcile` 对账语义 |
| `lego/core/downloader/base.py` | 30–90 | `BaseDownloader.fetch`/`_when_fetch` 的异常兜底 |
| `lego/utils/universal.py` | 1256–1259 | `get_env_fingerprint_value` |
| `lego/state.py` | 605–610、640–720、726 | `G` 的变量容器实现（用于判定 `$tls_info` 语义） |
| `depends/VERSION` | 全文 | 版本核对 |

再次确认：本章为**只读静态走读**，未导入执行任何包内模块、未访问任何外部服务、未执行任何测试、未修改仓库或安装包。文中所有 `文件:行号` 均来自上述实际读取的源码。

---

## 10.20 给维护者的最小上手路径

1. 先读 `packages/storage.py:183-266`（数据出口的全部关键分支），再看 `packages/logs.py`（谁在用它）。
2. 再读 `packages/make_seeds.py:638-861`（`from_doris`）与 `1017-1247`（`from_seeds_group`），这两段决定了 90% 的生产行为与全部分布式锁语义。
3. 涉及“状态为什么不动”的问题，按 `db_platform.query_*` → `network.ac_platform` 的重试/超时（可能永不返回）→ `query_topic_status` 的“无 failed 状态” → `public.wait_for_consumer` 的无限等待 这条链排查。
4. 涉及“数据没写进去”的问题，按 `logs.put_log` 的空值短路 → `get_topic` 的三级优先 → `items2kafka` 丢弃 `Result`（失败静默） 这条链排查，并临时打开 `errback` 观察。
5. 涉及“上报不准”的问题，注意 `reporting` 的 `_last_*` 增量口径、`None vs 0` 的 `total_seeds` 约定、以及最后一队列刻意延后上报。
