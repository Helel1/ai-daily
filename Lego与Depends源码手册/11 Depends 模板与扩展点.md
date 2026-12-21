# 第 11 章 Depends 的项目模板与扩展点

> 读者：需要长期维护 `depends` 与基于它落地的爬虫项目的人。
> 对象：`lego-swa 2.3b70` / `depends-swa 2.3b43`（VERSION 文件内容为 `2.3.beta43`，见 `depends/VERSION`）。
> 安装根目录：`D:/envs/lego_312/Lib/site-packages/`。
> 本章穷尽范围：`depends/templates/` 下全部 `.py`（共 9 个文件、1539 行），逐文件逐行静态走读；必要时只读相关调用方与被调方。
> 全程只读静态走读：未导入执行包、未连接任何外部服务、未修改仓库或 site-packages。文中不出现凭证、真实业务地址与内网主机地址（源码中出现的样例地址一律以占位描述替代）。

---

## 11.0 结论速览

1. `depends/templates/` 不是"模板文本"，而是**项目骨架类（base spider classes）**：业务项目通常只写 `class Xxx(BasicSpiderTemplates)` 并给出类属性（`TOPIC`、`BATCH_ID_ALIAS`、`SEEDS_KEY`…）与 `config`（init/download/parse/pipline 四段 JSON 配置），其余启动、加锁、代理、队列翻转、补爬、上报、收尾都由模板层完成。
2. 继承链是一条**单线递进**的版本链：`v1 → v2 → v3 → v5 → rpa`，另有 `v1` 的 MITM 分支 `v4 → (templates.mitm)`；`mq.py` 另挂在 `v3` 上，是"消息流侧车"形态。`v2` 在代码层面几乎为空（`v2.py:10-11`），差异实际由 `v1` 的代理槽位 + `before_start` 的 `set_proxies` 打补丁承担。
3. 模板层的真正结构是"**class 属性作为契约 + `devents` 属性作为事件表 + 三个组合管理器（补爬/上报/队列）委托 + 若干 `_when_*` 拦截器包装父类生命周期**"（`v1.py:106-119`、`v1.py:249-327`、`v1.py:361-414`）。
4. 生命周期扩展点是 **`STATUS` 事件系统**，而不是继承覆写；子类最省事的扩展手段是**覆写 `devents` 并与 `super().devents` 合并**（`v5.py:100-109` 是标准范式）。
5. 风险集中在：类级可变字典被实例共享（`MAKE_UP_CONFIG`/`TASK_QUEUE_KWARGS`/`SEEDS_MONITOR`/`entities`）、`before_start` 幂等性（`functools.partial` 叠加，`v1.py:422-427`）、`v5` 资源释放依赖 `sort` 序号（`v5.py:91`）、`mq.py` 用 `Response.__dict__` 做字段白名单导致 `content` 丢失（`mq.py:22`）、以及 `mitm.py` 的硬编码默认代理与字符串版本比较（`mitm.py:69`、`mitm.py:222`）。

---

## 11.1 包结构与调用者

### 11.1.1 目录事实

```
depends/templates/
├── __init__.py   6 行（仅头部注释，无导出）
├── v1.py       880 行（唯一的"重型"实现）
├── v2.py        11 行
├── v3.py        14 行
├── v4.py        20 行
├── v5.py       125 行
├── mitm.py     252 行
├── mq.py        89 行
└── rpa.py      142 行
```

`depends/templates/__init__.py` 只有注释头（`__init__.py:1-6`），**没有 `__all__`、没有重导出**。因此 `from depends.templates import BasicSpiderTemplates` 这类写法是无效的；包内其他模块统一用 `from depends.templates import v1|v2|v3|v5` 再以 `v3.BasicSpiderTemplates` 形式引用（`v2.py:1`、`v3.py:1`、`v5.py:16`、`mq.py:9`、`rpa.py:14`），只有 `v4.py:16` 采用直接导入 `BasicSpiderTemplates` 的写法。维护时新增模板请沿用"包内子模块 + 版本号文件名"的惯例，否则会破坏 `curl2spider` 的代码生成路径。

### 11.1.2 包内谁在用 templates

对整个 site-packages 做定向检索（`depends/`、`lego/` 内按模块名与类名精确匹配）后，除 templates 自身外只有一个引用点：

- `depends/utils/curl2spider.py:21` —— `from depends.templates.v1 import BasicSpiderTemplates`，用于把 cURL 命令生成为爬虫源码，生成体内同时写死 `"engine": "eskafka"` 的 pipline 段（`depends/utils/curl2spider.py:24`、`40-50`）。这是"模板字符串"意义上唯一真正的 templates 消费者，也是模板类属性契约的**事实标准样例**。

`lego` 内没有任何对 `depends.templates` 的引用；`AirSpider`/`DeploySpider` 不认识 `BasicSpiderTemplates`。**结论：templates 是"面向业务项目"的公开入口，框架侧无反向依赖**，因此其内部实现变更不会波及 lego，但会直接打到所有业务项目。

### 11.1.3 上游父类（必须先理解契约）

- `depends/templates/v1.py:28` 继承 `lego.DeploySpider`；`lego/core/spider/deploy.py:14` 继承 `lego.AirSpider`。
- `DeploySpider` 提供**配置式引擎**：`make_seeds()` 解析 `config["init"]`，逐个 `setting` 走 `dynamic_condition`（其中 `block` 分支可 `eval` 字符串条件，`deploy.py:112`），最后 `make_seeds.load_engine(...)`；`make_request()` 解析 `config["download"]`；`parse()` 解析 `config["parse"]`；`item_pipline()` 解析 `config["pipline"]`（`deploy.py:92-211`、`216-290`、`292-468`、`470-562`）。
- `DeploySpider.before_start()` 会额外 `register_events(config["events"])` 与 `register_tasks(config["guards"])`（`deploy.py:42-54`）。**这意味着业务项目有两条注入通道：类里的 `devents`，和 `config["events"]`**，后者在 `super().before_start()` 内注册，早于 `v1.before_start()` 里的 `self.register_events(events=self.devents)`（`v1.py:429-430`）。
- `AirSpider.__init__` 决定 `task_name/queue_name/proxies_key/statistics/concurrency/forever/sockets` 等基础属性（`lego/core/spider/air.py:66-137`），并提供 `from_settings`/`put_settings`（`lego/core/mixin.py:429-462`）、`register_events`（`lego/core/mixin.py:397-422`）。
- 生命周期钩子的"包装点"在 `AirSpider`：`_when_make_seeds`（`air.py:1198`）、`_when_run_init`（`air.py:1308`）、`_when_run_spider`（`air.py:1505`）。`v1` 通过覆写这三个 `_when_*` 取得"父类方法执行前后"的插入权。
- 事件分发器：`lego/state.py:326-378` 的 `STATUS.iter_events` 支持 `match` 过滤、`priority(index)` 排序、`disposable`、以及 `FETTLE` 短路（`STATUS.Shutdown/Failure/Success` 会 `return` 终止整条事件链）。

---

## 11.2 `depends/templates/v1.py`（880 行，逐段）

`v1.py` 是整个 templates 的核心；`v2/v3/v5/rpa/mitm` 都是它的增量。

### 11.2.1 导入与静态绑定（`v1.py:1-26`、`75-80`）

```python
from depends.libs.factory import factory
from depends.libs.queue_manager import QueueManager
from depends.libs.queues import SeedsQueueGroup
from depends.packages import make_seeds as _make_seeds, storage
from depends.packages.logs import put_log
from depends.packages.makeup_task import MakeupTaskManager
from depends.packages.public import add_seed_group_code_2_items, lock_table
from depends.packages.reporting import ReportingManager
import lego
from lego import STATUS, TaskQueue, empty, G
from lego.packages import before_request, make_seeds
```

- `factory` 是**类属性**（`v1.py:34`），不是实例属性：子类可整体替换 `factory = MyFactory()`（须实现 `default_kafka`/`default_elasticsearch`/`cos`/`get_redis_db`/`get_task_queue`/`get_batch_id`/`get_seeds_info`/`get_requirements_info`，见 `depends/libs/factory.py:26-32`、`80-120`）。
- 种子引擎以 `staticmethod` 形式绑定到类上（`v1.py:75-80`）：
  - `from_sql`、`from_kafka`、`from_doris`、`from_one_data` 来自 `depends.packages.make_seeds`；
  - `from_elasticsearch`、`from_cos` 来自 `lego.packages.make_seeds`。
  用 `staticmethod` 而非普通方法，是为了让 `DeploySpider.make_seeds` 的 `config["init"][i]["engine"]` 能按名字取到可调用对象，并被 `make_seeds.load_engine` 直接调用（`deploy.py:203`）。`from_seeds_group`（`v1.py:163`）则利用 `engine` 名字里带 `from_` 前缀的约定（`depends/packages/make_seeds.py:1070-1075` 用 `getattr(spider, engine)` 取"模板上的同名方法"）完成注入 —— **这就是模板层第二类扩展点：新增 `from_xxx` 方法即可新增一种种子来源**。

### 11.2.2 类属性契约（`v1.py:36-73`）

| 属性 | 行号 | 语义与下游 |
|---|---|---|
| `BATCH_ID_ALIAS` / `BATCH_ID_KWARGS` | 37/39 | 批次 ID 生成别名（`weekly`/`daily`）与生成参数，交给 `factory.get_batch_id`（`v1.py:441-454`） |
| `TASK_QUEUE_MAX_SIZE` | 41 | 写入 settings 的 `queue_size`（`v1.py:85`），最终被 `AirSpider.run_init` 读作 `init_queue_size`（`air.py:190`） |
| `TASK_QUEUE_ALIAS` / `TASK_QUEUE_KWARGS` | 42/43 | 任务队列 redis 别名与初始化参数（`v1.py:106-109`） |
| `CLASH_FRESH` | 46 | clash 节点最大使用次数（`v1.py:511`） |
| `WAIT_FOR_TOPIC` | 47 | 本文件内未被读取；作为对外开关保留 |
| `LOCK_TABLE_POLICY` | 53 | 种子表加锁策略：`None`=无限重试；`int/float`=重试时间；`str[int]`=超时后关停；`False`=跳过。实现见 `v1.py:466-489` |
| `PROXIES_REDIS_ALIAS` / `PROXIES_REDIS_KWARGS` | 56/58 | 代理池 redis（`v1.py:88-91`） |
| `MAKE_UP_CONFIG` | 62 | 补爬（make-up）默认路径配置，`path` 存在时会被塞进 `init_config`（`v1.py:406-407`） |
| `TOPIC` / `AUTO_TOPIC` | 64/65 | 日志与 item 落库的 topic 前缀；`AUTO_TOPIC`=是否按种子分组派生 topic（`v1.py:180-197`） |
| `REQ_RECORDS_TOPIC` / `SEEDS_KEY` | 68/69 | 请求记录表名与主键字段列表；`SEEDS_KEY` 为空则 `_put_records` 直接返回（`v1.py:762-764`） |
| `SEEDS_MONITOR` | 71 | 上报时的队列监控参数，默认 `{'alias': 'jd'}`；上报时会 `pop('monitor_queues')` 且 `setdefault('task_queue', ...)`（`depends/packages/reporting.py:135-136`）——**注意这是类级 dict，会被实例就地修改** |
| `busy_type` | 73 | 在本包内无读取点（`depends`/`lego` 全文检索仅此一处赋值）；推断为外部平台/埋点侧读取，属**待核验** |

### 11.2.3 `__init__` 装配顺序（`v1.py:82-119`）

顺序是这一章最需要记住的"基础设施事实"，因为它决定了属性谁覆盖谁：

```python
def __init__(self, **kwargs):
    if "sockets" in kwargs:                      # 84
        self.set_sockets(kwargs)                 # 84
    self.put_settings("queue_size", self.TASK_QUEUE_MAX_SIZE)   # 85
    self.elasticsearch = self.factory.default_elasticsearch     # 86
    self.kafka = self.factory.default_kafka                     # 87
    self.proxies_redis = self.from_settings("proxies_redis") or self.factory.get_redis_db(...)  # 88-91
    self.batch_id = self.get_batch_id()          # 92
    self.sockets = empty                         # 93  ← 覆盖 84 行注入前的占位
    self.MAKE_UP_CONFIG.update(**kwargs.pop('MAKE_UP_CONFIG', {}))   # 94
    self.QUEUE_REPORT_KEY = ...                  # 95-98
    if group_config := kwargs.get('group_config'):  # 99-105
        self.TASK_QUEUE_KWARGS.update({...})     #  ← 类级 dict 就地修改
    self.task_queue = self.from_settings("task_queue") or self.factory.get_task_queue(...)  # 106-109
    super().__init__(**kwargs)                   # 110
    self.task_queue.spider = self                # 111
    self._makeup_task_manager = MakeupTaskManager(self)     # 115
    self._reporting_manager  = ReportingManager(self)       # 116
    self._queue_manager      = QueueManager(self)           # 117
    self.make_seeds_started = False              # 119
```

要点与风险：

1. `self.sockets = empty`（`v1.py:93`）在 `super().__init__` 之前执行，而 `AirSpider.__init__` 自己也会把 `self.sockets` 置为 `empty`（`air.py:127`）。`empty` 是 `Empty()` 单例（`lego/libs/__init__.py:1-27`），其 `__setattr__` 是**空实现**、`__getattr__` 返回新的 `Empty`、`__call__` 返回 `default=None`。所以：
   - `self.sockets.ref = self`（`v1.py:417`）在无 socket 时是**静默 no-op**；
   - `self.sockets.fingerprint.get("person_in_charge", "")`（`v1.py:486`）无 socket 时返回 `None` 而非 `""`；
   - `if not self.sockets: return`（`v1.py:857`）依赖 `Empty.__bool__ == False`。
   维护时若给 `Empty` 加 `__setattr__` 语义，会连带改变这些分支。
2. `self.MAKE_UP_CONFIG.update(...)`（`v1.py:94`）与 `self.TASK_QUEUE_KWARGS.update(...)`（`v1.py:100-105`）修改的是**类对象上的字典**。同进程内多个 spider 实例（`mq`/`mitm` 模板会额外实例化 listener，见 `mq.py:44-54`）会互相污染；多实例测试时表现为"上一个实例的 group_config 出现在下一个实例的队列参数里"。
3. 先把 `task_queue` 建好再 `super().__init__`，是为了让 `AirSpider.fmt_settings` 能从实例属性读到 `task_queue`（`mixin.py:464-479`），从而保证"模板指定的队列"优先于 `kwargs` 默认值。这是一种**刻意的初始化顺序依赖**，重构时不可随意调整。
4. `group_config` 走 `SeedsQueueGroup`（`v1.py:99-105`）：一旦下发 `group_config`，`TASK_QUEUE_KWARGS` 里会固定 `queue_cls="depends.libs.queues.SeedsQueueGroup"`，`factory.get_task_queue` 用 `lego.universal.load_object` 动态载入（`depends/libs/factory.py:95-98`）。
5. `QUEUE_REPORT_KEY`（`v1.py:95-98`）把 `$FLOW_KEYS`/`$ACQ_FLOW_KEYS` 拼成 `ACQ_STATUS:...` 形式的 redis key，供父类上报循环判定"是否仍在运行"（`air.py:1529-1535`、`air.py:420`）。

### 11.2.4 `set_sockets`：环境变量与队列名推导（`v1.py:121-144`）

静态方法，输入是**未解包的 kwargs**（调用点在 `v1.py:84`，传的是 `kwargs` 而不是 `**kwargs`，所以能原地 `setdefault`）。

- 写 `$fingerprint` 环境变量（`task_id`/`task_pid`/`schedule_id`/`task_start_time`）与 `$task_start_time`（`v1.py:124-130`）。这两个变量是下游 `depends/libs/resource.py:39-45` 构造 `Resource` 时读的（`Resource.__init__` 会把 `$fingerprint`、`$resource_kwargs` 回写环境，属于**进程级共享状态**）。
- 队列名 `${prefix}:${project}:${module}:${batch_id}:${suffix}`，`project`/`module` 中的 `.` 被替换成 `:`（`v1.py:134-143`），并仅在未显式提供 `queue_name` 时 `setdefault`（`v1.py:144`）。`prefix` 缺省 `"ACQ"`。
- 信任边界：`sockets.fingerprint` 来自调度侧（外部输入）；本函数对其做了 `or ""`/`get` 兜底，但没有做类型校验。若 `fingerprint["project"]` 是数字，`.replace` 会抛 `AttributeError`——属于"上游数据格式变更即炸"的脆弱点。

### 11.2.5 种子引擎包装（`v1.py:146-171`）

三个实例方法把 `self.batch_id` 等"模板上下文"注入到下游引擎：

- `from_doris_by_cycle`：`setdefault('batch_id'/'topic_name')`（`v1.py:146-153`）。
- `from_kafka_by_cycle`：`setdefault('batch_id')`（`v1.py:155-161`）；注意 `seeds_queue` 参数由 `make_seeds.from_seeds_group` 内部注入（`make_seeds.py:1087-1092`）。
- `from_seeds_group`：注入 `spider`/`batch_id`/`task_queue`（`v1.py:163-171`），直接把整个 spider 交给引擎，后者用 `getattr(spider, 'from_xxx')` 反射取引擎（`make_seeds.py:1070-1075`）——**这是模板层与 `make_seeds` 之间唯一的"反射耦合"**，改名 `from_*` 会静默改变引擎解析结果。

三者都用 `lego.utils.universal.result(...)` 调用（`v1.py:149`、`157`、`167`）。`result` 的语义是"若被调用者返回生成器则原样返回，否则包成生成器/直接返回"，这保证了 `DeploySpider.make_seeds` 里 `for seeds in make_seeds.load_engine(...)`（`deploy.py:203`）能统一迭代。

### 11.2.6 日志与落库通道（`v1.py:173-199`）

- `put_log`（`v1.py:173-187`）：把 `$TOPIC`/`$AUTO_TOPIC` 合并进 kwargs 后调 `depends.packages.logs.put_log`（`logs.py:20-51`），后者再转 `items2kafka`。所以**日志与业务数据共用同一条 kafka 生产链**，`$TOPIC`/`$AUTO_TOPIC` 是模板层注入的"路由指令"。
- `items2kafka`（`v1.py:189-197`）：同样注入路由指令后调 `depends.packages.storage.items2kafka`（`storage.py:26-74`，参数含 `flush`、`batch_size`、`row_keys`、`mapping`、`miss_ok`、`timeout`）。
- `items2eskafka = items2kafka`（`v1.py:199`）：**类体内别名**。`v3.py:10-14` 覆写 `items2eskafka` 并在内部调 `super().items2kafka(flush=False)`，因为别名在 v3 的 MRO 中不会被继承为"可被 v1 的 items2kafka 覆写"的间接引用——`v3` 显式调用 `items2kafka` 是正确的，但它**丢失了 `$TOPIC` 的路径推导以外的 flush 语义**（`flush=False` 表示不立即 flush，交由批量/超时机制）。

### 11.2.7 `devents`：模板的事件表（`v1.py:201-327`）

`devents` 是一个 **property**，每次访问都返回新字典（含 `lambda` 闭包），因此子类可以放心 `dict` 合并/改写而不污染父类。

| 事件 | 处理器 | 行号 | 说明 |
|---|---|---|---|
| `before_put_seeds` | `self.put_batch_id` | 250-254 | 投放前补 `batch_id` |
| `before_save_status` | `self.put_batch_id` | 255-259 | 状态落盘前补 `batch_id` |
| `after_get_seeds` | `_set_global_config_id`、`_record_spider_info` | 260-267 | 全局 `GLOBAL_CONFIG_ID` 注入 + 队列 spider_info 记录 |
| `before_retry` | `_fresh_clash_nodes` | 268-272 | 重试前刷新 clash 节点 |
| `after_init` | `_record_history` | 283-287 | 初始化历史落 `platform_ac_init_log` |
| `before_reverse` | `factory.default_kafka.flush` | 288-292 | 队列翻转前 flush kafka |
| `before_request` | `_intercept_task_by_queue_id`（`index=0`，`match=isinstance(task_queue, SeedsQueueGroup)`） | 293-299 | 分组内已失活队列的种子 `SetAside` |
| `after_request` | `_put_records`（`index=2`） | 300-305 | 请求记录表 |
| `before_pipline` | `add_seed_group_code_2_items` | 306-310 | items 打 `seed_group_code` |
| `before_start` | `_lock_table_policy`、`_init_clash_server`、`_reset_temp2current` | 311-321 | 启动前的三个"系统动作" |
| `after_close` | `_report_fingerprint_after_close` | 322-326 | 收尾后上报指纹 |

被注释掉的两处（`v1.py:273-282`）是 `after_submit → start_make_up_task` 与 `before_init → _check_init`，说明**补爬与"已完成则跳过初始化"的钩子目前是关闭状态**；`_check_init` 仍留在类里（`v1.py:361-367`）可供业务侧显式挂载。

扩展方法（推荐）：业务子类不要重写 `register_events`，而是

```python
@property
def devents(self):
    events = super().devents
    events.setdefault("before_request", []).append({"func": self.my_hook, "index": 1})
    return events
```

`v5.py:100-109` 就是官方范式（把 `_set_proxy` 插到 `before_start` 的最前面）。

`match` 的求值时机在 `STATUS.iter_events`（`state.py:355`）——**每次事件触发都会重新求值**，因此用 `lambda: isinstance(self.task_queue, SeedsQueueGroup)` 是安全的动态判断。

### 11.2.8 初始化失败探针（`v1.py:369-414`）

这是模板层少见的"跨层错误传播"设计，值得完整理解：

```python
def _collect_init_failure_reason(self):          # 369
    if not isinstance(self.task_queue, SeedsQueueGroup):
        return G.get('$InitFailure')             # 371  单队列：读全局
    for q in self.task_queue.queue_list:         # 372  分组：扫每个子队列的 history
        history = q.get_record(q.queue_name, exprs='history') or {}
        if msg := history.get('init_failure_msg'):
            return msg
    return None

def _raise_if_init_failed(self):                 # 378
    if reason := self._collect_init_failure_reason():
        raise _make_seeds.MakeSeedsInitError(reason)

def _when_run_init(self, method):                # 382
    super_when_run_init = super()._when_run_init
    @functools.wraps(method)
    def run_init_(*args, **kwargs):
        history = super_when_run_init(method)(*args, **kwargs)
        self._raise_if_init_failed()             # 388
        return history
    return run_init_

def _when_run_spider(self, method):              # 393
    ...
```

- 失败信号由 `depends/packages/make_seeds.py:41-50` 的 `_signal_init_failure` 写入：分组场景写进 `history['init_failure_msg']`，单队列场景写进全局 `G['$InitFailure']`。模板层两条路径都读，形成**闭环**。
- `MakeSeedsInitError.fatal = True`（`make_seeds.py:36-38`），语义是"主流程不应重试"。
- **顺序陷阱**：`_when_run_spider` 里 `super_when_run_spider = super()._when_run_spider` 在装饰器函数**定义之后**才赋值（`v1.py:400`），而 `_when_run_init` 在定义之前（`v1.py:383`）。两者都能工作（闭包延迟绑定），但风格不一致，重构时容易踩"局部变量未定义"的坑。
- `_when_make_seeds`（`v1.py:403-414`）用 `MAKE_UP_CONFIG['path']` 覆写 `init_config`，把补爬路径注入 `DeploySpider.make_seeds`（`deploy.py:94-98` 的 `load_config(config=kwargs.pop('init_config', None), key="init", ...)`）。
  - **副作用**：`kwargs['init_config']` 一旦存在，`DeploySpider.make_seeds` 就只跑这一条 init 配置，模板 `config["init"]` 中其余配置被忽略。这是"补爬优先"的语义。

### 11.2.9 `before_start`：启动时的四件事（`v1.py:416-435`）

```python
def before_start(self, **kwargs):
    self.sockets.ref = self                                   # 417（Empty 时 no-op）
    self.add_background_task(self._report)                    # 420 常驻上报循环
    before_request.set_proxies = functools.partial(           # 422-425  ★ 全局补丁
        before_request.set_proxies, proxies_redis=self.proxies_redis)
    self.from_elasticsearch = functools.partial(              # 426  ★ 实例补丁
        self.from_elasticsearch, elasticsearch=self.elasticsearch)
    self.from_cos = functools.partial(self.from_cos, cos=self.factory.cos)  # 427
    ret = super().before_start()                              # 429 DeploySpider 注册 config["events"]
    self.register_events(events=self.devents)                 # 430 再注册模板事件
    if self.task_name == 'spider':                            # 432
        self.make_seeds_started = True
    return ret
```

- 赋值顺序决定了**事件注册顺序**：`config["events"]` 先注册，`devents` 后注册；同优先级下父类事件先执行。这与 `devents` 里 `index=0`（`before_request`）配合，形成"业务配置钩子 → 模板拦截器"的顺序。
- `before_request.set_proxies` 是**模块级函数被就地替换**（`lego/packages/before_request.py:44-51`），影响同进程所有 spider（包括 `mq`/`mitm` 模板创建的 listener 实例）。而且 `functools.partial` **不幂等**：若 `before_start` 被调用两次，第二次会得到 `partial(partial(set_proxies, proxies_redis=A), proxies_redis=A)`，调用时 `TypeError: multiple values for keyword argument`。`AirSpider.Listener.run()` 会显式调用一次 `self.ins.before_start()`（`air.py:2296`），而 `mq`/`mitm` 模板每次 `get_result` 都复用同一个 listener，因此正常路径只调一次；但"重连即重启 `before_start`"类改造会立刻踩雷。
- 同理 `self.from_elasticsearch`（`v1.py:426`）也是 partial 叠加风险点，且它把 `elasticsearch` 覆盖成实例属性，`from_elasticsearch` 的 `staticmethod` 绑定失去意义。
- `make_seeds_started` 只在本文件 `v1.py:119` 初始化、`432` 赋值，**本包内无读取点**，推断由外部平台探针读取（**待核验**）。

### 11.2.10 `batch_id` 与"投放前补齐"（`v1.py:441-464`）

- `get_batch_id`（`441-454`）：`alias` 为空时返回 `self.from_settings('batch_id', "")`，否则 `factory.get_batch_id(alias, **kwargs)`（`factory.py:80-84` → `depends/libs/batch_id.py` 的 `batch_id` 对象）。
- `put_batch_id`（`456-464`）：对 `source['seeds']` 做"列表逐项 `{"batch_id":..., **i}`（已存在则保留原值）"，字典则 `setdefault`。**注意 `if i` 过滤掉空元素**（`460`），会静默丢种子——如果上游引擎产出 `None`/`{}`，这里无声消失。

### 11.2.11 种子表加锁（`v1.py:466-489`）与 `LOCK_TABLE_POLICY` 语义

```python
if self.LOCK_TABLE_POLICY is False: return                      # 472-473
if isinstance(self.LOCK_TABLE_POLICY, str):
    timeout = int(self.LOCK_TABLE_POLICY); errback = self.stop  # 475-477
else:
    timeout = self.LOCK_TABLE_POLICY; errback = None            # 479-480
lock_table(batch_id=..., schedule_id=self.from_settings("$schedule_id"),
           lock_list=self.from_settings("$lock_list"),
           email=self.sockets.fingerprint.get("person_in_charge", ""),
           timeout=timeout, errback=errback)                    # 482-489
```

下游 `depends/packages/public.py:162-221` 的行为：

- 若 `batch_id`/`lock_list`/`schedule_id` 任一为空 → **直接返回 True（假装加锁成功）**（`public.py:183-184`）。由于 `get_batch_id` 在未配置 `BATCH_ID_ALIAS` 且 settings 无 `batch_id` 时返回 `""`（`v1.py:451-452`），**"没配批次 ID 就等于没加锁"**，这是最常见的"以为加了锁其实没加"的来源。
- 循环条件 `while timeout is None or (time.time()-start) <= timeout`，失败分支固定 `time.sleep(60)`（`public.py:219`）。因此 `timeout` 的实际分辨率是 60 秒，且**第一次尝试后至少等 60 秒**才检查是否超时。
- `errback` 在超时/越界后调用（`public.py:221`）；`str` 策略用 `self.stop`（关停自身），`int` 策略无 errback，即"超时后照常爬取"，与 `v1.py:50-52` 的注释一致。
- 边界：`int(self.LOCK_TABLE_POLICY)`（`v1.py:476`）对 `"0.5"` 会抛 `ValueError`；策略用 `str` 表达浮点会炸。

### 11.2.12 clash 节点管理（`v1.py:491-513`）

两个方法都以 `str(self.proxies_key).startswith('clash')` 作为"是否启用 clash 池"的判据：

- `_fresh_clash_nodes`（491-499）：`ClashProxy(self.proxies_key).fresh()`，挂在 `before_retry`。
- `_init_clash_server`（501-513）：`set_fresh(self.CLASH_FRESH)` + `set_mode("global")`，挂在 `before_start`。

下游 `lego.utils.proxies.ClashProxy` 是"外部代理服务控制面"的客户端；模板层只做策略开关，不直接发网络请求。**维护要点**：`proxies_key` 前缀约定是隐式契约，改前缀（如 `clash2`）会同时影响 `lego/packages/before_request.py:66-67` 的代理注入分支。

### 11.2.13 队列翻转（temp→current）委托（`v1.py:514-535`）

三个薄封装全部转发到 `QueueManager`（`depends/libs/queue_manager.py`）：

- `_reset_temp2current`（`v1.py:531-535`）→ `QueueManager.reset_temp2current`（`queue_manager.py:39-50`）：分组任务遍历 `queue_list` 中 `active_flag` 为真的子队列，否则单队列。
- `process_queue_temp2current`（`queue_manager.py:52-86`）：先抢 `startup_reverse_lock`（`queue_manager.py:25-37`，`timeout=15, block=False`，集群内仅一个实例成功），再判断 `queue.running(queue_name)==0` 且 temp 非空才 `temp2current`；异常只记日志；`finally` 释放锁。
- **清理路径是完整的**（`queue_manager.py:79-85`），但 `release_lock` 的失败只 `warning`，可能留下最长 15 秒的锁窗口。

### 11.2.14 初始化历史与请求记录上报（`v1.py:537-592`、`594-736`、`738-796`）

**`_record_history`（537-569）**：三个前置条件缺一不可——`module_id`、`history` 非空、`schedule_id`，且必须 `$is_master` 为真。消息体固定 schema 落到 `platform_ac_init_log`，`miss_ok=True`（允许元数据缺失）。`batch_id` 兜底用当天日期字符串（`555`）。

**`_set_global_config_id`（571-592）**：把 `GLOBAL_CONFIG_ID` 注入种子的 `$config` 字段（`$config` 决定 `DeploySpider` 用第几组 `download`/`parse`/`pipline` 配置，见 `deploy.py:100`、`220`、`297`）。
- `int` → 所有种子同一值；`list` → 字典种子随机取一个（`588` `random.choice`），**列表种子则把整个 list 塞进 `$config`**（`590`）——这与字典分支语义不一致，极可能是缺陷（下游 `load_config` 用 `config[index % len(config)]`，`index` 是 list 会直接 `TypeError`）。

**`_record_spider_info`（594-736）**：带本地缓存 + 过期时间刷新的 redis 写放大优化，是本文件最长的方法。逻辑要点：
- 取 `current_queue_id`：分组任务从 `seeds['$queue_id']`（列表取首元素）取；单队列取 `self.task_queue.queue_id`（`609-619`）。
- 本地缓存 `_spider_info_cache` 以 `f"{queue_name}_spider_info"` 为 key，保存 `start_time`/`current_queue_id`/`last_expire_refresh`（`636-644`）。
- 三类写：首次创建（`665-669`）、`current_queue_id` 变化（`674-691`）、6 小时到期刷新（`648-650`、`705-734`）；记录 TTL 固定 7 天（`697`、`712`、`727`）。
- **并发风险（源码事实）**：`self._spider_info_cache` 是普通 dict，`after_get_seeds` 在多线程取种子时并发进入；`hasattr` 懒初始化（`636-637`）存在"两个线程同时创建"的窗口，随后的读-改-写也没有任何锁。后果是重复的 redis `set`（幂等，代价是多写）与极少见的缓存覆盖。**不是数据损坏，但是可观测的额外写压力**。
- `queue.get_record(queue_name, exprs='spider_info')` 在 `need_refresh_expire` 分支会**再读一次 redis**（`708`），即"每 6 小时一次读+可能写"，成本可接受。

**`_put_records`（762-789）**：`SEEDS_KEY` 与 `REQ_RECORDS_TOPIC` 任一为空即返回（`763-764`）；`seeds_id` 用 `json.dumps(..., sort_keys=True, separators=(',',':'), default=str)` 生成稳定主键（`771-777`）；`modify_at` 用秒级时间戳（`784`）。走 `put_log` 而非 `items2kafka`，因此**不带 `$TOPIC` 覆盖**（`put_log` 内部会把 `topic` 当 `path`，`logs.py:43-51`）。

### 11.2.15 分组拦截与状态辅助（`v1.py:791-847`）

- `_intercept_task_by_queue_id`（791-796）：种子带 `$queue_id` 且对应队列 `active_flag` 为假时返回 `STATUS.SetAside`。返回 `STATUS` 枚举（而非 `FETTLE`）会被 `iter_events` 当作普通返回值 `yield` 出去——由调用方（`air.py` 的 `before_request` 链）理解 `SetAside` 语义。
- `seeds_group_info` / `update_queue_statistics`（798-825）→ `ReportingManager.seeds_group_info` / `update_queue_statistics`。
- `set_seeds_group_active` / `stop_seeds_group` / `start_seeds_group` / `set_is_last_cycle`（827-847）：全部先 `warnings.warn(DeprecationWarning)`，再类型检查 `SeedsQueueGroup`，最后转发 `set_queue_active` / `set_is_last_cycle`（`depends/libs/queues.py:305-316`）。**这是"保留但劝退"的 API 面**，维护时应继续保持告警而不是删除，否则会破坏存量项目。
- `bye`（849-874）：`status` 白名单 5 种；`_quit` 触发 `sockets.stop()`；`_wait>0` 则 sleep；`while _quit < 0: time.sleep(-_wait)` 是一个"负值 = 常驻等待"的怪分支（`873-874`）——**若 `_quit < 0` 且 `_wait == 0`，`time.sleep(0)` 会形成忙循环**。属可确认的缺陷模式（源码事实：无上限、无 sleep 间隔）。

### 11.2.16 `__main__` 自测块（`v1.py:877-880`）

```python
if __name__ == '__main__':
    BasicSpiderTemplates(
    )
```

空参实例化，**没有 `task_queue`/`sockets`**，实际会在 `factory.get_redis_db('tme', database=0)`（`v1.py:88-91`）处尝试访问资源平台。因此这段"自测"**依赖线上平台，不是离线冒烟**，直接运行会连外部服务——这是本章明确建议不要在受限环境执行的部分。

---

## 11.3 `depends/templates/v2.py`（11 行）

```python
from depends.templates import v1
class BasicSpiderTemplates(v1.BasicSpiderTemplates):
    """基础模板 : 相对于 v1 来说加入了代理池功能, 无需设置 proxies key 和 proxies redis 了"""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
```

- 事实：`v2.py:10-11` 的 `__init__` **只调用父类**，没有任何额外参数处理；类体除 docstring 外无其他成员。
- 因此 docstring 所述"加入代理池"并非在 v2 实现，而是由 `v1` 的 `PROXIES_REDIS_*`（`v1.py:56-60`）+ `before_start` 的 `set_proxies` 补丁（`v1.py:422-425`）共同完成。**v2 是"语义标记类"**，用于表达"我要用代理池"这一项目意图。
- 维护建议：不要让 v2 继续承载"看起来有实现"的错觉。若要真正实现"无需设置 proxies redis"，需要在 v2 里覆写 `PROXIES_REDIS_ALIAS`（比如按 `TASK_QUEUE_ALIAS` 推导），否则该项目意图没有任何运行时差别。

---

## 11.4 `depends/templates/v3.py`（14 行）

```python
class BasicSpiderTemplates(v2.BasicSpiderTemplates):
    """基础模板 : 相对于 v2 来说加入标准化入库组件"""
    def items2eskafka(self, **kwargs):
        super().items2kafka(**kwargs, flush=False)     # v3.py:10-14
```

- 唯一新增能力：`items2eskafka` **不 flush**。语义是把 item 先塞进 `storage.items2kafka` 的批量缓冲，由 `batch_size`/`timeout` 或显式 flush 驱动（`storage.py:26-47` 的 `flush` 参数）。
- 与 `v1.py:199` 的 `items2eskafka = items2kafka` 别名相比：v3 的覆写**切断了"改 `items2kafka` 就自动改 `items2eskafka`"的联动**。如果业务子类继续覆写 `items2kafka`（很常见，用于统一加字段），`items2eskafka` 仍走 v3 的 `super().items2kafka(...)` → 命中业务覆写，行为正确；但若业务子类只想改 `items2eskafka` 而忘了 v3 已定义，会出现"两个入口语义分叉"。
- 边界：`super().items2kafka(**kwargs, flush=False)` 在 Python 中要求 `kwargs` 里**不能已有 `flush`**，否则 `TypeError: got multiple values`。业务侧调用 `items2eskafka(items, flush=True)` 会直接炸——这是"参数不可覆盖"的硬约束。
- `depends/utils/curl2spider.py:40-50` 生成的 pipline 用 `"engine": "eskafka"`，实际经 `DeploySpider.item_pipline` 走引擎表，与 `items2eskafka` 方法是两条不同的落库路径（前者是配置化引擎，后者是代码直调）。维护时勿混用。

---

## 11.5 `depends/templates/v4.py`（20 行）

```python
from loguru import logger
try:
    from lego.core.spider.mitm import MitmSpider
except ImportError as e:
    logger.error(e); raise e            # v4.py:9-14
from depends.templates.v3 import BasicSpiderTemplates
class BasicMitmTemplates(MitmSpider, BasicSpiderTemplates):  # noqa
    pass                                # v4.py:19-20
```

- 结构事实：**多继承 fan-in**，把 `lego` 的 MITM spider（`lego/core/spider/mitm.py:25`，自身继承 `DeploySpider`）与 `depends` 的 v3 链（同样终结于 `DeploySpider`）合并。MRO 可线性化，因为两者共同祖先都是 `DeploySpider`。由此得到的实例同时具备：MITM 的 `Addon`/`_run_mitmproxy`/`consume`，以及 depends 的 `devents`/加锁/上报/队列管理。
- 依赖门禁：`mitmproxy` 不可用时 **`raise e` 而不是降级**（`v4.py:12-14`）。这意味着**只要有人 `import depends.templates.v4`，整个进程就硬依赖 mitmproxy**。因此业务项目应只在 MITM 项目里 import v4/mitm，普通爬虫项目不要为了"顺手"而引入。
- 文件头注释 `@File : mitm.py`（`v4.py:4`）是复制粘贴残留，不影响行为，但会误导 `grep`。
- 扩展点：`BasicMitmTemplates` 目前是空的 `pass`，是放置"MITM 通用逻辑"（例如统一 `f2seeds` 前置判断、统一 `response2flow` 改写）的最佳位置。

---

## 11.6 `depends/templates/v5.py`（125 行）

v5 的核心是**外部资源（resource）生命周期的托管**：代理/账号等"实体"从平台资源库领取、使用、退出时释放。

### 11.6.1 初始化与 atexit（`v5.py:19-27`）

```python
class BasicSpiderTemplates(v3.BasicSpiderTemplates):
    resources: List[Resource]
    entities = defaultdict(list)                    # 21  ★ 类级共享
    def __init__(self, **kwargs):
        super().__init__(**kwargs)                  # 24
        self._set_resources(**kwargs)               # 25
        atexit.register(self.release_entities)      # 26
```

- `entities` 是**类属性**（`v5.py:21`），实例只通过 `self.entities[...].append` 修改，即所有实例共享同一个 `defaultdict`。同进程多实例（含 `mq`/`mitm` 造的 listener 实例）会共享实体台账，`release_entities` 可能释放别的实例正在用的实体。**这是本章最重要的资源类缺陷候选**。
- `atexit.register(self.release_entities)`：绑定方法持有 `self` 强引用，**阻止 spider 被 GC**；并且只在解释器正常退出时执行——`os._exit`/kill -9 不会释放。释放失败的兜底只有 `logger.error`（`v5.py:97-98`）。

### 11.6.2 `_set_resources`（`v5.py:28-51`）

- 从 `kwargs.pop('$resources', [])` 取资源列表（`29`），按 `int(x['sort'])` 升序（`31`）。
- 有 sockets → 把整份 `fingerprint` 写入 `$fingerprint`，取 `task_pid`/`task_id`；无 sockets → `$fingerprint='{}'`，从 kwargs 取 `task_id`/`task_pid`（`32-40`）。
- 构造 `Resource(**resource, task_id=..., task_pid=...)`（`42-49`）；`Resource.__init__` 会把 `$fingerprint`/`$resource_kwargs` 回写环境（`depends/libs/resource.py:27-45`），**每构造一个 Resource 就多一次环境变量序列化**，资源多时有可观测开销。
- 无资源时 `self.resources = empty`（`51`），`empty` 的假值语义让 `if not self.resources` 成立（`v5.py:54`）。

### 11.6.3 `_set_proxy`（`v5.py:53-77`）

```python
if self.proxies_key or not self.resources: return            # 54-55
self.proxies_key = []; _need_proxy = False                   # 56-57
for resource in lego.universal.iterable(self.resources):
    if resource.resource_extra_field.get('is_proxy', False): # 59
        _need_proxy = True
        if not (resource.extra_param.get('superQueryParams') or resource.extra_param.get('superJsonQueryParams')):
            lego.logger.warning('未检测到 proxies 筛选, 设置为默认值')   # 62
            resource.extra_param['superQueryParams'] = [{... "val": "default" ...}]  # 63-65
        entity = resource.get(page_size=1)                   # 66
        if not (entity and entity.get('records')): continue   # 67-69
        proxy = entity['records'][0]                         # 70
        if proxy_key := proxy['extraField'].get('name', ''):  # 71
            self.add_used_entities(resource, proxy)          # 72
            self.proxies_key.append(proxy_key)               # 73
if _need_proxy and not self.proxies_key:
    raise Exception('设置了代理资源, 未获取到代理, 请检查')      # 76-77
```

要点：
- **坑位判定**：只在 `proxies_key` 为空且存在资源时才接管代理，因此显式传 `proxies_key` 的项目不会被资源池覆盖。
- **`extra_param['superQueryParams']` 就地写入默认筛选**：`extra_param` 是类属性 `{}`（`resource.py:18`），但实例化时被 `setattr(self, k, v)` 覆盖为传入的 dict（`resource.py:44-45`），所以此处修改的是**该 Resource 实例的字典**；不过若同一 dict 被多个 Resource 共享（`$resources` 复用同一配置对象）则互相污染。
- 名为"default"的兜底筛选意味着**默认会挑到打了 `default` 标签的代理**，这是一个隐式业务约定，需在项目文档中显式记录。
- 失败处理是"**至少一个成功即可**"：单个资源取不到实例只 `warning + continue`，全部失败才抛 `Exception`（`76-77`）。抛的是裸 `Exception`，不利于上层分类捕获。
- 时序：`_set_proxy` 被插到 `before_start` **最前面**（`v5.py:103-108`），晚于 `__init__` 里 `proxies_redis` 的建立，早于 clash 初始化（`v1.py:507` 判断 `proxies_key` 前缀）。显式传入字符串 `"clash"` 时，`_set_proxy` 提前返回，v1 随后执行 Clash 初始化。由 v5 资源填出的 `proxies_key` 是列表，即使内容为 `["clash"]`，其字符串表示也不以 `clash` 开头，因此跳过 v1 的启动初始化；请求阶段仍可按列表元素解析代理。

### 11.6.4 实体台账与释放（`v5.py:79-98`）

```python
def add_used_entities(self, resource, *entity_data):
    self.entities[resource.sort].append(*entity_data)          # 80 ★

def release_entities(self):
    if not self.entities: return
    try:
        entities = self.entities.copy()
        for sort, _entities in entities.items():
            if not _entities: continue
            resource = self.resources[int(sort) - 1]           # 91 ★
            entity_ids = [_["id"] for _ in _entities]          # 92
            resource.release(*entity_ids)                      # 94
            self.entities[sort].clear()                        # 95
    except Exception as e:
        lego.logger.error(e)                                   # 97-98
```

- `append(*entity_data)`（`80`）：调用方 `v5.py:72` 只传一个 `proxy`，因此实际等价于 `append(entity)`；但签名鼓励多参，**一旦传两个参数就 `TypeError: list.append() takes exactly one argument`**。属"签名误导型"缺陷。
- `self.resources[int(sort) - 1]`（`91`）：把 `sort` 当成 **1-based 下标**。而 `_set_resources` 只保证按 `sort` 排序（`31`），**不保证 `sort` 连续从 1 开始、也不保证唯一**。若配置 `sort=10`，`int(10)-1=9` → `IndexError`，被 `except` 吞成一行 error 日志，**实体就永久不释放**（直到平台锁超时）。这是可观测的资源泄漏路径。
- 释放语义：`Resource.release` → `network.ac_platform('RESOURCE', {'MTYPE':'UNLOCK_RESOURCE_ENTITY', ...})`（`resource.py:221-244`），支持 `DELAY`。
- 释放时机：仅 `atexit`。**没有 after_close 钩子版本的释放**，因此长驻进程（`forever=True` 的 listener 模式）不会提前释放资源。

### 11.6.5 v5 的 `devents` 覆写范式（`v5.py:100-109`）

```python
@property
def devents(self):
    d_events = super().devents
    d_events['before_start'] = [{"func": self._set_proxy}, *d_events.get('before_start', [])]
    return d_events
```

这就是全章推荐的扩展写法：**取父类 → 就地修改列表 → 返回**。因为 `devents` 是 property 且父类每次返回新 dict（`v1.py:249` 直接 return 字面量），`d_events` 可安全变更。

`__main__`（`v5.py:112-125`）是资源池的离线不友好示例（需要平台侧资源 id），可读但不可执行。

---

## 11.7 `depends/templates/mq.py`（89 行）

定位：**消息队列侧的"侧车"模板**，把外部消息（请求/响应体）转成 `lego.Request/Response`，再交给 listener 走标准解析/入库链路。

### 11.7.1 `Flow`：消息 → Request/Response（`mq.py:12-24`）

```python
class Flow(object):
    def __init__(self, **message):
        class MessageData(object): content = None      # 14-15
        data = MessageData(); data.content = message.get("requestBody")   # 17-18
        message["data"] = data                          # 19
        self.request = lego.Request(**message)          # 20
        message["content"] = message.get("responseBody")# 21
        response_message = {k: v for k, v in message.items() if k in lego.Response.__dict__.keys()}  # 22
        response_message["request"] = self.request      # 23
        self.response = lego.Response(**response_message)  # 24
```

- `requestBody` 被包装成带 `.content` 的匿名对象挂到 `Request.data`，使下游 `request.data.content` 可用（`mq.py:89` 的示例即验证这一点）。
- `message` 里其余键（如 `url`、`requestBody`、`responseBody`）通过 `Request.__init__` 的 `**kwargs → setattr` 变成请求属性（`lego/libs/network/request.py:184-185`）。
- **关键限制（源码事实）**：`Response` 用 `__slots__` 定义字段（`lego/libs/network/response.py:16-32`），`__slots__` 名字会作为描述符出现在类的 `__dict__` 中，因此 `k in lego.Response.__dict__` 实际保留的是**slot 名与类方法名**。`content` 不是 slot（真正的是 `_raw_content`），所以 `message["content"]`（第 21 行刚设的）**被过滤掉 → Response 的 content 恒为 `None`**。只有 `reason`/`status_code`/`headers`/`url`/`cookies` 等 slot 名能透传。
  影响：`mq.save` 里 `response = flow.response` 之后交给 listener 做解析（`mq.py:64-74`），**响应体为空**。若上游消息只给 `responseBody` 而不给可解析字段，解析链路拿不到正文字节。这不是安全漏洞，是**功能性缺陷**，且因为 `except Exception` 只 `logger.exception`（`mq.py:75-76`）不会被立刻发现。
- 维护建议（有证据）：显式构造 `lego.Response(content=message.get("responseBody"), ...)`，不要依赖 `__dict__` 反射白名单。

### 11.7.2 `BasicSpiderTemplates`（`mq.py:27-80`）

- `__init__`（`32-38`）：`concurrency` 默认 10；`task_name=None`（关键！否则 `v1.before_start` 会把 `make_seeds_started` 置 True，`v1.py:432-433`）；`self.redis` 单独用 `TASK_QUEUE_ALIAS` 建一个 Redis 连接；`self.pool = ThreadPoolExecutor(self.concurrency)`；`self.options = kwargs`。
- `submit_task`（`40-41`）：把 `save` 丢进线程池，**无背压、无返回值**，任务积压时内存上涨。
- `get_listen`（`43-54`）：`options` 更新为 `task_name=None, forever=True, task_queue=empty` → 实例化 → **再次** `ins.task_queue = empty` → `cls.Listener(ins=ins)` → `listener.run()`（内部 `ins.before_start()`，`air.py:2296`）。`@classmethod` 保证子类拿到自己的 Listener。
- `listener` property（`56-60`）：**懒加载单例**，首次访问 `get_listen(options=self.options)`；`self.options` 就是 `__init__` 收到的 kwargs（`38`），因此 listener 与原实例**共用同一份参数**（含 `$FLOW_KEYS` 等）。
- `save`（`62-76`）：`flow2seeds` 为空或 True 则跳过（`67-68`）；否则 `request.seeds = seeds`、`response.request = request`，再 `listener.get_result(obj=response, type='save')` → `Listener._interceptor` 按 `$requestType=='save'` 走 `STATUS.AfterPipline` 分支（`air.py:2207-2213`、`2262-2265`）。
- `flow2seeds`（`78-80`）：**扩展点**，默认 `{}`（即"不处理"）；子类必须覆写才会真正产生种子。

### 11.7.3 mq 的调用与下游

- 上游：外部 MQ/HTTP 消费器把 `{"url":..., "requestBody":..., "responseBody":...}` 交给 `BasicSpiderTemplates.get_listen(...)` 得到 listener，然后 `ins.submit_task(Flow(**msg))`。
- 下游：`listener.get_result` → `ins.on_consume(func(obj))` → `on_parsing`/`on_pipline` → `config["parse"]`/`config["pipline"]`（`deploy.py:292-468`、`470-562`）→ `items2kafka`/`items2eskafka`。
- 错误路径：`save` 里 `try/except` 只记日志（`75-76`）；`ThreadPoolExecutor` 的异常若不捕获会静默丢失（此处已捕）。
- 清理路径：**`self.pool` 从未 `shutdown`**，进程退出靠 atexit/守护；`listener` 的 `stop()`（`air.py:2297-2299`）在 mq 模板里没有调用点。
- `__main__`（`mq.py:83-89`）包含一段**真实业务样例**：一个电商详情页接口的完整 query 串（含 `pdduid`、`_oak_*` 等业务/会话字段）与一段**密文响应体**，域名也是真实业务域名。这些内容属于"真实业务地址与潜在凭证"，本章不复述；维护时可将其替换为脱敏样例或直接删除——**这是本章建议的第一优先级清理项**（仓库卫生 + 误用风险）。

---

## 11.8 `depends/templates/rpa.py`（142 行）

定位：**RPA/兜底请求形态**的模板。它把"每次请求"包装成"RPA 任务描述"，由 `on_rpa` 的实现方（子类）执行，模板负责事件链与异常上报。

### 11.8.1 `_when_on_request` 拦截器（`rpa.py:19-135`）

```python
def on_request(request: Request):
    try:
        S.request = request; S.seeds = request.seeds        # 25-26
        if request.seeds.get('$key'): key = request.seeds.get('$key')
        else: key = request.seeds                            # 27-30
        request.url = f'rpa://seeds={key}'                   # 31  ★ 伪 URL
        for fettle in STATUS.iter_events(_types=STATUS.BeforeRequest, ...):   # 33-42
            if isinstance(fettle, FETTLE):
                fettle.setdefaut('object', request); yield fettle; return     # 43-46
            else:
                if isinstance(fettle, Response):
                    fettle.request = fettle.request or request
                    yield self.on_parsing(fettle)            # 50-52
                elif isinstance(fettle, Items):
                    ...; yield self.on_pipline(fettle)       # 54-57
                elif inspect.isgenerator(fettle): yield fettle   # 59-60
        for response in universal.iterable(method(request)): # 62  ← 真正的子类实现
            S.response = response
            if self.statistics: ... 计数 ...                  # 64-74
            response.spider = request.spider
            response.request = response.request or request
            response.callback = request.callback or self.parse
            flag = False
            for fettle in STATUS.iter_events(_types=STATUS.AfterRequest, ...): # 79-89
                if isinstance(fettle, FETTLE): flag = fettle; break             # 90-92
                elif isinstance(fettle, Request):
                    yield FETTLE(name=STATUS.NewTask, object=fettle)            # 94-98
                elif isinstance(fettle, Items):
                    ...; yield self.on_pipline(fettle)                          # 100-104
                elif inspect.isgenerator(fettle): yield fettle                  # 106-107
            if isinstance(flag, FETTLE):
                flag.setdefaut('object', request)
                if flag.name == STATUS.Failure:
                    yield self.on_retry(request, response)   # 111
                else: yield flag                             # 113
                break
            yield self.on_parsing(response)                  # 116
    except KeyboardInterrupt as e: raise e                   # 118-119
    except Exception as e:
        STATUS.spark_events(_type=STATUS.ExceptionOccurs, ...)  # 121-133
```

逐点说明：

1. **`request.url` 被改写成 `rpa://seeds=...`**（`rpa.py:31`）。这不是可路由地址，而是"把种子压缩进 URL"的**标记约定**：凡 `rpa://` 前缀的 URL 都不应被真实下载器执行。构造时机是 `BeforeRequest` 事件**之前**，因此 `before_request` 链上的处理器（UA、代理）看到的是伪 URL——若某处理器依赖 host 解析（如按域名取代理），会拿到 `rpa` 而非真实域名。这是隐式契约，必须记录。
2. **`$key` 优先级**：种子有 `$key` 用它，否则用整个 `seeds`（`27-30`）。`request.seeds` 是 `lego.libs.models.queues.Item`（`request.py:185`、`219-225`），`f'rpa://seeds={key}'` 对 dict 会做 `str()` 拼接，**内容可能非常长**（整条种子进 URL）。边界：种子若含换行/特殊字符，URL 只是一段字符串标记，不会 URL-encode，属于"仅内部使用"的假设。
3. **`STATUS.iter_events` 的 `_events` 来自 `request.before_request`/`request.after_request`**（`rpa.py:36`、`82`），配合 `_target=self.fingerprint` 合并"请求级钩子 + 全局钩子"。`this=self, self=self` 的双写是为了兼容不同事件注册风格的处理器签名。
4. **短路语义**：`BeforeRequest` 阶段遇到 `FETTLE` 会 `yield` 后 `return`（`43-46`）——注意这里 `return` 退出的是**生成器**，意味着后续的 `method(request)` 根本不会执行（典型用途：跳过/拦截）。`AfterRequest` 阶段遇 `FETTLE` 则 `break` 出事件循环，再按 `Failure`/其他分流（`108-114`）。
5. **统计**：`self.task_queue.get_statistics_id(**request.seeds)` + `_total_number_of_requests` 懒初始化（`65-74`），并**绕开了基类可能不存在的属性**（注释明说避免直接访问 Lego 内部属性）。这是"防御式补丁"，若 lego 后续版本恢复该属性，会出现双份计数（**待核验**）。
6. **异常处理**：`KeyboardInterrupt` 必重抛（`118-119`）；其他异常走 `STATUS.spark_events(ExceptionOccurs, error=..., stack_info=traceback.format_exc(), args=[], kwargs={"request": request})`（`121-133`）——**只广播事件，不再抛出**。后果：`on_request` 的调用方（`AirSpider` 的调度循环）不会感知失败，请求被"静默吞掉"，只能靠事件订阅者统计。这是"可观测性依赖订阅方"的设计，若项目没有注册 `ExceptionOccurs` 处理器，故障不可见。
7. `on_request`（`137-139`）→ `for stuff in universal.iterable(self.on_rpa(request)): yield stuff`；`on_rpa` 抛 `NotImplementedError`（`141-142`）——**这是本章最明确的扩展点：子类必须实现 `on_rpa`**。

### 11.8.2 rpa 的信任边界

- `rpa://` 伪 URL + 种子内容拼进 URL：种子可能来自外部数据源，等于把外部字符串放进 URL。当前只做字符串标记，不解析、不执行，因此**不构成注入**；但若未来有代码对 `request.url` 做 `urlparse` 后取 `netloc`/`query` 并回调外部，就会把外部数据带进下游。
- `on_rpa` 的实现方常会驱动浏览器/本地自动化工具（RPA 语义）。**模板层不做任何沙箱或权限收敛**，因此"允许谁实现 `on_rpa`"就是唯一信任边界；维护时应要求 `on_rpa` 实现放在受审计的业务仓库，而不是可热加载的配置里。

---

## 11.9 `depends/templates/mitm.py`（252 行）

定位：**中间人（MITM）流量采集模板**，两个作用：① 用 `mitmproxy` 起一个监听代理；② 把命中的 flow 转成 `Request/Response` 并经 listener 走标准管线。

### 11.9.1 `BasicSpiderTemplates`（`mitm.py:29-196`）

- 类属性：`TOPIC`、`downloader`、`_listen`、`key=""`、`redis_key_pre=[]`（`30-35`）。
- `__init__`（`37-43`）：`concurrency` 默认 10、`task_name=None`，然后 `self.redis`（按 `TASK_QUEUE_ALIAS`）、`self.pool`、`self.options = kwargs`。与 `mq.py:32-38` 结构完全一致（同作者、同期代码）。
- `get_listen` / `listener`（`45-62`）：与 mq 同构的懒加载单例。
- `need_proxy`（`64-67`）：**恒返回 False**，并留了一行注释掉的 `return True`。说明"当前版本不走代理"是刻意关闭的开关，而不是遗漏。
- `proxy_by_request(flow, proxy='http://<内网代理>:45002')`（`69-76`）：把 flow 转成 `Request`，**硬编码** `proxies`，再 `request.to_response(downloader=self.downloader, hooks=True)`（`lego/libs/network/request.py:422-447`；`hooks=True` 会使用该 request 自带的 `before_request/after_request` 列表）。
  - **风险（源码事实）**：默认参数是源码里的一个内网 IP+端口。这既是"真实内网地址写死在公共包"，也是"默认走一个固定代理"。维护建议：改为必填参数 + 从配置读取，或至少改为 `None` 并在 `None` 时回落到 `self.proxies_key` 解析出的代理。
- `request_by_async_cffi`（`78-100`）：**函数内 import** `curl_cffi.requests.AsyncSession`，即 curl_cffi 是可选依赖。构造 `AsyncSession()` 后 `s.request(...)` 并 `asyncio.gather` 单任务——这里 `gather` 是多余的（等于 `await`），且 `AsyncSession` 未设置 impersonate/超时，属于"最小可用"而非生产态。
  - 组装 `lego.Response(content=..., headers=..., status_code=..., url=..., request=..., reason=..., cookies=request.cookies)`（`92-100`）：`cookies` 用的是**请求的 cookies 而不是响应的**，下游若依赖 `response.cookies` 做会话保持会拿错数据。
- `proxy_by_async_request`（`102-110`）：同上，走 async 版；内部注释保留了同步实现（`109`），便于切换。
- `save`（`112-126`）：**与 mq.save 的差异**——只判 `seeds is True` 就返回（`117-118`），**空 dict/None 也会继续执行**（mq 判 `not seeds`）。因此默认 `flow2seeds` 返回 `{}` 时，mitm 仍会 `get_result(obj=response, type='save')`，把空种子送进管线。是刻意（"全部流量都采集"）还是疏漏，**待业务确认**；从 `flow2seeds` 默认返回值看更像疏漏。
- `flow2request` / `flow2response`（`131-150`）：**每次都新建** `lego.Request`；`save` 里连续调两次（`114-115`）→ 两个不同 Request 对象，随后 `response.request = request`（`120`）覆盖成第二个。功能等价但多一次对象构造。
- `response2flow` / `response2flow_by_async`（`156-172`）：把一个 `lego.Response` 写回 mitmproxy 的 `flow.response`（`http.Response.make(...)`），用 `dict(response.headers)`；`Response.make` 不接收 reason，所以单独赋 `flow.response.reason`。
  - 边界：`http.Response.make` 的签名随 mitmproxy 版本变化（8.x/9.x/10.x 有别），此文件未做版本适配。
- `get_batch_by_key` / `get_seeds_by_key` / `get_redis_key_by_type`（`174-196`）：以 `redis_key_pre + key + 类名 + 类型` 拼 redis key（`195-196`），从 redis 读 `batch_data`/`seeds`；缺失时 fallback 到 `factory.get_batch_id('weekly')`（`181`）。这是 MITM 场景"流量侧不携带种子，靠旁路 redis 补上下文"的典型做法。
  - 风险：`json.loads` 无 try/except（`177`、`191`），redis 里脏数据会直接抛 `JSONDecodeError` 打断采集循环（`save` 内有 try 兜住，`get_listen` 路径没有）。

### 11.9.2 `MitmManager`：独立起代理（`mitm.py:199-248`）

- `parse_args`（`204-211`）：注入 4 个参数 —— `-p/--port`（默认 8888）、`-e/--eip`、`-c/--city`、`-k/--key`（默认 `uuid4()`）。注意 `-e/--eip` 与 `-c/--city` 在本文件内除了拼 `upstream` 之外没有其他用途（`220` 的 `check_eip` 调用被注释）。
- `get_options_by_args`（`213-229`）：
  - `sys.argv[1:]` 非空才 `parse_args()`（`216-217`），否则走默认 8888/regular。**这意味着在带参数的宿主进程里（例如被别的 CLI 启动），这个判断会误读宿主参数**——`ArgumentParser.parse_args` 遇到未知参数会 `SystemExit`。
  - `eip` 存在 → `mode = f'upstream:[服务地址]'`（`219`）；`MITM_VERSION > '8.0.0'` 时把 `mode` 包成 list（`222-223`）。**字符串比较版本号**：`'10.0.0' > '8.0.0'` 为 False，新版本上 mode 会退化为字符串而非 list。属可确定的缺陷候选。
  - 固定 `listen_host='0.0.0.0'`（`226`）——监听所有网卡。**这是本章最需要写进部署规范的信任边界事实之一**：默认即对网络暴露；应改为可配置并默认 `127.0.0.1`，或用防火墙/网络策略限制来源。
- `start`（`231-248`）：
  - `Options(**options)` → `Master(opts)` → `master.addons.add(*default_addons(), addon)`（`233-238`）。
  - **移除 `block` addon**（`239-240`）：mitmproxy 的 `block` addon 负责拦截"指向代理自身的请求"以防环路/被滥用，移除后代理可被用作通用转发器。`lego` 侧同名实现提供了 `block_global` 开关（`lego/core/spider/mitm.py:241-249`），而 depends 版本**无条件移除**。这是应当收回到配置开关的差异点。
  - `await master.run()` 外层 `logger.info("开启成功")` 的语义反了（`244-245`）：`master.run()` 是**阻塞到代理退出**，所以"开启成功"实际上打印在退出前。`except KeyboardInterrupt` 分支里 `master.shutdown()` + `logger.info("开启失败")`（`246-248`）同样把"用户中断"记成失败，日志会误导排障。
  - `KeyboardInterrupt` 之外没有 `except`，`Master` 初始化失败会原样抛出（合理）。

### 11.9.3 mitm 的信任边界与失败处理（仅架构层面）

- 该模板本质是一个**本地/内网可访问的 HTTP(S) 中间人代理**：所有经它的明文流量可被改写（`response2flow` 会替换响应体）。因此启用前必须明确：谁可以连这个端口、端口是否只在受控网段、是否需要上游认证。
- 防滥用机制现状：**被移除的 `block` addon + 固定 `0.0.0.0` + 无认证**，三者叠加意味着默认配置下"能连到端口的人都能把代理当转发器用"。改进方向（防御性，不涉及规避）：恢复 `block`、默认 `127.0.0.1`、加 `upstream` 白名单、记录来源 IP 与目标 host 的审计日志。
- 失败处理：`save`/`submit_task` 有 try（`113-126`）与线程池隔离（`128-129`）；`start` 只在 `KeyboardInterrupt` 做 shutdown；`master` 崩溃后**无自动重启**。

---

## 11.10 整体架构与数据流

### 11.10.1 分层视图

```
业务项目 (class Xxx(BasicSpiderTemplates)  + config{init,download,parse,pipline} + 类属性)
        │
        ├── depends/templates/v5 ── 资源池托管 (proxy/entity 领取与 atexit 释放)
        │        └ v3 ── items2eskafka(flush=False)
        │             └ v2 ── 代理池语义标记
        │                  └ v1 ── ★ 装配 + devents + 三个组合管理器 + 种子引擎包装
        │                       └ lego.DeploySpider ── config 四段解析引擎
        │                            └ lego.AirSpider ── 生命周期/_when_* 包装/事件分发
        │
        ├── rpa  ── 在 v5 之上把请求改写为 rpa:// 并委托子类 on_rpa
        ├── mq   ── 在 v3 之上把消息转 Request/Response 再喂 listener
        └── mitm ── 在 v4(=MitmSpider+v3) 之上起 mitmproxy 并把 flow 喂 listener
```

### 11.10.2 一次典型运行的数据流（单队列任务）

1. **实例化**：`v1.__init__`（`v1.py:82-119`）→ 环境变量 `$fingerprint`（若有 sockets）→ `queue_size` → `elasticsearch`/`kafka`/`proxies_redis` → `batch_id` → `task_queue` → `super().__init__`（lego 侧属性）→ `task_queue.spider = self` → 三个管理器。
2. **注册事件**：`before_start`（`v1.py:416-435`）→ 后台常驻 `_report` → 补丁 `set_proxies`/`from_elasticsearch`/`from_cos` → `DeploySpider.before_start`（注册 `config["events"]` + `guards`）→ `register_events(self.devents)`。
3. **`before_start` 事件链**（顺序由 `v1.py:311-321` 给出，`v5` 在最前插入 `_set_proxy`）：
   `_set_proxy`（v5）→ `_lock_table_policy` → `_init_clash_server` → `_reset_temp2current`。
   任何一步抛异常都会中止启动（`lock_table` 的 `errback=self.stop` 是唯一的"策略化关停"）。
4. **初始化（投放种子）**：`_when_run_init`（`v1.py:382-391`）包装父类 → `DeploySpider.make_seeds` 读 `config["init"]` → `load_engine` → 模板上的 `from_*`（`v1.py:75-80`、`146-171`）→ 每次 `yield` 前触发 `before_put_seeds` → `put_batch_id` 补 `batch_id`。补爬路径会通过 `_when_make_seeds` 覆写 `init_config`（`v1.py:403-414`）。初始化完成后 `_raise_if_init_failed()`。
5. **取种子**：父类取到种子 → `after_get_seeds` → `_set_global_config_id`（注入 `$config`）→ `_record_spider_info`（写 `spider_info`，7 天 TTL）。
6. **请求**：`before_request` → `_intercept_task_by_queue_id`（分组内失活队列 → `SetAside`）→ 父类 UA/代理/`set_proxies`（已被部分绑定 `proxies_redis`）。
7. **重试**：`before_retry` → `_fresh_clash_nodes`。
8. **响应**：`after_request` → `_put_records`（写 `platform_ac_request_log`）。
9. **解析/入库**：`before_pipline` → `add_seed_group_code_2_items`（打 `seed_group_code`）→ `parse`/`item_pipline` → `items2kafka`/`items2eskafka`。
10. **翻转/收尾**：`before_reverse` → `factory.default_kafka.flush`；`after_close` → `_report_fingerprint_after_close`（`is_safe_finished=False`）。上报循环 `_report` 每 5 秒一次（`reporting.py:74-102`，`statistics=False` 时直接退出）。

### 11.10.3 状态/错误/清理路径汇总

| 路径 | 触发 | 行为 | 证据 |
|---|---|---|---|
| 初始化致命错误 | `MakeSeedsInitError` | `_when_run_init`/`_when_run_spider` 抛 `fatal=True` 异常，主流程不重试 | `v1.py:369-401`、`make_seeds.py:36-50` |
| 加锁失败 | `LOCK_TABLE_POLICY` 为 str | 超时后 `self.stop` 关停 | `v1.py:475-477`、`public.py:187-221` |
| 加锁"假成功" | `batch_id`/`lock_list`/`schedule_id` 缺失 | 直接返回 True，不报错 | `public.py:183-184` |
| 代理资源失败 | 全部资源取不到实体 | 抛裸 `Exception` | `v5.py:76-77` |
| 实体释放失败 | `sort` 非 1..N 连续 | `except` 吞掉，仅 error 日志 → 资源泄漏 | `v5.py:88-98` |
| 队列翻转失败 | 抢锁失败/队列运行中 | debug 日志 + `finally` 释放锁 | `queue_manager.py:52-86` |
| 请求记录失败 | 无 `SEEDS_KEY`/`TOPIC` | 直接返回 None，静默 | `v1.py:763-764` |
| MQ 解析失败 | 任意异常 | `logger.exception`，任务丢弃 | `mq.py:75-76` |
| RPA 请求失败 | 任意异常 | 广播 `ExceptionOccurs`，不抛出 | `rpa.py:121-133` |
| MITM 保存失败 | 任意异常 | `logger.exception`，flow 丢弃 | `mitm.py:125-126` |
| 进程退出 | 正常退出 | `atexit` 释放实体 | `v5.py:26`、`82-98` |

---

## 11.11 扩展点清单（维护者名单）

| # | 扩展点 | 做法 | 位置 | 约束/坑 |
|---|---|---|---|---|
| 1 | 项目主体 | `class X(BasicSpiderTemplates)` + 类属性 | 业务项目 | 必须设 `BATCH_ID_ALIAS` 或 `batch_id`，否则加锁被跳过 |
| 2 | 四段配置 | `config = {"init":[], "download":[], "parse":[], "pipline":[]}` | `deploy.py:38-40`、`92-562` | `config["events"]` 也会被注册，与 `devents` 叠加 |
| 3 | 事件钩子 | 覆写 `devents` 并合并 `super().devents` | `v1.py:249-327`、`v5.py:100-109` | `match` 每次触发重新求值；`index` 为真值才生效（`mixin.py:407`） |
| 4 | 种子引擎 | `from_xxx(...)` 方法（`from_` 前缀必需）或 `staticmethod` | `v1.py:75-80`、`make_seeds.py:1067-1075` | 前缀缺失会被当作类路径 `load_object` |
| 5 | 补爬/上报/队列 | 组合管理器，可由子类替换实例属性 | `v1.py:115-117` | 管理器持有 spider 引用，替换需同接口 |
| 6 | 日志/落库 | 覆写 `put_log`/`items2kafka`/`items2eskafka` | `v1.py:173-199`、`v3.py:10-14` | `items2eskafka` 的 `flush` 不可外部覆盖 |
| 7 | 资源池 | `$resources` + 覆写 `_set_proxy` / `add_used_entities` | `v5.py:28-109` | `entities` 类级共享；`sort` 必须 1..N |
| 8 | RPA | 实现 `on_rpa(self, request)` | `rpa.py:137-142` | 必须 `yield`，且异常被吞 |
| 9 | MQ | 覆写 `flow2seeds` | `mq.py:78-80` | 返回 `{}`/True 都表示"不处理" |
| 10 | MITM | 覆写 `flow2seeds`、`need_proxy`、`response2flow`；在 `v4.BasicMitmTemplates` 上放通用逻辑 | `mitm.py:131-172`、`v4.py:19-20` | 空 `{}` 会被当成有效种子继续送管线 |
| 11 | 工厂替换 | `factory = MyFactory()` | `v1.py:34`、`factory.py:24-32` | 需实现 `default_kafka` 等 property |

---

## 11.12 离线推演（帮助理解，非执行结果）

> 以下为**静态推演**，未运行任何代码；结论基于上文的源码事实，凡推断均标注。

### 推演 A：单队列最简任务的启动链

假设业务类：

```python
class Demo(BasicSpiderTemplates):     # v1
    BATCH_ID_ALIAS = "weekly"
    TOPIC = "demo"
    SEEDS_KEY = ["id"]
```

- 实例化：`sockets` 未传 → `set_sockets` 不执行 → `$fingerprint` 不写（除非 v5 的资源逻辑写）→ `proxies_redis = factory.get_redis_db('tme', database=0)` → `batch_id = factory.get_batch_id("weekly")`（非空）→ `task_queue = factory.get_task_queue('jd')`（默认 `RedisQueue`）→ `super().__init__` 写 `queue_name`（若未传则是 `模块名:类名:对象id` 形式的默认值）。
- `before_start`：`add_background_task(self._report)` 开启 5 秒循环；`set_proxies` 被打上 `proxies_redis`；`DeploySpider.before_start` 注册 `config["events"]`；再注册 `devents`。
- 事件链 `before_start`：`_lock_table_policy` → `$lock_list` 未配置 → `lock_table` 因 `lock_list` 空而**直接返回 True**（`public.py:183-184`），即"没有加锁"；`_init_clash_server` → `proxies_key` 不以 `clash` 开头 → 返回；`_reset_temp2current` → 非分组 → 对主队列 `process_queue_temp2current`：抢 `startup_reverse_lock`（15s 非阻塞），成功且 `running()==0` 且 temp 非空才翻转。
- 投放：`config["init"]` 每条 → `load_engine` → `before_put_seeds` 补 `batch_id` → `put_seeds`。
- **推演结论**：若项目没配 `$lock_list`，模板层的"种子表加锁"是**静默不做**的；多机并发投放完全依赖 redis 队列自身的原子性。这是最容易误判的一点。

### 推演 B：分组任务 + 补爬

- `group_config` 下发 → `v1.py:99-105` 让 `TASK_QUEUE_KWARGS` 带上 `SeedsQueueGroup`（并**污染类属性**）。
- 初始化走 `from_seeds_group`（`v1.py:163-171`）→ `make_seeds.from_seeds_group`（`make_seeds.py:1017-1130`）→ 每个子队列抢 `master` 锁、起续锁线程（`make_seeds.py:1035-1058`）、按 `init_config["engine"]` 反射取引擎。
- 业务侧调用 `run_seeds_group_init(group_config=...)`（`v1.py:329-359`）→ `MakeupTaskManager`（`makeup_task.py:30-216`）：
  - 非分组任务 → 立即返回 `{"success": False, "result": "当前任务非种子分组任务"}`；
  - 无 `group_config` → `{"success": False, "result": "未识别下发的分组任务"}`；
  - 否则**立即返回 `{"success": True}`**，真正的投放跑在 `add_background_task(start_make_seeds)` 里（`makeup_task.py:210-216`）。**返回值不代表投放完成**，只代表"已提交"。
- 后台流程：新建带 `group_config` 的 `task_queue` → `init_queue_size = max(配置, 当前 size)*2`（`makeup_task.py:104-107`）→ 循环 `spider.make_seeds(...)` → `put_seeds(where="init", update_cnt=True)` → `FETTLE` 分流（Shutdown 提前结束 / Success 移除已投放）→ 正常结束写 `finish`/`queue_id`、删临时记录、`init_history_report_platform`；异常则写 `exception` 并**重新抛出**（`makeup_task.py:199-206`）。
- **推演结论**：补爬是一条"**独立队列 + 独立 size**"的旁路，主流程继续消费原队列；补爬期间的报错会写到 history 的 `exception` 字段并上报平台，但**不会中断主任务**（后台任务异常由 lego 后台任务机制处理，见 `air.py` 的 background 部分，本章未逐行读）。

---

## 11.13 优化候选（带证据与验证方式）

> 全部为"候选"，本章未做任何修改与验证执行。

1. **`v5.entities` 改为实例级 + 修 `append`**
   - 证据：`v5.py:21`（类级 `defaultdict`）、`v5.py:79-80`（`append(*entity_data)`）。
   - 变更：`__init__` 里 `self.entities = defaultdict(list)`；`add_used_entities(self, resource, entity)` 单参 `append(entity)`。
   - 验证：离线构造两个 `BasicSpiderTemplates` 实例（stub 掉 factory/redis），断言 `a.entities is not b.entities`；对 `add_used_entities` 传两参应 `TypeError` 而非静默半成功。

2. **`v5.release_entities` 用 sort→Resource 映射替代下标**
   - 证据：`v5.py:91`。
   - 变更：`self._resource_by_sort = {int(r['sort']): r}`；释放时 `continue` + `warning`（不吞异常）。
   - 验证：配置 `$resources=[{sort:3,...}]` 并注入 fake `Resource.release`，断言 `release` 被调用 1 次而不是抛 `IndexError`。

3. **`v1.before_start` 幂等化**
   - 证据：`v1.py:422-427`（`functools.partial` 就地叠加，模块级 `set_proxies` 被替换）。
   - 变更：用实例标记 `if not getattr(self, '_patched', False): ...` 或把 `proxies_redis` 通过 `spider` 属性传递，避免改模块全局。
   - 验证：连续两次调用 `before_start`（stub 依赖），断言不出现 `TypeError: multiple values`，且 `before_request.set_proxies` 在进程内只被替换一次。

4. **`mq.Flow` 放弃 `Response.__dict__` 白名单**
   - 证据：`mq.py:21-24` vs `lego/libs/network/response.py:16-32`（`__slots__`，无 `content`）。
   - 变更：显式 `lego.Response(content=message.get("responseBody"), status_code=..., headers=..., url=..., reason=...)`。
   - 验证：`Flow(requestBody="a", responseBody=b"\x01\x02", url="[服务地址]").response.content == b"\x01\x02"`（当前实现为 `None`）。

5. **`mitm` 的版本比较与默认代理**
   - 证据：`mitm.py:222`（字符串比较）、`mitm.py:69`/`102`（硬编码内网代理默认值）。
   - 变更：`packaging.version.parse(MITM_VERSION) > parse("8.0.0")`；`proxy` 默认 `None`，`None` 时回落到 `self.proxies_key`/`proxies_redis`。
   - 验证：单测覆盖 `"8.0.1"/"9.0.0"/"10.0.0"` 三种版本字符串；静态检查确认公共包内无内网 IP 字面量。

6. **`mitm` 恢复 `block` addon + 监听地址可配置**
   - 证据：`mitm.py:226`（`0.0.0.0`）、`mitm.py:239-240`（无条件移除 `block`）；对照 `lego/core/spider/mitm.py:241-249` 的 `block_global` 开关。
   - 变更：`listen_host` 默认 `127.0.0.1`；`block` 是否移除由 `options['block_global']` 决定，并记录审计日志。
   - 验证：以 `block_global=False` 启动，断言 `addons.get("block")` 仍存在；`options` 未给 `listen_host` 时断言为 `127.0.0.1`。

7. **`v1._set_global_config_id` 列表种子分支**
   - 证据：`v1.py:586-591`（`list` 分支给每个种子塞整个 list）。
   - 变更：与 dict 分支一致，`random.choice` 逐条。
   - 验证：`global_config_id=[0,1]` + 列表种子，断言每个种子的 `$config` 是 int。

8. **`v1.bye` 的忙循环**
   - 证据：`v1.py:873-874`（`_quit < 0` 且 `_wait == 0` → `sleep(0)`）。
   - 变更：`time.sleep(max(_wait, 1))` 或直接拒绝该组合并抛 `ValueError`。
   - 验证：静态检查 + 单测（`_quit=-1, _wait=0` 时函数不应 100% CPU）。

9. **`_record_spider_info` 缓存加锁**
   - 证据：`v1.py:636-737`（无锁读改写）。
   - 变更：`threading.Lock` 或每线程缓存；写 redis 用 `set` + `expire` 的 pipeline。
   - 验证：并发 50 线程调用 fake queue，统计 `set_record` 次数应显著低于 50（当前实现可能接近 50）。

10. **`mq.py`/`mitm.py` 的演示代码脱敏**
    - 证据：`mq.py:83-89`（真实业务请求体/密文响应体/域名）。
    - 变更：替换为 `{"url": "[服务地址]", "requestBody": "{}", "responseBody": ""}`。
    - 验证：对公共包做 secret/域名扫描，`depends/templates/` 应零命中。

---

## 11.14 源码事实 vs 待核验假设

**源码事实（可直接引用行号）**
- 继承链与成员：`v1.py:28`、`v2.py:4`、`v3.py:4`、`v4.py:19`、`v5.py:19`、`mq.py:27`、`rpa.py:17`、`mitm.py:29`。
- `v2` 无功能增量：`v2.py:10-11`。
- `devents` 全表：`v1.py:249-327`；v5 插入方式：`v5.py:100-109`。
- `before_start` 的四步与两次 `register_events`：`v1.py:416-435`；父类注册 `config["events"]`：`deploy.py:42-54`。
- `lock_table` 在参数缺失时返回 True、失败固定 sleep 60：`public.py:183-184`、`219`。
- 初始化失败双通道：`v1.py:369-380`、`make_seeds.py:41-50`。
- `Response` 用 `__slots__` 且无 `content` slot：`lego/libs/network/response.py:16-32`。
- `Empty` 的 `__setattr__` 为 no-op：`lego/libs/__init__.py:10-11`。
- `v5.entities` 为类属性：`v5.py:21`；按下标取 resource：`v5.py:91`。
- `mitm` 移除 `block` addon、监听 `0.0.0.0`、字符串版本比较：`mitm.py:239-240`、`226`、`222`。

**待核验假设（需实际运行/环境确认，本章未验证）**
- `busy_type`（`v1.py:73`）与 `make_seeds_started`（`v1.py:119`、`433`）的读取方：在 `depends`/`lego` 内按字面量检索无命中，推断由平台侧或外部脚本读取。
- `mitmproxy` 新版本（≥10）下 `http.Response.make`、`Options`、`Master` 的兼容性：本文件无版本适配分支，只能靠实测。
- `lego` 是否会在某些路径重复调用 `before_start`：若会，则 11.13 候选 3 立刻从"改进"升级为"必修"。
- `rpa` 环境中 lego 是否仍设置 `_total_number_of_requests`：影响 `rpa.py:66-74` 的防御代码是否变成双计数。
- `mitm.BasicSpiderTemplates.save` 对空 `{}` 种子的处理是刻意还是缺陷：需业务确认（对照 `mq.py:67`）。
- `storage.items2kafka(flush=False)` 的实际落库延迟：取决于 `batch_size` 与外部 flush 触发点，需在测试环境观测。

---

## 11.15 文件清单与实际读取行号

安装根：`D:/envs/lego_312/Lib/site-packages/`；下表路径为相对 `depends/templates/` 的路径。

| 文件 | 总行数 | 实际读至 | 说明 |
|---|---|---|---|
| `depends/templates/__init__.py` | 6 | 第 6 行（EOF） | 仅编码/作者/日期注释，无代码；已确认无导出 |
| `depends/templates/v1.py` | 880 | 第 880 行（EOF） | 分 4 段读取：1-220、220-470、470-700、700-880，无跳读 |
| `depends/templates/v2.py` | 11 | 第 11 行（EOF） | 全文 |
| `depends/templates/v3.py` | 14 | 第 14 行（EOF） | 全文 |
| `depends/templates/v4.py` | 20 | 第 20 行（EOF） | 全文 |
| `depends/templates/v5.py` | 125 | 第 125 行（EOF） | 全文 |
| `depends/templates/mq.py` | 89 | 第 89 行（EOF） | 全文；`__main__` 中真实业务样例未复述 |
| `depends/templates/rpa.py` | 142 | 第 142 行（EOF） | 全文 |
| `depends/templates/mitm.py` | 252 | 第 252 行（EOF） | 全文；源码中的内网默认代理地址未复述 |

**未读完的范围**：`depends/templates/` 范围内无未读完文件（9/9 全部读到 EOF）。

**为理解上下文而额外只读的相关文件（非本章穷尽对象，未逐行读完）**

| 文件 | 读取行段 | 用途 |
|---|---|---|
| `depends/__init__.py` | 1-47（EOF） | 确认 depends 对 lego 的硬依赖与埋点副作用 |
| `depends/version.py` / `depends/VERSION` | 1-13 / 全文 | 版本确认（`2.3.beta43`） |
| `depends/libs/factory.py` | 1-120 | `get_task_queue`/`get_redis_db`/`get_batch_id`/property 契约 |
| `depends/libs/queue_manager.py` | 1-86（EOF） | 队列翻转与锁的实现 |
| `depends/libs/queues.py` | 类/方法签名清单 | `SeedsQueue`/`SeedsQueueGroup` 接口面 |
| `depends/libs/resource.py` | 1-260 | `Resource.get/lock/release/report` 与 `$fingerprint` 环境写入 |
| `depends/packages/make_seeds.py` | 1-60、454-470、585-600、638-650、864-880、960-975、1017-1130 | `MakeSeedsInitError`、各 `from_*` 签名、`from_seeds_group` 反射与锁续期 |
| `depends/packages/public.py` | 1-60、162-232 | `lock_table` 语义、`add_seed_group_code_2_items` |
| `depends/packages/makeup_task.py` | 1-217（EOF） | 补爬任务全流程 |
| `depends/packages/reporting.py` | 20-180 | `report`/`report_fingerprint`/信息构造 |
| `depends/packages/logs.py` | 20-80 | `put_log` → `items2kafka` 路由 |
| `depends/packages/storage.py` | 26-90 | `items2kafka` 参数（`flush`/`batch_size`/`timeout`） |
| `depends/utils/curl2spider.py` | 1-80 | templates 的唯一模板消费者与代码生成契约 |
| `lego/core/spider/deploy.py` | 1-566（EOF） | 四段配置引擎与 `config["events"]` 注册 |
| `lego/core/spider/air.py` | 60-200、1198-1230、1308-1340、1505-1530、2190-2330 | `__init__` 属性面、`_when_*`、`Listener` |
| `lego/core/mixin.py` | 380-500 | `register_events`/`from_settings`/`put_settings`/`fmt_settings` |
| `lego/core/spider/mitm.py` | 1-60、194-340 | `MitmSpider` 与 `block_global` 对照实现 |
| `lego/state.py` | 326-390 | `iter_events`/`generator` 的 `FETTLE` 短路语义 |
| `lego/libs/__init__.py` | 1-27 | `Empty` 语义 |
| `lego/libs/network/response.py` | 15-70 | `Response.__slots__` |
| `lego/libs/network/request.py` | 101-190、422-447 | `Request.__init__`、`to_response` |
| `lego/packages/before_request.py` | 44-70 | `set_proxies` 签名与 `clash` 前缀分支 |

**声明**：本章未执行任何测试、未导入任何包、未启动任何服务；文中所有"验证方式"均为待执行的建议。行号均来自上述实际读取，未作推断补全。
