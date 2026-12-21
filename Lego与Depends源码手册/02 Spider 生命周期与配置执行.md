# 第 2 章　Spider 的生命周期和配置执行

> 目标读者：需要长期维护 `lego-swa` 2.3b70 的工程人员。
> 本章只覆盖 `lego/core/spider/` 目录下的 4 个源文件，并向下追踪到它们直接依赖的
> `lego/core/mixin.py`、`lego/core/views.py`、`lego/state.py`、`lego/libs/models/queues.py`、
> `lego/libs/network/*`、`lego/packages/*`、`lego/core/dispatcher.py`。
> 所有结论均来自静态走读，未导入执行包、未连外网、未运行任何测试；涉及运行期行为的推断已显式标注为“待测假设”。

安装位置（本章所有相对路径均以此为根）：

```
D:/envs/lego_312/Lib/site-packages/
```

---

## 0. 本章范围与阅读方法

### 0.1 穷尽范围

`lego/core/spider/` 下全部 `.py`（共 4 个文件、3257 行）：

| 相对路径 | 行数 | 角色 |
|---|---|---|
| `lego/core/spider/__init__.py` | 11 | 导出别名，`Spider = BaseSpider = AirSpider` |
| `lego/core/spider/air.py` | 2305 | 基础爬虫 `AirSpider`：生命周期骨架 + 全部 `_when_*` 装饰器 + 内置 Listener |
| `lego/core/spider/deploy.py` | 566 | 配置式爬虫 `DeploySpider`：把 JSON/YAML 类配置编译成四段流程 |
| `lego/core/spider/mitm.py` | 375 | 中间人代理爬虫 `MitmSpider`：用 mitmproxy 做被动流量驱动 |

### 0.2 事实基线

- 版本来源：`lego_swa-2.3b70.dist-info/METADATA`，配套 `depends-swa 2.3b43`。
- 本章引用的行号均以本次走读的实际文件为准，末尾“文件清单与读取行号”逐文件核对到 EOF。
- 源码中大量使用 `# noqa`、`settings = dict(...)` 这类“占位/无效代码”，本章会指出哪些是**真正生效**的、哪些是**死代码**，避免维护者被误导。

---

## 1. 三者的继承关系与总体流程

```
lego/core/spider/__init__.py:1-11
    __all__ = [Spider, BaseSpider, AirSpider, DeploySpider]
    Spider = BaseSpider = AirSpider          # 位置 10

PanguClass (mixin.py:133)  ←  MetaForPangu 元类（mixin.py:24）
   └ MixinTask (mixin.py:615)              # 调度器 + 任务名路由 + 状态集合
        └ AirSpider (air.py:39)            # 代码式爬虫
             └ DeploySpider (deploy.py:15) # 配置式爬虫
                  └ MitmSpider (mitm.py:25)
```

`__init__.py:10` 的别名意味着：用户写 `from lego import Spider` 拿到的是 `AirSpider`；`DeploySpider` / `MitmSpider` 必须显式导入。

一条完整任务链（代码式路径）的概念流：

```
用户实例化 MySpider()            → MetaForPangu.__call__ (mixin.py:29)
  ├ get_instance()               → __init__ / modify_ins / install / after_init
  └ task_name 非空 → start_task  → ins.run()  (mixin.py:66-131)
        run  = _when_run(run)    (mixin.py:204)   ← 装饰器在 modify_ins 中套上 (mixin.py:58-64)
        MixinTask.run            (mixin.py:657)   按 task_name 找到 run_all / run_init / run_spider
          run_all                (air.py:455)     ← _when_run_all (air.py:1677)
            ├ InitThread: run_init   (air.py:149) ← _when_run_init (air.py:1308)
            └ run_spider             (air.py:369) ← _when_run_spider (air.py:1505)
                  get_seeds          (air.py:700) ← _when_get_seeds (air.py:1416)
                  submit             (air.py:755) → dispatcher.create_task
                        on_consume   (air.py:1041) ← _when_on_consume (air.py:2085)
                          on_request (air.py:996)  ← _when_on_request (air.py:1771)
                          on_parsing (air.py:1013) ← _when_on_parsing (air.py:1895)
                          on_pipline (air.py:1027) ← _when_on_pipline (air.py:1969)
```

---

## 2. 生命周期的真正根：`MetaForPangu` 与 `_when_*` 装饰器

维护者最容易误判的一点：`AirSpider` 里 `run_init` / `run_spider` / `get_seeds` / `put_seeds` / `on_request` / `on_parsing` / `on_pipline` / `on_consume` / `make_seeds` / `make_request` 的**方法体并不是最终被调用的实现**。元类在实例构造完成时把它们替换成了 `_when_xxx` 返回的包装闭包。

### 2.1 元类的四步动作

`lego/core/mixin.py:29-131`（`MetaForPangu.__call__`）：

1. `get_instance()`（`mixin.py:31-48`）：
   - `ins = type.__call__(cls, *args, **kwargs)` → 走真正的 `__init__`；
   - `ins._status = set()` → 状态位集合在这里被**重置**；
   - `modify_ins(ins)`；
   - `install(...)`（只执行一次）；
   - `after_init(...)`（每次构造/重建都执行）。
2. `modify_ins()`（`mixin.py:58-64`）：
   ```python
   blocker_methods = filter(lambda x: x.startswith('_when_'), dir(ins))
   for blocker_method in blocker_methods:
       raw_method_name = blocker_method.replace("_when_", "", 1)
       raw_method = getattr(ins, raw_method_name)
       method_wrapper = getattr(ins, blocker_method)
       raw_method and setattr(ins, raw_method_name, method_wrapper(raw_method))
   ```
   即**按名字配对**：存在 `_when_X` 就把实例属性 `X` 覆盖为包装版本。`dir(ins)` 含继承成员，因此 `PanguClass._when_run` 也会覆盖 `MixinTask.run`。
3. `start_task`（`mixin.py:66-131`）：
   - 循环：`re_init(ins)`（重新 `__init__` + `after_init`）→ `ins.run(...)` → 读 `repeat`（`datetime`、`int/float` 秒、`dict` 转 `timedelta`）→ `time.sleep(interval)`；
   - 无 `repeat` 时直接 `return ins`（单次执行）；
   - `KeyboardInterrupt` 直接透传，不吞。
4. 调度分支（`mixin.py:104-131`）：`kwargs['trigger']` 或实例 `trigger` 存在时，交给 `lego.utils.scheduler.Scheduler`；`start_now` 从 `kwargs` 或环境变量 `LENVS.start_now` 读取。

### 2.2 **实例化即运行**

`mixin.py:104-107`：

```python
task_name = kwargs.get('task_name') or getattr(instance, 'task_name', None)
if not task_name: return instance
```

而 `AirSpider` 的默认 `task_name="all"`（`air.py:86`）。因此：

- `MySpider()` 会**阻塞**跑完整个任务再返回实例；
- 想“只构造不运行”必须显式传 `task_name=None`。包内正是这么用的：`AirSpider.listen()` 在 `air.py:2192-2197` 里把 `task_name` 设为 `None`。

这是维护时的第一条硬约束：**任何在 `__init__` 之外的准备工作都必须放在 `install` / `after_init`，否则会被“构造即启动”打断。**

### 2.3 装饰器清单（谁包装了谁）

| 被包装方法 | 包装器 | 位置 | 关键语义 |
|---|---|---|---|
| `run` | `PanguClass._when_run` | `mixin.py:204-267` | `before_start` 重试上限；`method` + `before_close` 循环 |
| `before_start` | `PanguClass._when_before_start` | `mixin.py:306-336` | 触发 `BeforeStart` 事件；`True→Success` / `False→sleep(60)+Failure`；`finally` 打 `BeforeStart` 状态位 |
| `before_close` | `PanguClass._when_before_close` | `mixin.py:352-395` | 触发 `BeforeClose`；`finally` 触发 `AfterClose` 并 `STATUS.clear_events(target)` |
| `make_seeds` | `AirSpider._when_make_seeds` | `air.py:1198-1225` | survey 模式替换种子来源 |
| `put_seeds` | `_when_put_seeds` | `air.py:1227-1306` | 投放前后事件、指纹重建、断点/对账日志 |
| `run_init` | `_when_run_init` | `air.py:1308-1414` | `OnInit` 状态位、`BeforeInit/AfterInit`、异常重试 |
| `get_seeds` | `_when_get_seeds` | `air.py:1416-1503` | `BeforeGetSeeds`、并发额度、空种子/批量种子注入、`AfterGetSeeds` |
| `run_spider` | `_when_run_spider` | `air.py:1505-1675` | `dispatcher.start()`、心跳后台线程、`OnSubmit`、`BeforeSubmit/AfterSubmit` |
| `run_all` | `_when_run_all` | `air.py:1677-1718` | `Wait` 状态位与一次性解除 |
| `make_request` | `_when_make_request` | `air.py:1720-1765` | `Item` 化、`BeforeMakeRequest`、绑定 `spider`/`seeds` |
| `on_request` | `_when_on_request` | `air.py:1768-1893` | 批量模式、`BeforeRequest/AfterRequest`、统计、重试、解析衔接 |
| `on_parsing` | `_when_on_parsing` | `air.py:1895-1967` | 返回值分派（`Items`/`Request`/`Response`/裸数据） |
| `on_pipline` | `_when_on_pipline` | `air.py:1969-2083` | pipline 前后事件、子 `Items` 树、批量续投 |
| `on_consume` | `_when_on_consume` | `air.py:2085-2173` | 双队列状态机，`FETTLE` 语义集中实现 |

注意 `modify_ins` 用 `dir(ins)`，所以 `DeploySpider` 覆写的 `make_seeds`/`make_request`/`parse`/`item_pipline` 也会被同样包装（`parse`、`item_pipline` 本身没有 `_when_` 对应项，因此不包装）。`MitmSpider` 覆写 `run_spider`（`mitm.py:270`）后，`_when_run_spider` 的包装**同样会套在它上面**——即 `MitmSpider.run_spider` 也运行在 `dispatcher.start()` / `OnSubmit` / 心跳线程的框架内，而它自己又在函数体里 `create_future(self._run_mitmproxy)` 并空转等待（`mitm.py:270-287`）。这是理解 `MitmSpider` 的关键前提。

### 2.4 状态位（`_status`）

`mixin.py:478-533`：`put_status` / `remove_status` / `is_on` / `status`。状态集合只有几个用途：

- `STATUS.Wait`（`air.py:1691` 打入，`air.py:1693` 一次性事件解除）：`run_all` 用忙等 `while self.is_on(STATUS.Wait): pass`（`air.py:461-463`）等初始化线程把 `BeforeInit` 事件跑完。**这是忙等空转，无 sleep**，见 §18 优化候选。
- `STATUS.OnInit`（`air.py:1326` 打入，`air.py:1410` 移除）：`run_spider` 用 `not self.is_on(STATUS.OnInit)` 判断“初始化还没完，不许退出”（`air.py:414`）。
- `STATUS.OnSubmit`（`air.py:1577` 打入，`air.py:1670` 移除）。
- `STATUS.BeforeStart` / `BeforeClose`（`mixin.py:334` / `391`）仅出现在 `status` 字符串里，用于上报。

---

## 3. AirSpider 的构造期配置装配

### 3.1 类属性开关（可被子类覆盖）

`air.py:48-64`：

| 属性 | 默认 | 用途 / 约束 |
|---|---|---|
| `AUTO_REVERSE_FAILURE` | `0` | >0 时每轮把 failure 队列翻回，单位秒；`run_spider` 会警告 <600（`air.py:377-378`） |
| `MAX_FAILURE_COUNT` | `0` | 传给 `remove_seeds(max_failure_count=...)`；警告 <5（`air.py:379-380`） |
| `QUEUE_REPORT_KEY` | `[]` | 额外心跳键，`is_empty` 判断前会先看这些键是否存在（`air.py:420`） |
| `IGNORE_FAILURE_EXCEPTIONS` | 6 项超时/代理异常名 | 这些异常**不**累计 `request.retry`（`air.py:943-944`） |
| `NULL_QUEUE_CHECK_INTERVAL` | `10` | 空队列分支的固定休眠（`air.py:445`） |

### 3.2 默认 settings 与优先级

`air.py:85-106` 定义默认 settings，随后 `self.fmt_settings(...)`（`mixin.py:464-476`）合并三方：

```
优先级（从低到高）：
  settings 默认  <  全局 settings 字典  <  kwargs(动态配置)  <  类属性（hasattr 命中）
```

`fmt_settings` 的实现要点（`mixin.py:464-476`）：

```python
user_settings = {k: getattr(self, k) for k in default_settings.keys() if hasattr(self, k)}
global_settings = dynamic_settings.pop('settings', user_settings.pop('settings', default_settings['settings']))
global_settings = universal.load_object(global_settings)   # 支持 "module:attr" 字符串
default_settings.update({**user_settings, **global_settings, **dynamic_settings})
```

`kwargs` 里所有未被 `MixinTask.__init__` 显式 pop 的键，都会在 `mixin.py:654-655` 通过 `put_settings` 变成实例属性：

```python
for k, v in settings.items():
    self.put_settings(k, v)
```

**这解释了 `from_settings('init.threshold')` 这类点号键为何能工作**：`put_settings` 就是 `setattr`（`mixin.py:453-461`，还带 `universal.lazy` 惰性求值），所以只要调用方以 `**{"init.threshold": 5}` 形式传参，实例上就真的存在名为 `init.threshold` 的属性，`hasattr/getattr`（`mixin.py:432-451`）即可命中。包内**没有**任何把嵌套 dict 展开成点号键的代码（本包内仅 `deploy.py:100` 和大量 `air.py` 读取点号键，无写入点），因此“嵌套配置自动展开”属于待测假设，默认按“必须点号传参或 `put_settings`”理解。

`AirSpider.__init__` 里 `kwargs.get('schedule')` / `kwargs.get('trigger')`（`air.py:81-82`）是**纯空语句**（结果被丢弃），真正的 schedule/trigger 处理在 `MixinTask.__init__`（`mixin.py:641-642`）和 `MetaForPangu.__call__`（`mixin.py:115`）。

### 3.3 队列名默认值

`air.py:92`：

```python
queue_name=f'{self.__class__.__module__}:{self}'.replace('.', ':')
```

`str(self)` 来自 `PanguClass.__str__`（`mixin.py:269-270`），返回类名。所以队列名形如：
`myapp:spiders:MySpider`（模块点号被替换为冒号）。这是多实例共用/隔离的唯一默认键，**修改模块路径或类名会改变队列名**，需要迁移队列时特别注意。

### 3.4 `after_init`：两处子类行为

- `AirSpider.after_init`（`air.py:135-137`）：`if self.survey is not None: self.task_queue = self.survey_queue`。即勘测模式下，**种子队列被替换为勘测队列**，后续所有 `get_seeds`/`put_seeds` 的默认目标都变了。
- `DeploySpider.after_init`（`deploy.py:87-90`）：把 `config['base']` 里**未被 kwargs 覆盖**的键写入实例（`put_settings`），这也是配置式爬虫“基础开关”进入实例属性的通道。

### 3.5 调度器与统计容器

`MixinTask.__init__`（`mixin.py:647-655`）创建 `Dispatcher(threads=concurrency, coroutines=coroutines, sentinel=...)`，并记录 `self.start_time`。`AirSpider.__init__`（`air.py:122-125`）额外准备两个统计字典 `_total_number_of_requests` / `_number_of_failure_requests`（值类型 `FastWriteCounter`），以及 `sockets`、批量模式容器 `_batch_seeds_collector`、`enable_anti_crawler_detection`。

---

## 4. 启动链：`run` → `before_start` → 任务方法 → `before_close`

### 4.1 `_when_run`（`mixin.py:204-267`）

```
阶段 A（before_start 专用重试）
  while True:
     try: start_status = self.before_start(**kwargs)
     except: 计数 +1；ExceptionOccurs 事件；>= BEFORE_START_EXCEPTION_MAX_RETRIES(默认15, mixin.py:198) 则 raise；否则 sleep(1) 继续
     if start_status == STATUS.Success: return          # 启动被钩子否决 → 直接结束
     if start_status == STATUS.Failure: continue         # 立刻重试 before_start
     break                                               # None/其他 → 进入阶段 B

阶段 B（主流程 + 收尾）
  while True:
     try:
        ret = method(*args, **kwargs)            # 即 MixinTask.run
        close_status = self.before_close(**kwargs)
        if close_status == STATUS.Success: return
        elif close_status == STATUS.Failure: continue   # 重跑 method！
        return ret
     except:
        e.fatal 为真 → raise
        否则 ExceptionOccurs 事件 + sleep(1) 后重跑
```

要点与风险：

- 阶段 B 的 `continue`（`mixin.py:246-247`）会**重新执行整个任务方法**，而不是只重跑收尾。任何把 `before_close` 写成“失败就返回 False”的钩子，都会导致任务被整体重跑（示例：`mixin.py:376-378` 中 `close_status is False → sleep(60) → return STATUS.Failure`）。
- 阶段 B 的 `except` **不区分** `KeyboardInterrupt`（阶段 A 也没有捕获 `KeyboardInterrupt` 的单独分支，但它属于 `BaseException`，不会进入 `except Exception`），因此 `KeyboardInterrupt` 会正常向上抛。
- 只有 `getattr(e, 'fatal', False)` 为真的异常会终止进程级运行；其余异常一律“记事件 + sleep(1) + 重试”，**没有最大重试次数**。这意味着一个必然失败的 `run_*` 方法会无限循环，这是维护时最常见的“任务卡住”表现。

### 4.2 `_when_before_start`（`mixin.py:306-336`）与事件注册

```
ret = method(**kwargs)                    # 子类的 before_start 先跑（注册默认事件）
for start_status in STATUS.iter_events(BeforeStart, _target=fingerprint, ...):
     is True  → return STATUS.Success
     is False → sleep(60); return STATUS.Failure
else: return ret
finally: self.put_status(STATUS.BeforeStart)
```

`AirSpider.before_start`（`air.py:139-147`）注册 6 个默认事件：

| 事件类型 | 函数 | 作用 |
|---|---|---|
| `BeforeRequest` | `after_get_seeds.set_worker_addr`（`air.py:142`） | 把当前线程 ident → 队列 id 映射写入调度器（`packages/after_get_seeds.py:24-26`） |
| `BeforeRequest` | `before_request.random_ua`（`air.py:143`） | UA 随机化；支持 `user_agent.xxx()` 形式的 `eval`（`packages/before_request.py:10-42`） |
| `AfterRequest` | `after_request.show_response`（`air.py:144`） | 打印响应行 |
| `AfterRequest` | `after_request.is_success`（`air.py:145`） | 判定成功/失败，并在 `finally` 里执行 `dormancy` 休眠（`packages/after_request.py:74-122`） |
| `BeforePipline` | `before_pipline.add_crawler_info`（`air.py:146`） | 补 `batch_id` / `modify_at` |
| `BeforeRequest` | `before_request.set_proxies` | 代理分配，注释明确“让设置代理在最后执行”（`air.py:147`） |

事件执行顺序由两层决定：

1. `STATUS.get_events`（`state.py:273-310`）先耗尽 **disposable** 列表（`pop(0)`），再按注册顺序遍历 **permanent**；
2. 同类型内的相对位置由 `EVENT.priority(index)`（`state.py:116-122`）与 `EVENT.find(...).shift(...)`（`state.py:175-198`）调整。

`_when_run_spider` 里还有一次显式重排（`air.py:1570`）：

```python
self.on(STATUS.BeforeRequest).find({'func': before_request.set_proxies}).shift(-1)
```

`shift(-1)` 的实现是把事件从容器里取出后 `insert(len(container), event)`（`state.py:190-198`），即**挪到末尾**，保证代理设置在 `request.before_request` 自带钩子之后执行。

### 4.3 `_when_before_close`（`mixin.py:352-395`）——清理路径

```
ret = method(**kwargs)                         # 子类的 before_close
for close_status in iter_events(BeforeClose):
     True  → clear_events=True; return STATUS.Success
     False → sleep(60); return STATUS.Failure
else: clear_events = True; return ret
finally:
     for _ in iter_events(AfterClose): pass    # 先给收尾机会
     clear_events and STATUS.clear_events(target=self.fingerprint)
     self.put_status(STATUS.BeforeClose)
```

`PanguClass.before_close` 本体（`mixin.py:338-350`）做两件事：移除全局变量 `G/T/S` 的线程本地状态、`STATE.remove_state("APP", fingerprint=self)`。

**清理顺序很重要**：`AfterClose` 事件在 `clear_events` 之前触发，因此可以在 `AfterClose` 里读取 `self.events`；一旦 `clear_events` 执行，该 `fingerprint` 名下的事件全部消失（`state.py:466+`）。同时 `before_close` 在阶段 B 里可能被多次调用（`STATUS.Failure` 分支），第二次调用时事件已被清空——**依赖 `BeforeClose` 事件的收尾逻辑只有第一次可能生效**（源码事实：`clear_events` 在 `finally` 无条件按 `clear_events` 标志执行）。

---

## 5. 三个运行入口与任务名路由

`MixinTask.run`（`mixin.py:657-665`）：

```python
task_name = universal.find(*args, **kwargs, _name='task_name', _default=self.from_settings("task_name"))
if not task_name: return self
method = getattr(self, task_name, None) or getattr(self, f'run_{task_name}', None)
return universal.result(func=method, args=args, kwargs=kwargs, strict=True)
```

因此 `task_name` 的取值即“入口名”：

| `task_name` | 解析到 | 说明 |
|---|---|---|
| `"all"`（默认） | `run_all`（`air.py:455`） | 先起初始化线程，再跑消费循环 |
| `"spider"` | `run_spider`（`air.py:369`） | 只消费，不投放 |
| `"init"` | `run_init`（`air.py:149`） | 只投放 |
| 其他 | 同名方法或 `run_xxx` | 子类可自定义（`WorkerView.info()` 用 `dir(cls)` 过滤 `run_` 前缀做能力枚举，见 `core/views.py:113-125`） |

`WorkerView`（`core/views.py:39-125`）是 HTTP 侧的门面：`get(action=...)` 支持 `info`/`triggers`/`$method` 三种特殊动作，其余转 `Tasks.find`；`post` 拼 `run_task -t module.Class` 提交远端任务。**这条路径把“类名 + 模块名 + task_name”变成了外部可控的调用契约**，是后面 §19 讨论信任边界的一环。

### 5.1 `run_all`（`air.py:455-467` + 包装 `1677-1718`）

```python
def run_all(self, *args, **kwargs):
    threading.Thread(target=self.run_init, kwargs=kwargs, name='InitThread', daemon=True).start()
    while self.is_on(STATUS.Wait): pass     # 忙等，直到 BeforeInit 的一次性事件移除 Wait
    self.run_spider(**kwargs)
```

包装器的三步：

1. `put_status(STATUS.Wait)`（`air.py:1691`）；
2. 注册**一次性、最高优先级**事件：`self.on(STATUS.BeforeInit).priority(0).disposable.do(self.remove_status, status=STATUS.Wait)`（`air.py:1693`）；
3. `method(...)`，异常时（非 `fatal`）`spark_events(ExceptionOccurs)` 并 `sleep(5)`。

注意 `run_init` 是在**独立 daemon 线程**里跑的，其包装器（`_when_run_init`）在该线程内工作；`dispatcher` 尚未启动（`_when_run_spider` 才 `start()`），所以初始化阶段的 `put_seeds` 是纯队列写入，不涉及 worker。

### 5.2 `crawl`（`air.py:1065-1077`）

```python
events = events or {}
es = [self.on(k).do(v) for k, v in events.items()]   # 临时注册事件
self.task_queue.put(self.queue_name, *seeds)         # 直接写队列（绕过 put_seeds 装饰器！）
self.run_spider()
for e in es: e.cancle()
```

对维护者的两点提醒：

- 它**绕过** `put_seeds`/`_when_put_seeds`，因此不会触发 `BeforePutSeeds/AfterPutSeeds`，也不会写 `record` 计数、不会做断点对账；
- `run_spider()` 会走包装器并 `dispatcher.start()` / `dispatcher.shutdown()`；`dispatcher` 在 `MixinTask.__init__` 里创建（`mixin.py:647-651`），`shutdown()` 只置位 `_shutdown`（`dispatcher.py:735-736`），而 `_shutdown` 是 `asyncio.Event`；**同一个实例再次 `start()` 是否可用**属待测假设（`Dispatcher` 继承 `threading.Thread`，`run()` 第二次调用会抛 `RuntimeError: threads can only be started once`，见 `dispatcher.py:516-555,700-733`）。

### 5.3 `shutdown` / `reboot` / `clear_seeds`（`air.py:1176-1196`）

```python
def shutdown(self, **kwargs):
    atexit.register(self.clear_seeds, **kwargs)
    self.stop()          # mixin.py:579-590：BeforeStop 事件 + lego.utils.command.stop()
def reboot(self, **kwargs):
    atexit.register(self.clear_seeds, **kwargs)
    self.reload()        # BeforeReload 事件 + command.reload()
def clear_seeds(self, **kwargs):
    self.task_queue.clear(self.queue_name, **kwargs)
```

`atexit` 注册的是“进程退出时清空队列”，属于**破坏性收尾**：默认 `TaskQueue.clear` 会把 `current/temp/failure/lock/record` 一起清掉（`libs/models/queues.py:748-751`）。部署时若希望保留未消费种子，必须在关闭前取消该注册或覆写 `shutdown`。

---

## 6. 种子投放：`run_init` 全流程

### 6.1 包装层 `_when_run_init`（`air.py:1308-1414`）

```
put_status(OnInit)
while True:                                  # 外层：BeforeInit 否决驱动
   iter_events(BeforeInit):
        Success/Shutdown → return
        Failure         → sleep(300); break  # 跳过本轮，重来
   else:
      while True:                            # 内层：方法异常重试
          history = method(...)
          非 fatal 异常 → ExceptionOccurs + sleep(5) 重试
          成功 → break
      iter_events(AfterInit, process_time=..., history=...):
          Failure → break(外层 while 重来)
          其他    → return history
      else: return history
finally:
   remove_status(OnInit)
   logger.debug("[种子初始化完成] ...")
```

`KeyboardInterrupt` 在两层都被显式 `raise`，不会被吞。

### 6.2 方法体（`air.py:149-367`）

按执行顺序拆成 5 段。

**（a）续锁线程（`air.py:155-182`）**

```python
def renew_lock():
    while lock_status_dict.get(lock_key, True):
        renewed = task_queue.renew_master(lock_key, init_lock_time, lock_cid=lock_cid)
        if not renewed:
            logger.warning("[停止投放] 初始化锁续期失败(可能锁归属已变化) ...")
            lock_status_dict[lock_key] = False
            return
        time.sleep(init_lock_time / 3 + random.random())
```

- 只在 `enable_lock_guard` 为真时启动（`air.py:268-273`）；
- 续期间隔从 `TTL/2` 改为 `TTL/3 + [0,1) 随机`（源码注释即如此说明，`air.py:174-178`）；
- `KeyboardInterrupt/SystemExit` 单独 `raise`，其他异常 `logger.error + sleep(1)` 继续；
- 通过 `add_background_task(renew_lock, task_worker_name=f'{queue_name}-renew_master')`（`air.py:269-272`）落到 daemon 线程（`mixin.py:535-563`）。

**（b）读取限额与历史（`air.py:184-214`）**

| 配置键 | 默认 | 语义 |
|---|---|---|
| `init.task_queue` | `self.task_queue` | 覆盖投放目标队列 |
| `init.queue_name` | `self.queue_name` | 覆盖队列名 |
| `init.threshold` | `None`→`0`；非 int → `-1` | 传给 `is_master` |
| `init.total.size` | `math.inf` | 累计放入上限 |
| `init.count.size` | `math.inf` | 单批切片上限（见下） |
| `init.success.size` | `math.inf` | 累计成功上限 |
| `init.master.cache.clear` | 未给默认 | 是否 `clear_caches()` |
| `init.record.delete` | `True` | 完成后是否删 record |
| `init.queue_size` / `queue_size`（旧名） | `100000` | 传给 `put_seeds(maxsize=...)`，即 `continue_` 的阻塞上限 |
| `init.history` | record 或 `{}` | 历史记录（可外部注入） |
| `init.lock_time` | `60` | 锁 TTL |

`init_history` 会补 `host` / `client` / `queue_name` / `task_queue`（`air.py:198-204`），用 `setdefault` 保证 `start`/`total`/`success` 存在，并把 `breakpoint_offset` JSON 解析进全局变量 `G["$BreakPointOffset"]`（`air.py:208-214`）。

**（c）竞争 master 锁（`air.py:228-263`）**

```python
while True:
    is_master = task_queue.is_master(queue_name, threshold=init_threshold, lock_cid=lock_cid, lock_ttl=init_lock_time)
    self.put_settings("$is_master", is_master == 1)
    if is_master == 1: ...break                       # 拿到锁
    if is_master == -1: logger.info("[停止投放] ... 种子未消费完毕 ...")
    elif is_master == 0: logger.debug("已有任务在投放")
    task_queue.wait_lock(lock_key)                     # 等别的节点释放
    if task_queue.is_make_finished(queue_name): return init_history   # 别的节点已投完
    time.sleep(5); is_update_history = True
```

`is_master` 的语义在 `libs/models/queues.py:352-362` 注释中定义：`1` 成功、`0` 失败、`-1` 仍有种子未消费。`LocalQueue.is_master` 恒返回 `1`（`queues.py:627-638`），所以本地队列下这一整段等价于“直接通过”。

**（d）投放主循环（`air.py:265-358`）**

```python
enable_lock_guard = bool(task_queue.key_exist(lock_key))     # 268
for seeds in universal.result(func=self.make_seeds, kwargs={history/task_queue/queue_name/sockets}):  # 278-286
    seeds = universal.iterable(seeds)                        # 288
    if enable_lock_guard: renew_master(...) 校验 cid，失败即 return    # 291-299
    seeds = seeds[0:min([init_count_size - count, init_total_size - total,
                         init_success_size - success, len(seeds)])]     # 302-307
    task_queue.set_record(name=queue_name, record=history 去掉不可直写字段)  # 310-312
    fettle = self.put_seeds(seeds=seeds, maxsize=init_queue_size,
                            where="init", task_queue=..., queue_name=..., update_cnt=True)  # 314-321
    if isinstance(fettle, FETTLE):
        Shutdown → return init_history
        Success  → self.remove_seeds(seeds)                  # 被钩子否决的种子立刻删
    else:
        读 record 更新 success/total/current_*，日志 "[投放成功] 总量: s/t; 当前: c/s"   # 327-344
    if total >= init_total_size or count >= init_count_size or success >= init_success_size:
        收尾(...)                                            # 344-349
else:
    收尾(...)                                                # 351-358
```

收尾动作（`air.py:344-349` 与 `351-358`）一致：写 `finish` + `queue_id` → `log_seed_init_finish_reconcile` → 可选 `delete_record` → `init_history_report_platform(msg=init_history, sockets=self.sockets)`。

两个**必须记住的实现事实**：

1. `count` 在 `air.py:216` 初始化后**从未自增**（`air.py:149-367` 内没有 `count +=`，已全文核对）。因此 `init.count.size` 只通过 `seeds[0:...]` 的切片长度起作用，`count >= init_count_size` 永远为假。若要“总量封顶”，只能依赖 `init.total.size` / `init.success.size`（record 驱动）。
2. `while` 里的 `for ... else` 结构意味着：只要 `make_seeds` 正常迭代结束，就一定走 `else` 分支收尾并 `return`；异常路径（`air.py:360-365`）会 `init_history['exception'] = fmt_stack(e)`、写 record 后 `raise`，由 `_when_run_init` 的内层重试接住。

**（e）异常与 finally（`air.py:360-367`）**

```python
except Exception as e:
    init_history.update(exception=universal.fmt_stack(e))
    task_queue.set_record(...)
    raise e
finally:
    lock_status_dict[lock_key] = False
```

`finally` 只关掉续锁线程的循环条件；`remove_status(OnInit)` 在包装器的 `finally`（`air.py:1409-1413`）。

### 6.3 `put_seeds` 与 `_when_put_seeds`（`air.py:684-698` / `1227-1306`）

方法体极薄：`task_queue.continue_(queue_name, maxsize, interval=1)` 做投放速率/容量阻塞，然后 `task_queue.put(...)`。

装饰器是真正的工作区：

```
kwargs 默认填 task_queue / queue_name；seeds 默认 {}
hooks = kwargs.pop('hooks', True)        # 传 False 可完全跳过事件
where = kwargs.pop('where', None)
hooks_types = [BeforePutSeeds] if where=="init" else [BeforeSaveStatus]
   iter_events(...) → 任一 FETTLE 直接 return（短路，不投放）
isinstance(seeds, Item) and seeds.rebuild_fingerprint()      # 1262：重算指纹
where=="init" and update_cnt → commit_pending_breakpoint_if_put(seeds_put_len)   # 1267
count = method(**kwargs)                                     # 真正放入
where=="init" and update_cnt → log_seed_put_reconcile(...)    # 1272-1283
hooks_types = [AfterPutSeeds] if where=="init" else [AfterSaveStatus]
   iter_events(...) → 任一 FETTLE 直接 return
return count
```

注意 `seeds_put_len` 用 `len(list(universal.iterable(...)))` 计算（`air.py:1265`），对生成器形态的 `seeds`：`put_seeds` 在方法体内也调用 `universal.iterable(seeds)`（`air.py:695`），两处都会消耗迭代器，**如果传入一次性生成器，长度统计与真正投放的内容可能不一致**（源码事实：两处独立迭代；影响为“对账日志的 seeds_put_len 可能为 0 或错位”，属待测假设的具体表现）。

---

## 7. 消费循环：`run_spider`

### 7.1 方法体（`air.py:369-453`）

```python
if 0 < AUTO_REVERSE_FAILURE < 600: warn
if 0 < MAX_FAILURE_COUNT < 5: warn
output, recover, count = now, now, 0
while True:
    if now - recover > 60: gc.collect(); recover = now          # 387-389
    if AUTO_REVERSE_FAILURE > 0: self.reverse(..., mode='smart', force_failure=True)  # 390-391
    for fettle in self.get_seeds(**kwargs):
        if isinstance(fettle, FETTLE):
            Shutdown → return count
            Failure  → sleep(1); break
            Success  → (fettle.type == AfterGetSeeds) and self.remove_seeds(fettle.object); break
            Empty    → 见 §7.3
        else:
            output = now
            for seeds in universal.iterable(fettle):
                self.submit(seeds)
                if seeds.get('$is_empty_seeds'): continue
                count += 1
```

`count` 统计的是“提交的种子条数”（空种子不计），返回值最终出现在 `_when_run_spider` 的返回字典 `{"total_count": count, ...}`（`air.py:1641-1656`）里。

### 7.2 `get_seeds` 包装（`air.py:1416-1503`）

```
BeforeGetSeeds 事件 → FETTLE 直接 yield（不取种子）
count = concurrency - dispatcher.running                 # 1429-1430：并发额度
kwargs.setdefault('count', 1 if count <= 0 else count)
for seeds in universal.generator(method(**kwargs), convert_null=False, exclude=(list,)):
    if seeds is None:
        非批量：yield FETTLE(Empty)
        批量：任一线程收集器非空 → yield 带 $is_empty_seeds 的空种子；否则 yield FETTLE(Empty)
    else:
        批量：Item(seeds) 并写入 $enable_batch_mode / $batch_count
        AfterGetSeeds 事件 → FETTLE 先 yield（可携带 seeds.fingerprint）
        yield seeds
异常：ExceptionOccurs + sleep(1) + return（静默结束生成器）
```

`exclude=(list,)` 很关键：队列一次返回多条种子（`list`）时**不会**被包成 `[list]`，而是逐条 `yield`；这与 `run_spider` 里 `for seeds in universal.iterable(fettle)` 形成呼应。

并发额度 `concurrency - dispatcher.running` 是**取种子的节流阀**：`Dispatcher.running` 由 `threads - task_lock.nuv + coroutines - aio_task_lock.nuv + len(tasks.queue)` 计算（`dispatcher.py:683-690`），即“已在跑 + 已提交未跑”。

### 7.3 空队列分支（`air.py:410-445`）——退出判定的核心

```python
if (not self.is_on(STATUS.OnInit) and not self.forever
        and self.task_queue.is_empty(self.queue_name,
                                     threshold=self.from_settings('spider.threshold', default=0))):
    if any(keys := [self.task_queue.key_exist(_) and _ for _ in self.QUEUE_REPORT_KEY]):
        logger.debug(f'[等待结束] 心跳锁: ...')            # 有外部心跳锁 → 只等
    elif self.dispatcher.is_empty():
        if self.task_queue.is_make_finished(self.queue_name):
            return count                                  # 三个条件同时满足才真正退出
        logger.warning('[等待种子投递] 当前任务队列已空--请检查投递种子(init)是否在正常 ...')
    time.sleep(1)
else:
    if self.reverse(status=self.dispatcher.running, mode="smart"):
        logger.debug("[翻转队列] ...")
        if history 键存在: set_record(current_none_time=...)   # 只做事后记录
    else:
        if now - output > 60: logger.debug("[等待任务] ..."); output = now
        time.sleep(1)
    self.NULL_QUEUE_CHECK_INTERVAL > 0 and time.sleep(self.NULL_QUEUE_CHECK_INTERVAL)  # 445
```

退出条件（三者与）：**初始化已结束** + **非 forever** + **队列空（含阈值）**，并且再叠加 `dispatcher.is_empty()` 与 `is_make_finished()`。

`is_make_finished` 在 `LocalQueue` 里是 `not is_locked(name) and record is None`（`queues.py:647-654`）——而 `run_init` 收尾默认 `init.record.delete=True` 会把 record 删掉（`air.py:347`），所以本地模式下“投放完 + 消费完”能正常退出；若把 `init.record.delete` 设为 False，`record` 键会一直存在，**`is_make_finished` 永远为 False，任务不会自然退出**（源码事实：两个函数各自实现导致，属配置陷阱）。

第 445 行的时间开销值得注意：`else` 分支（队列非空或还没到退出条件）每次空转都要 `sleep(NULL_QUEUE_CHECK_INTERVAL=10)`，即最坏 11 秒一轮；要提速需覆盖该类属性。

### 7.4 心跳后台线程（`air.py:1515-1565`）

`report()`：

```
status_report_ttl   = 20      # 键 TTL
error_log_interval  = 300     # 持续失败时限频 5 分钟一条
running = dispatcher.running or int(dispatcher.raw_threads == 1)
if running:
    若 QUEUE_REPORT_KEY 且队列未空 → 为每个 key 调 report(...)
    task_queue.report(queue_name, dispatcher.running, qtypes=task_queue.report_id, timeout=ttl)
    sleep(4.5)
else: sleep(1)
异常：计数抑制 + 3 分钟粒度日志 + sleep(4.5)
```

注册方式：`self.add_background_task(report, task_worker_name='spider_report')`（`air.py:1565`）→ daemon 线程（`mixin.py:535-563`）。**该线程没有停止条件**，随进程退出而终止；在 `run_spider` 结束后仍会每 4.5 秒写一次心跳（`running` 会变 0 → 转 sleep(1)），属于“活着但无副作用”的残留线程。

### 7.5 `_when_run_spider` 的框架行为（`air.py:1566-1675`）

```
start_time = now
self.dispatcher.start()                    # 1568，启动 worker
self.on(BeforeRequest).find({'func': set_proxies}).shift(-1)   # 1570
while True:
   put_status(OnSubmit)
   iter_events(BeforeSubmit):
        Success/Shutdown → return
        Failure          → sleep(300); break
   else:
        while True:  count = method(...)
             非 fatal 异常 → ExceptionOccurs + sleep(5) 重试
        成功 → break
        iter_events(AfterSubmit, process_time, total_count):
             Failure → break（重来）
             其他    → return {"total_count", "process_time", "params", "fettle"?}
        else: return {"total_count", "process_time", "params"}
异常中非 fatal → ExceptionOccurs + sleep(5)
finally:
   remove_status(OnSubmit)
   self.dispatcher.shutdown()
   logger.debug("[爬虫运行完成] ...")
```

注意 `finally` 里 `dispatcher.shutdown()` 只是 `self._shutdown.set()`（`dispatcher.py:735-736`），**不会 join worker 线程**；真正的收尾在 `Dispatcher.run()` 的 `finally`（`dispatcher.py:700-733`）里做事件循环取消与关闭。

---

## 8. 单任务状态机：`submit` → `on_consume` → 三段处理

### 8.1 `submit`（`air.py:755-778`）

```python
_maps = {Request: self.on_request, Response: self.on_parsing,
         Items: self.on_pipline, Item: self.on_seeds, dict: self.on_seeds}
return self.dispatcher.create_task(task={"func": self.on_consume,
                                        "args": [_maps[obj.__class__](obj)]}, limit=limit)
```

- 按**精确类型**分派（`obj.__class__`，不走 `isinstance` 多态），所以传入 `Item` 子类或 `OrderedDict` 会 `KeyError`。
- `self.on_request(obj)` 此时**只是构造生成器**，尚未执行（`on_request` 已是包装后的生成器函数）。真正的执行发生在 worker 线程里迭代该生成器时。
- `limit=True` 时进入调度器的最大任务限制（`TaskLock`），`Dispatcher.create_task`（`dispatcher.py:608-618`）。

### 8.2 `on_consume` 状态机（`air.py:2085-2173`）

核心是**两条 deque**：`pipe1`（当前流的子生成器）与 `pipe2`（新任务）。每轮先取 `pipe1`，空了再取 `pipe2`，`pipe2` 也空才结束。

| 迭代产出 | 处理 | 代码 |
|---|---|---|
| `FETTLE(Success)` | `fettle.object.success()` → `spider.remove_seeds(seeds)` | 2115-2117 |
| `FETTLE(Failure)` / `FETTLE(SetAside)` | `continue`（静默丢弃；失败种子已在 `on_retry`/异常分支里 `backup='failure'`） | 2119-2123 |
| `FETTLE(Shutdown)` | `return`（整条消费流终止） | 2126-2127 |
| `FETTLE(NewTask)` | `request.spider` 兜底；`request.storage` 为真则 `to_task_queue("temp")`；`pipe2.append(self.on_request(request))` | 2129-2133 |
| `FETTLE(name=<生成器函数>)` | `pipe1.append(name(*args, **kwargs))`；`stop_circuit` 为真则 `break` | 2137-2140 |
| `FETTLE(name=<可调用>)` | 直接调用（延迟执行钩子） | 2142-2143 |
| 生成器且 `gi_code.co_name == 'follow'` | 特判 `AirSpider.follow`：逐个 `Request` 入 `pipe2`；遇到 `Failure/SetAside` 则 `break` 且不再继续 | 2144-2165 |
| 其他生成器 | `pipe1.append(fettle)`（惰性展开） | 2165 |
| `Request` 裸对象 | 同 `NewTask`（`storage` → 写 temp 队列，然后 `on_request`） | 2167-2171 |

**这里集中体现了 `FETTLE` 的全部语义**，是维护时排障的中心：

- `FETTLE(name=STATUS.xxx, object=...)`：状态信号（`state.FETTLE`，`state.py:612-637`；`__getattr__` 把未知属性映射到 `kwargs`，`setdefaut` 用于“没有就设置”）。
- `FETTLE(name=<callable>/<generator function>, args=..., kwargs=...)`：**延迟调用**通道。这是事件/配置里“返回一个函数对象即被调度执行”的实现基础。`stop_circuit` 通过构造参数 `_stop_circuit=True` 设置（`state.py:613,634-636`）。
- `STATUS.generator`（`state.py:381-418`）会把 `True/False` 归一为 `Success/Failure`，把裸 `STATUS` 包成 `FETTLE`，并对 `STATUS.Wait` 执行 `time.sleep(fettle.object)`。

`STATUS.iter_events`（`state.py:326-378`）另有一层短路规则：事件函数返回的 `FETTLE` 若 `name in (Shutdown, Failure, Success)`，**立即 `yield` 并 `return`**（不再执行后续事件）；其他 `FETTLE` 则 `yield` 后继续。这解释了为什么在 `BeforeRequest` 里返回 `FETTLE(STATUS.Failure)` 能中止整条请求链（`air.py:1805-1808`）。

---

## 9. 请求阶段、重试与反爬检测

### 9.1 `_when_on_request`（`air.py:1771-1893`）

```
S.request / S.seeds  ← 线程/协程本地上下文（1744-1745 对应 state.S 变量）
[批量模式] _collect_batch_seeds → FETTLE 则 yield+return；_construct_batch_seeds_request → 替换 request
iter_events(BeforeRequest, _events=request.before_request):
    FETTLE          → setdefaut('object', request); yield; return
    Response        → yield self.on_parsing(该响应)
    Items           → 补 request/spider 后 yield self.on_pipline(items)
    generator       → yield（交给 on_consume 处理）
response = method(request)                       # air.on_request：downloader.fetch
S.response = response
statistics 计数 +1
response.spider / response.request / response.callback ← request.callback or self.parse
iter_events(AfterRequest, _events=request.after_request):
    FETTLE(Failure) → yield self.on_retry(request, response); return
    FETTLE(其他)    → yield; return
    Request         → yield FETTLE(NewTask, object=该请求)
    Items           → 补 request/response/spider 后 yield self.on_pipline
    generator       → yield
yield self.on_parsing(response)
except Exception: ExceptionOccurs + self.remove_seeds(request.seeds, backup='failure')
finally: self.dispatcher.set_worker_addr(threading.current_thread().ident, addr=None)   # 1890-1891
```

三个细节：

1. `_events=universal.iterable(request.before_request or [])`（`air.py:1798`）——种子/请求上携带的 `before_request` 列表会被**当作临时事件**执行，这是“逐请求定制钩子”的唯一入口（`Request.__init__` 里 `before_request` 走 `**kwargs` 落到 `setattr`，见 `libs/network/request.py:175-176`）。
2. `response.callback = request.callback or self.parse`（`air.py:1833`）——解析回调优先级：实例 `parse` < 请求 `callback`；`DeploySpider` 覆写 `parse` 后这条链路自动切换（`deploy.py:292`）。
3. `finally` 里清理 worker 地址映射，避免地址表泄漏。

`on_request` 本体（`air.py:996-1011`）：

```python
downloader = getattr(request, 'downloader', None)
if not downloader or not isinstance(downloader, BaseDownloader): downloader = self.downloader
if inspect.iscoroutinefunction(downloader.fetch):
    response = self.dispatcher.create_future(downloader.fetch, request).result()
else: response = downloader.fetch(request)
```

**同步/异步下载器分流在这里**：异步下载器被丢到 `dispatcher.create_future`（`dispatcher.py:414-427`，在专用事件循环里 `to_coro` 执行），随后**阻塞 `.result()`**。所以“异步下载器”并不带来本线程的并发，只是复用同一个 loop。

### 9.2 `on_retry`（`air.py:910-994`）——失败归因与种子处置

```
statistics → failure 计数 +1
iter_events(BeforeRetry):  FETTLE → setdefaut('object', request); return fettle   # 可完全接管
request['$requestRetry'] 为真 → max_retry = 该值
if request.retry < request.max_retry - 1:
      request['$requestId'] 存在 → retry += 1                 # Listener 场景每次必加
      elif response.error not in IGNORE_FAILURE_EXCEPTIONS → retry += 1
      if not request['$retry']: request.clear_proxies()
      else: del request['$retry']
      if proxies_key 形如 ip:port（正则） → proxies_key=""   # 逐次降级为直连
      return self.on_request(request)                        # 生成器递归重试
else:
      达到上限 → 反爬检测（enable_anti_crawler_detection）
      logger.warning 汇总（seeds/url/反爬类型）
      if request.retry > request['$requestRetry', math.inf]:
          return FETTLE(Success, object=request)              # 视为完成，不落 failure
      else:
          self.remove_seeds(request.seeds, backup='failure')  # 落 failure 备份
          return FETTLE(Failure, object=request)
```

`IGNORE_FAILURE_EXCEPTIONS` 的语义是“这类网络抖动不算一次重试”，因此 `request.retry` 不增长，**重试次数上界由下载器内部超时/循环控制**，可能出现长时间不发散的重试（`run_spider` 里 `MAX_FAILURE_COUNT` 也不参与此路径）。这是维护时评估“卡在某个 URL”的第一现场。

`clear_proxies`（`libs/network/request.py:388-391`）会调用 `proxy_manager.clear_proxies(self.proxies_key)`——即把该 key 对应的代理标记为不可用，属于对共享代理池的**副作用**。

### 9.3 反爬检测（`air.py:790-908`）

- `_load_anti_crawler_rules`（`air.py:789-812`）：固定读取 `<lego>/templates/anti_crawler_rules.json`（`os.path.dirname` 三层上溯），文件不存在返回 `{}` 并 `logger.debug`，解析失败 `logger.warning` 返回 `{}`。**每次调用都读文件**，没有缓存。
- `_check_anti_crawler`（`air.py:814-908`）：遍历规则 `{rule_key: {name, cookies[], headers[], match_mode}}`，`cookies` 从 `response.fmt_cookies()` 取名集合、`headers` 全小写化；`*` 转 `.*` 做 `re.match(..., IGNORECASE)` 全匹配；`match_mode == 'all'` 时要求 cookie/header 两侧都命中（各侧要求 `len(matches)==len(patterns)`），否则 `'any'` 任意命中即返回规则名。整个函数**吞掉所有内部异常返回 None**（外层 `except Exception: return None`）。
- 调用点只有两处：`on_retry` 达到上限时（`air.py:960-964`），且仅在 `enable_anti_crawler_detection` 为真时。

这是**只读诊断**能力：检测结果只写日志（`logger.warning`），不影响种子处置。它不尝试绕过任何风控，只用于人工判断“为什么失败”。

---

## 10. 解析与管道：`on_parsing` / `on_pipline`

### 10.1 `_when_on_parsing`（`air.py:1895-1967`）

`method(response)` 的返回值经 `STATUS.generator` 归一后逐项分派：

| 产出 | 处理 |
|---|---|
| `FETTLE(Failure)` | `yield self.on_retry(request, response); return` |
| `FETTLE(其他)` | `yield; return` |
| `Items` | 补 `request/response/spider` → `yield self.on_pipline(items)` |
| `Request` | `yield FETTLE(NewTask, object=...)` |
| `Response` | `yield self.on_parsing(该响应)`（递归） |
| 生成器 | `yield`（交 `on_consume` 展开） |
| 其他裸对象 | 包成 `Items(data=fettle)`，`callback=self.item_pipline`，再走 `on_pipline` |

异常分支（`air.py:1952-1966`）：`ExceptionOccurs` + `self.remove_seeds(response.request.seeds, backup='failure')`。**解析异常会直接把种子打入 failure**，不会进重试。

所以 `DeploySpider.parse` 里 `raise RuntimeError(...)`（`deploy.py:422-427`）的后果就是种子进 failure 队列——这是配置写错时的典型表现。

### 10.2 `_when_on_pipline`（`air.py:1995-2082`）

```
S.items = items
gens = []
iterators():
    1) iter_events(BeforePipline,        _events=items.before_pipline)
    2) STATUS.generator(method(items))                       # 真正的管道
    3) for gen in gens: STATUS.generator(method(gen))        # 管道里派生出的子 Items
    4) iter_events(AfterPipline,         _events=items.after_pipline)
逐项分派（同 on_parsing，另加）：
    Items 且非 gens 成员且非 items 本身 → fettle.root = items; gens.append(fettle)
批量模式末尾：for request in universal.generator(self._handle_continue_seeds(items)): yield request
异常：ExceptionOccurs + remove_seeds(items.request.seeds, backup='failure')
```

要点：

- `gens` 在 `iterators()` 生成器执行过程中被动态填充，而第 3 步的 `for gen in gens` 在第 2 步之后才求值——因此“管道里 `yield` 出来的子 `Items` 会被再跑一遍管道”，形成一层树形广播。`Items.root` 提供回溯。
- `BeforePipline` / `AfterPipline` 事件的 `_events` 来自 `items.before_pipline` / `items.after_pipline`，而这两个属性由 `DeploySpider.parse` 从配置写入（`deploy.py:446-448`、`461-463`）。
- **`survey_pipe` 特化**（`air.py:1979-1993`）：当 `self.survey_pipe` 不为 None 时，包装器在**类级替换** `method`（闭包里用 `survey_pipe` 收集 `Items` 并直接 `items.success()`）。注意这是在 `modify_ins` 执行时判断的（实例刚构造完），构造后修改 `survey_pipe` 不会改变已经生成的闭包。
- 管道失败/异常 → 种子落 `failure`；`AfterPipline` 返回 `FETTLE(Failure)` → `on_retry`。

### 10.3 默认实现

`AirSpider.parse`（`air.py:1048-1058`）返回 `Items({"request": response.request.curl, "response": {url, headers, status_code, rt, text}})`；`AirSpider.item_pipline`（`air.py:1060-1063`）只 `logger.debug` 并 `items.success()`。`items.success()` 最终走到 `request.success()` → `spider.remove_seeds(seeds)`（`libs/network/items.py:829-832` → `libs/network/request.py:393-398`），也就是“默认行为 = 打印 + 删除种子”。

---

## 11. 批量模式分支（默认关闭）

`enable_batch_mode` 在 `__init__` 固定为 `False`（`air.py:126`），**没有任何构造参数能打开它**——只能子类里 `self.enable_batch_mode = True`（或 `after_init` 里设置）。这一点很重要：文档里提到的“批量获取种子”需要子类显式开启。

三段协作：

1. `_collect_batch_seeds`（`air.py:501-557`）：在 `BeforeRequest` 之前按 `threading.current_thread().ident` 累积种子；
   - `$is_constructed_batch` 为真 → 直接返回（不再收集）；
   - 非批量 / `$enable_batch_mode` 假 → 返回；
   - `$from_continue_seeds` 且带 `batch_seeds` → `extend`；否则非空种子 `append`；
   - 未达 `$batch_count` 且不是空种子 → `return FETTLE(BeforeGetSeeds, object=request)`（**中止本次请求，让循环去取更多种子**）；
   - 达标或空种子标志 → 把快照放到 `request.batch_seeds`，清空该线程列表；列表为空则 `FETTLE(Success)` 结束线程。
2. `_construct_batch_seeds_request`（`air.py:559-612`）：调用子类 `make_batch_seeds(request)`，类型必须是 `dict`/`Item`（否则 `TypeError`）；打上 `$enable_batch_mode/$batch_count/$is_constructed_batch`；再 `make_request(constructed_seeds)` 并只取**第一个** Request，设置 `storage=False`。
3. `_handle_continue_seeds`（`air.py:614-682`）：`AfterPipline` 之后调用子类 `get_continue_seeds(items)`；对每个续投种子打 `$continue_timestamp` 后 `put_seeds(..., qtypes='temp')`；删除原始批种子；构造 `$from_continue_seeds` 种子并 `make_request`，返回带 `storage=False`、`from_continue_seeds=True` 的 Request。

`_when_get_seeds` 里的 `$is_empty_seeds` 空种子（`air.py:1447-1467`）与 `_collect_batch_seeds` 的 `has_pending_seeds` 检查共同负责“把散落在各线程收集器里的残余种子冲刷出来”，否则会永久挂住不退出。

`Request.original_seeds` 的 getter 每次深拷贝（`libs/network/request.py:199-206`），所以 `_handle_continue_seeds` 里“先取 `batch_seeds = request.original_seeds` 再 `remove_seeds`”是安全的，但也意味着**每次访问都有 O(n) 深拷贝成本**，批量大时是热点（见 §18）。

---

## 12. `DeploySpider`：配置即程序的执行模型

`DeploySpider` 把“初始化 / 请求 / 解析 / 存储”四段各做成一个 `load_config(key=...)` + 列表迭代 + `dynamic_condition` 求值 + `engine` 分派的循环。理解这一段的关键是**四个引擎名字**与**三个脚本入口**。

### 12.1 构造与配置源

- `__init__`（`deploy.py:20-37`）：定义了一个 `settings = dict(...)` 但**从未使用**（带 `# noqa`），纯噪声；真正生效的是 `super().__init__(**kwargs)`。因此 `is_async/survey/...` 等仍需走通用 `fmt_settings` 链。
- `config` 是 property 且**恒返回 `{}`**（`deploy.py:39-40`，`mitm.py:230-231` 同样）。**子类必须覆写 `config` 或通过 `load_config(config=...)`/`from_settings` 传入**，否则所有 `load_config` 都回落到 `from_settings(alias, default)`。
- `before_start`（`deploy.py:42-54`）：`super().before_start()` 后读两个配置键：
  - `events`（默认 `{}`）→ `self.register_events(events=events)`（`mixin.py:397-421`，支持 `func/index/match/args/kwargs/disposable`）；
  - `guards`（默认 `[]`）→ `self.register_tasks(tasks=tasks)`（`mixin.py:423-427`）→ 每个元素丢给 `add_background_task(**task)`。
  这两处是**配置驱动的后台线程与事件注入入口**，属于信任边界内的“配置即代码”能力（见 §19）。

### 12.2 `load_config`（`deploy.py:56-76`）

```python
config = config or self.config
alias = alias or f"{key}.config"
if key:
    config = JsonExtractor.extract(config, exprs=key, default=self.from_settings(alias, default))
if index is not None and isinstance(config, list) and config:
    return config[index % len(config)]      # 取模，永不越界
return config
```

- `JsonExtractor.extract`（`libs/extractors.py:349-374`）按键路径分段取值，缺失时返回 `default`；因此 `key="download"` 支持 `config["download"]` 或点号路径。
- **`index % len(config)` 的取模**是配置式多套模板的核心：`$config` 可以无限增长而不会 `IndexError`。这也意味着“第 N 套配置”是按模复核，非法 `$config`（负数在 Python 取模下同样合法）会静默落到别处。
- `config or self.config`：传空 dict 会被当作“没传”。

### 12.3 `fmt_config`（`deploy.py:78-85`）——配置项归一化

```python
_ = {m["name"]: (m.get("fmt") or (lambda x: x))(s.get(m.get("key") or m["name"]) or m.get("default"))
     for m in ms}
return {**t, **_}
```

- 每段配置前都会用一张“字段描述表”（含 `name/key/alias/desc/default/fmt`）把用户配置**补默认值**；`fmt` 目前全部为 `None`，即**身份函数**（`deploy.py` 中 4 张表的 `fmt` 都是 `None`）。
- `x or default` 的问题：显式写 `0`、`""`、`False` 会被当成“没写”而回落到默认值。**配置里想让某值为 falsy 时必须换等价写法**（例如用字符串模板、或用 `factory` 覆盖）。这是很容易踩的坑。

### 12.4 `make_seeds`（`deploy.py:92-214`）——初始化段

```
settings = load_config(key="init", default=[{"engine": {"$config": 0}}])
init_slice = from_settings('init.slice')                     # int → slice(x, x+1)；list → slice(*x)；None → slice(None)
for setting in iterable(settings)[init_slice]:
    setting = fmt_config(表1, s=setting, t=setting)           # 补 init_config/queue_name/task_queue/engine/block/match/
                                                             #   __pre_scripts__/__post_scripts__/factory
    __env__ = dynamic_condition(pre, post, {**globals(), **locals(), **setting}, scripts=match)
    if __env__["__flag__"]:
        if __env__["engine"] == 'factory':
            __env__.update(engine=dynamic_insertion({"__return__": "${seeds}", **setting}, __env__=__env__))
        for seeds in make_seeds.load_engine(spider=self, **{**__env__, **kwargs}):
            if __env__["factory"]:
                __env__ = universal.translate(__env__["factory"], __envs__={**__env__, "seeds": iterable(seeds)})
                seeds = __env__['seeds']
            yield seeds
        else:
            _wait_for_block_condition(__env__['block'])
```

- 默认 `engine = {"$config": 0}` 是“字面种子”——`load_engine` 走 `universal.iterable(engine or {})` 分支（`packages/make_seeds.py:767-804`），把配置字典本身当种子产出。所以一份 `{"engine": {"$config": 0, "url": "..."}}` 就是“投一个种子”。
- `engine` 解析规则（`packages/make_seeds.py:775-785`）：字符串优先匹配 `spider.from_<engine>`，其次模块内 `from_<name>`（`from_csv/from_json/from_elasticsearch/from_auto_increment/from_cos/from_one_data`，见 `packages/make_seeds.py:32/109/190/340/451/578`），最后 `universal.load_object(engine)`。
- `block` 阻塞语义（`deploy.py:102-116`）：
  - `int` → `task_queue.continue_(queue_name, x)`（队列超限就阻塞）；
  - `callable` → `while x(): logger.debug + sleep(1)`；
  - `str` → `while eval(x, __env__): ...`——**配置字符串直接 `eval`**；
  - 其他 → 忽略。
- `_fmt_init_slice`（`deploy.py:118-127`）：`int` → `slice(x, x+1)`（只跑第 x 套），`list` → `slice(*x)`，其他 → 全量。
- **`for ... else` 里的 `_wait_for_block_condition`**（`deploy.py:213-214`）在每套 `init` 配置迭代结束后执行。

### 12.5 `make_request`（`deploy.py:216-290`）——请求段

```
settings = load_config(key="download", default={}, index=seeds.get("$config", 0))
settings = fmt_config(表2, ...)      # factory / match / __pre_scripts__ / __post_scripts__ /
                                     # __render__(默认 {"after_request":0,"before_request":0})
__env__ = dynamic_condition(pre, post, {**globals(), **locals(), **settings}, scripts=match)
if __flag__:
    request = make_request.config2request(
        config={k: v for k, v in settings.items() if k not in [factory, match, __pre_scripts__,
                                                              __post_scripts__, __render__]},
        base=__env__['seeds'], render=__env__['__render__'])
    __env__['request'] = request
    if __env__['factory']:
        __env__ = universal.translate(__env__['factory'], __envs__=__env__)
    yield __env__['request']
```

- 除 5 个保留键外，`download` 段剩余所有键都会成为 `Request(**config)` 的构造参数（`packages/make_request.py:5-29`）——包括 `url/method/headers/data/json/callback/before_request/after_request/max_retry/res_min_size/pass_code/...`。
- `render` 参数（`__render__`）控制模板渲染的范围，默认不渲染 `after_request`/`before_request`（通常是函数或代码片段，不能被当模板）。
- **源码缺陷**：`deploy.py:265-271` 把 `__post_scripts__` 传成了 `settings['__pre_scripts__']`：
  ```python
  __env__ = dynamic_condition(
      __pre_scripts__=settings['__pre_scripts__'],
      __post_scripts__=settings['__pre_scripts__'],   # ← 应为 __post_scripts__
      ...)
  ```
  后果：`download` 段的 `__post_scripts__` 被**完全忽略**，且前置脚本会被执行两次。同样的问题也出现在 `deploy.py:265-271` 之后无其他引用，故只能算“静默语义错误”，不会崩溃。维护修复候选见 §18。
- 若 `__flag__` 为假，`make_request` **什么都不 yield**；调用方 `_when_make_request` 用 `universal.generator(...)` 包住，得到空迭代，种子不会被提交（但也不会被删除，因为删除只发生在 pipelines/异常分支）。

### 12.6 `parse`（`deploy.py:292-468`）——解析段

```
settings = load_config(key="parse", default={}, index=response.request["$config", 0])
if not settings: yield super().parse(response)      # 无 parse 配置 → 退回默认 Items
else:
  for setting in iterable(settings):
    setting = fmt_config(表3, ...)   # engine/rules/mapping/callback/before_pipline/after_pipline/match/
                                     # __pre_scripts__/__post_scripts__/__return__/__callback__/factory/mode
    __env__ = dynamic_condition(..., __env__={**globals(), **locals(), **setting}, scripts=match)
    mapping = universal.render_template(setting['mapping'], __env__['response'].request.seeds,
                                        errors="fill", null="convert")
    if __flag__:
        if factory: __env__ = translate(factory)（RuntimeError 时重抛并附 "函数名称: parse" + 种子）
        if engine == 'factory':
            items = dynamic_insertion({"__return__": "${items}", **setting, **__env__['rules']}, __env__=__env__)
            if not isinstance(items, Items):
                items = Items([process_dict_objects(obj=item, layout=mapping)
                               for item in iterable(items) if isinstance(item, dict)])
            items.callback / before_pipline / after_pipline ← __env__ 对应值
            yield items
        else:
            for items in on_parsing.load_engine(response, engine, rules, mapping, mode):
                items.callback / before_pipline / after_pipline ← __env__ 对应值
                yield items
    else:
        yield dynamic_return(__env__)
```

细节与分支：

- `response.request["$config", 0]`（`deploy.py:297`）——注意这是**元组下标**，走 `Request.__getitem__` 的 `(item, default)` 分支（`libs/network/request.py:501-510`），即“从 seeds 取 `$config`，缺省 0”。
- `mode`（`deploy.py:396-402`）映射为 `{0: 'extract', 1: 'extract_all', 2: 'match'}`（`packages/on_parsing.py:16-20`），对应 `Response.extract/extract_all/match`。
- `rules` 在 `on_parsing.load_engine` 里会**再用 seeds 渲染一次**（`packages/on_parsing.py:22-27`），而 `mapping` 在这里先渲染一次，二者渲染上下文不同（`rules` 用 `response.request.seeds`，`mapping` 也用同一 base）。
- `engine == 'factory'` 时把 `settings`（含 engine/rules/mapping…）与 `__env__['rules']` 一起塞进 `dynamic_insertion`，`__return__` 期望拿到 `items`；非 `Items` 时只保留 **dict 元素**并套 `process_dict_objects(layout=mapping)`——**非 dict 的数据会被静默丢弃**。
- `__flag__` 为假 → `yield dynamic_return(__env__)`：这条路径会把 `__env__`（或 `__return__` 求值结果）当解析产物 yield 出去，然后由 `_when_on_parsing` 的分派逻辑处理（若既不是 `Items`/`Request`/`Response`/生成器，就会被包成 `Items(data=...)`）。

### 12.7 `item_pipline`（`deploy.py:470-563`）——存储段

```
settings = load_config(key="pipline", default={})
if not settings: return super().item_pipline(items)
else:
  for setting in iterable(settings):
    setting = fmt_config(表4, ...)      # engine/match/__pre_scripts__/__post_scripts__/factory/exclude
    _items = copy.deepcopy(items)                       # 每套配置一份独立拷贝
    setting['exclude'] and _items.drop(setting['exclude'])
    __env__ = dynamic_condition(..., __env__={**globals(), **locals(), **setting, "items": _items}, scripts=match)
    if __flag__:
        if factory: __env__ = translate(factory)   # 异常重抛，但错误文案写的是 "函数名称: parse"（deploy.py:544-547，复制粘贴缺陷）
        if engine == 'factory':
            dynamic_insertion(**setting, __env__=__env__)      # 返回值被丢弃
        else:
            item_pipline.load_engine(spider=self, items=__env__['items'],
                                     request=__env__['items'].request,
                                     response=__env__['items'].response, **setting)
return items                                              # 返回原始 items，不是 _items
```

- `copy.deepcopy(items)`（`deploy.py:527`）在**每套存储配置**前执行一次；大 `Items` + 多套配置时是明确的 CPU/内存成本。
- `engine` 解析（`packages/item_pipline.py:18-59`）：字符串优先 `spider.items2<engine>`，其次模块内 `items2<engine>`（当前模块内没有定义任何 `items2*`，`grep` 已确认），最后 `universal.load_object(engine)`。
- `item_pipline.load_engine` 里有一条隐式成功语义：`kwargs.get('success') and "success" not in parameters and items.success()`（`packages/item_pipline.py:55-56`）——配置 `success: true` 且目标函数签名里没有 `success` 时，会替你把种子删掉。
- `return items` 与 `_items` 的差异意味着：**`exclude` 只影响落库视图，不影响管道后续/返回值**。

### 12.8 配置执行的三件套（`lego/packages/scripts.py`）

配置里所有“脚本字段”（`__pre_scripts__`/`__post_scripts__`/`match`/`factory`/`__return__`/`__callback__`）都由下面三者实现，它们是**整章最大的信任边界**：

| 函数 | 位置 | 行为 |
|---|---|---|
| `dynamic_condition` | `scripts.py:142-176` | 把 `__pre_scripts__` + 自动生成的 `__flag__ = all([...])` + `__post_scripts__` 拼成源码交给 `universal.translate` → 内部 `exec`（`utils/universal.py:911-970`（`exec` 在 `940`/`949`））。`scripts` 里字符串进 `all([...])`，可调用对象直接 `result(func=x, kwargs=__env__)` |
| `dynamic_insertion` | `scripts.py:106-140` | `translate(scripts, __env__)`，异常时重抛并附带回 `种子信息: __env__.get('seeds')` |
| `dynamic_return` | `scripts.py:25-70` | `__return__` 为 dict 时按键求值（`k` 为字符串则 `eval(k, __env__)`），值以 `"${expr}"` 形式则 `eval`；`finally` 必定执行 `dynamic_callback`（`__callback__` 同理求值执行） |

因此：

1. **配置字段等价于同进程 Python 代码**：`eval`/`exec` 的 globals 是 `scripts.py` 的模块 globals + 调用方注入的 `__env__`（含 `globals()`/`locals()` 合并，如 `deploy.py:191`）。
2. `dynamic_condition` 的 `__flag__` 由 `all([...])` 组合，**空脚本列表 → `all([]) == True`**，即“不写 match 就永远通过”。
3. 异常处理是“包装后重抛”（保留原异常类型，消息里追加 `函数名称` 与种子信息）。所以配置脚本报错会沿 `parse`/`item_pipline` 异常路径进入 `remove_seeds(backup='failure')`。
4. `dynamic_return` 的 `finally` 里也会执行回调（`scripts.py:69-70`），即**即使 `__return__` 分支抛异常，`__callback__` 仍会被执行**。

其它常在配置里出现的辅助函数也遵循同一范式：`is_success`（`scripts.py:178-219`）、`next_step`（`scripts.py:221-329`）、`turn_page`（`scripts.py:331-413`），它们的 `action` 支持 `follow/yield/to_task_queue/submit/<可调用>`，`to_task_queue?...` 形式还能串参数（`scripts.py:12-23` 的 `_fmt_action`）。

---

## 13. `MitmSpider`：流量驱动的生命周期

`MitmSpider` 继承 `DeploySpider`，但**几乎不走种子队列**：它的生命由 mitmproxy 的 addon 回调驱动。

### 13.1 构造（`mitm.py:194-204`）

```python
super().__init__(**kwargs)
self.options = kwargs.get('options') or {}
self.options.setdefault("listen_host", "0.0.0.0")     # 默认监听所有网卡
self.req2flow = kwargs.pop('req2flow', False)          # 注意：pop 在 super() 之后
self.master = empty
```

- 这里的 `settings = dict(...)` 同样是**未使用的噪声**（`mitm.py:195-200`）。
- **`req2flow` 的 pop 发生在 `super().__init__` 之后**，因此该键已经先被 `fmt_settings` 当成配置写入实例属性，随后又从 `kwargs` 弹出——两处状态并存，语义上属“既当配置又当开关”。
- `listen_host` 默认 `0.0.0.0`：代理端口对网络可达。

### 13.2 启动（`mitm.py:233-297`）

```python
async def _run_mitmproxy(self):
    block_global  = self.options.pop('block_global', False)
    with_termlog  = self.options.pop('with_termlog', False)
    with_dumper   = self.options.pop('with_dumper', False)
    opts = Options(**self.options)
    self.master = Master(opts)
    self.master.addons.add(*addons.default_addons(), keepserving.KeepServing(),
                           readfile.ReadFileStdin(), errorcheck.ErrorCheck())
    if block_global is False:
        block_addon = self.master.addons.get("block")
        self.master.addons.remove(block_addon)      # 移除全局地址拦截 addon
    if with_termlog: self.master.addons.add(termlog.TermLog())
    if with_dumper:  self.master.addons.add(dumper.Dumper())
    self.master.addons.add(self.Addon(self))
    logger.info(f'Proxy server listening at [服务地址] or 8080}')
    await self.master.run()
```

`run_spider`（`mitm.py:270-287`）没有沿用 `AirSpider.run_spider` 的取种子模型：

```python
self.dispatcher.create_future(self._run_mitmproxy)
while True:
    if (not self.is_on(STATUS.OnInit) and not self.forever
            and self.dispatcher.is_empty()
            and self.task_queue.is_empty(self.queue_name,
                                         threshold=getattr(self, 'spider.threshold', 0))):
        return 0
    time.sleep(1)
```

- `getattr(self, 'spider.threshold', 0)`（`mitm.py:281`）**永远返回 0**（实例上不存在名为 `spider.threshold` 的属性；正确写法应是 `self.from_settings('spider.threshold', default=0)`）。结果是 mitm 模式不支持阈值化退出。
- 退出条件比 `AirSpider` 少了 `is_make_finished()`，多了一个 1 秒轮询。
- `run_mitmproxy`（`mitm.py:289-297`）另起一条同步入口：`dispatcher.start()` + `asyncio.run(self._run_mitmproxy())`，`finally` 里 `dispatcher.shutdown()`。它与 `_when_run_spider` 的 `dispatcher.start()` 会冲突（Thread 只能 start 一次），二者只能择一使用。

### 13.3 Addon 的两个回调（信任边界与失败处理）

`Addon.request`（`mitm.py:53-106`）：

```
mock_request = flow2request(flow)                     # url/method/data/headers
seeds = spider.f2seeds(flow)                          # 子类实现：flow → 种子；返回空则放行
flow.seeds = seeds; mock_request.seeds = seeds
iter_events(BeforeRequest):
    FETTLE(Success) → remove_seeds(seeds)             # 命中“已处理”即删种
    FETTLE(Failure) → flow.kill()                     # 主动断流
    其他 FETTLE      → return
if mock_request.proxies_key:
    response = mock_request.to_response(downloader=..., hooks={before:[random_ua, set_proxies]})
    self.response2flow(flow, response)                # 用自建请求的结果替换 flow 响应
except Exception: ExceptionOccurs + sleep(1)
finally: self.req2flow and self.request2flow(flow, mock_request)   # 可选：把改造后的 Request 写回 flow
```

`Addon.response`（`mitm.py:108-152`）：

```
mock_request = flow2request(flow); mock_response = flow2response(flow)
seeds = getattr(flow, "seeds", None)
seeds and self.spider._total_number_of_requests.increment()   # 直接操作实例属性，绕过 statistics_id 分组
iter_events(AfterRequest):
    FETTLE(Success) → remove_seeds(seeds)
    FETTLE(Failure) → seeds and self.spider._number_of_failure_requests.increment()
    其他 FETTLE      → return
spider.consume(flow, mock_response)                  # 解析 + 管道（异步派发）
except Exception: ExceptionOccurs + sleep(1)
```

要点：

- `_total_number_of_requests.increment()`（`mitm.py:115`）是对**字典**调用 `increment()`。`AirSpider.__init__` 里该属性是 `dict`（`air.py:122`）。若字典为空，这里会 `AttributeError` 并被外层 `except` 吞掉（记 `ExceptionOccurs` + `sleep(1)`）。**这是可复现的静态事实**，但实际是否触发取决于字典是否已被别的路径填入计数器对象——属待测假设。
- `Addon` 内部**不再经过 `submit`/`on_consume`**：请求阶段直接同步执行事件，解析阶段通过 `consume`（`mitm.py:309-363`）以 `dispatcher.create_task({"func": main}, limit=True)` 派发。`main` 内部自己串 `BeforePipline → item_pipline → AfterPipline`，FETTLE 语义与 `AirSpider._when_on_pipline` **不一致**（例如 `Failure` 时 `flow.kill()` 而非 `on_retry`）。
- `req2flow` 开启时 `request2flow`（`mitm.py:185-192`）会用 `request.request`（`PreparedRequest`）**重写 flow.request**，包括 body 与 headers——即“拦截 + 改写上行流量”。
- `f2seeds`（`mitm.py:300-307`）是抽象方法（`pass`），返回 `None`/空则整条 flow 被放行（`if not seeds: return True`，`mitm.py:66-67`）。

---

## 14. 状态 / 错误 / 清理路径总表

| 触发点 | 代码位置 | 行为 | 后续 |
|---|---|---|---|
| `before_start` 抛异常 | `mixin.py:212-231` | 计数，<15 次 sleep(1) 重试 | 达上限 `raise` |
| `BeforeStart` 返回 `False` | `mixin.py:325-327` | `sleep(60)` → `STATUS.Failure` | `_when_run` 重跑 `before_start` |
| 任务方法抛非 fatal 异常 | `mixin.py:240-265` | `ExceptionOccurs` + sleep(1) | **无限重试** |
| `BeforeClose` 返回 `False` | `mixin.py:376-378` | `sleep(60)` → `Failure` | 重跑任务方法 |
| 关闭收尾 | `mixin.py:382-393` | `AfterClose` 事件 → `clear_events(target)` → `BeforeClose` 状态位 | fingerprint 名下事件全清 |
| 初始化失败 | `air.py:360-365` + `1351-1368` | 写 `init_history.exception` + record，`raise` | 包装器 sleep(5) 重试 |
| 初始化锁丢失 | `air.py:291-299`、`165-172` | 停止投放并 `return init_history` | 状态位 `OnInit` 在 `finally` 移除 |
| 取种子异常 | `air.py:1487-1502` | `ExceptionOccurs` + sleep(1) | 生成器 `return`（静默） |
| 队列空但未满足退出条件 | `air.py:410-445` | 心跳提示 / `smart_reverse` / 双层 sleep | 循环 |
| 请求异常 | `air.py:1876-1889` | `ExceptionOccurs` + `remove_seeds(backup='failure')` | 无重试 |
| 解析异常 | `air.py:1952-1966` | 同上 | 无重试 |
| 管道异常 | `air.py:2068-2082` | 同上 | 无重试 |
| 达到最大重试 | `air.py:957-994` | 反爬检测 + 告警 + `failure` 备份 | `FETTLE(Failure)` |
| 消费到 `FETTLE(Shutdown)` | `air.py:2126-2127` | `return` 结束消费流 | — |
| `shutdown()` | `air.py:1176-1183` | `BeforeStop` 事件 + `command.stop()`，并 `atexit` 注册清队列 | 进程退出时 `TaskQueue.clear` |
| mitm addon 异常 | `mitm.py:93-104`、`142-151` | `ExceptionOccurs` + sleep(1) | 该 flow 放弃 |

---

## 15. 扩展点清单（给二次开发）

| 目的 | 覆写/传入 | 位置 |
|---|---|---|
| 自定义种子来源 | `make_seeds`（或配置 `init.engine`） | `air.py:470-477` / `deploy.py:92` |
| 自定义请求构造 | `make_request`（或配置 `download`） | `air.py:780-788` / `deploy.py:216` |
| 自定义解析 | `parse` / 种子或请求上的 `callback`（或配置 `parse`） | `air.py:1048-1058` / `deploy.py:292` |
| 自定义存储 | `item_pipline` / `Items.callback`（或配置 `pipline`） | `air.py:1060-1063` / `deploy.py:470` |
| 批量模式 | 子类设 `enable_batch_mode=True` + 实现 `make_batch_seeds` / `get_continue_seeds` | `air.py:479-499` |
| 事件注入 | `on(STATUS.X).do(...)`、`before_start` 注册、配置 `events` | `mixin.py:278-288,397-421` |
| 后台常驻任务 | `add_background_task(func, task_worker_name=...)`、配置 `guards` | `mixin.py:535-563,423-427` |
| 勘测模式 | `survey` / `survey_queue` / `survey_pipe` | `air.py:110-111,135-137,1198-1225,1979-1993` |
| 单机复用解析器 | `AirSpider.listen()` / `s2o()` | `air.py:2176-2304` |
| 代理 | `proxies_key` + `before_request.set_proxies` | `air.py:147` / `packages/before_request.py:44-86` |
| 流量驱动 | 继承 `MitmSpider` 实现 `f2seeds`、覆写 `consume` | `mitm.py:300-363` |

---

## 16. 代表性离线推演（假设标注）

以下推演均为静态推导，**未执行**。

### 推演 A：一次 `task_name="all"` 的最小任务

前提：`MySpider(AirSpider)`，`make_seeds` 返回 `[{"url": "[服务地址]"}]`，`make_request` 用默认实现（`Request(**seeds)`），`parse` 用默认实现，`concurrency=1`。

1. `MySpider()` → `MetaForPangu.__call__` → `__init__`（默认 `task_name="all"`, `queue_name="<module>:MySpider"`）→ `modify_ins` 套上全部 `_when_*` 包装器（`air.py` 11 个 + `mixin.py` 的 `run`/`before_start`/`before_close` 等）→ `after_init` → `start_task`。
2. `run`（包装）→ `before_start`（包装）：先 `AirSpider.before_start` 注册 6 个事件，再触发 `BeforeStart` 事件（空）→ 返回 `None` → 进入阶段 B。
3. `MixinTask.run` 解析 `task_name="all"` → `getattr(self,'all',None)` 为 `None` → `getattr(self,'run_all')`（包装版）。
4. `run_all` 包装：`put_status(Wait)`，注册一次性 `BeforeInit.priority(0)` 事件；`run_all` 方法起 `InitThread`，主线程 `while is_on(Wait): pass`。
5. InitThread：`_when_run_init` → `put_status(OnInit)` → `BeforeInit` 事件（一条 disposable，priority 0）→ `remove_status(Wait)` → 主线程忙等结束。
6. `run_init` 方法体：`LocalQueue.is_master` 恒 1 → `enable_lock_guard = key_exist(lock_key)`；本地队列未创建该键 → `False`，不起续锁线程。`make_seeds` 产出 1 条 → 切片保留 1 条 → `put_seeds(where="init", update_cnt=True)` → `_when_put_seeds` 触发 `BeforePutSeeds`（空）→ `Item.rebuild_fingerprint` → `LocalQueue.put` 写 `current` 并更新 `record` 的 `current_total/current_success/total/success` → 迭代结束后走 `for...else`，写 `finish/queue_id`、`log_seed_init_finish_reconcile`、`delete_record`（默认 `init.record.delete=True`）。
7. 主线程：`run_spider` 包装 → `dispatcher.start()`（1 个 worker）→ 心跳线程 → `put_status(OnSubmit)` → `run_spider` 方法进入 `while True`：`get_seeds`（count = 1 - 0 = 1）→ `LocalQueue.get` 从 `current` 取 1 条并**同时放入 `temp`**（`queues.py:712-717`）→ `AfterGetSeeds` 事件（空）→ yield 种子 → `submit(seeds)`。
8. worker：`on_consume(on_request(request))` → `BeforeRequest` 事件链：`set_worker_addr` → `random_ua` → `set_proxies`（`proxies_key` 空则直接返回）→ 下载器 `fetch` → `AfterRequest`：`show_response` 打印、`is_success` 判定并休眠 → `on_parsing` → 默认 `parse` 产出 `Items` → `on_pipline` → `BeforePipline.add_crawler_info` → `item_pipline`（`logger.debug` + `items.success()`）→ `items.success()` 触发 `remove_seeds(seeds)`（默认 `qtypes="temp"`，`air.py:712-731`）→ `AfterPipline`（空）。
9. 下一轮 `get_seeds` 返回 `None` → `FETTLE(Empty)`→`run_spider` 的 Empty 分支：`OnInit` 已移除、`forever=False`、`size()==0` → `QUEUE_REPORT_KEY` 空 → `dispatcher.is_empty()`（worker 已归零）→ `is_make_finished`（`record` 已被删除且无锁）为真 → `return count=1`。
10. `_when_run_spider` 收尾：`AfterSubmit` 事件（空）→ 返回汇总字典 → `finally`：`remove_status(OnSubmit)`、`dispatcher.shutdown()`、打印 `[爬虫运行完成]`。`before_close` → `AfterClose` → `clear_events`。
11. `repeat` 未设置 → `start_task` 返回实例，`MySpider()` 调用结束。

### 推演 B：`DeploySpider` 配置求值链（假想配置）

```yaml
base: {statistics: true}
init: [ {engine: {$config: 0, url: "[服务地址]", page: 1}} ]
download: [ {url: "${seeds[url]}", method: get, max_retry: 3} ]
parse: [ {engine: xpath, mode: 0, rules: {name: "//h1/text()"},
          mapping: {title: "${name}"}, callback: null} ]
pipline: [ {engine: "myapp.storage:save", exclude: [url]} ]
```

推导（关键点）：

- `make_seeds`：`init` 是 list → `_fmt_init_slice(None)=slice(None)` 全量；`engine` 解析为 dict → `load_engine` 走 `iterable(engine or {})` → yield 该配置字典本身。
- `make_request`：`load_config(key="download", index=seeds.get("$config",0))` → 取第 0 套；`__render__` 默认 `{after_request:0, before_request:0}` → `config2request` 把 `"${seeds[url]}"` 渲染成 `[服务地址]`，`max_retry=3` 直接进 `Request`。
- `parse`：`response.request["$config", 0]` → 0 → 取第 0 套；`mode=0` → `Response.extract`；`rules` 先整体用 seeds 渲染（`page` 等可用），`mapping` 再渲染一次；产出 `Items`，`callback` 为 `None` → 落回 `self.item_pipline`（`deploy.py:333-339` 默认值就是 `self.item_pipline`）。
- `item_pipline`：`engine="myapp.storage:save"` 不是 `items2*` 前缀 → `universal.load_object` 导入；`exclude=["url"]` 先把 `_items` 的 `url` 丢掉，再把 `_items` 交给存储函数；`success` 未配置 → 不自动 `items.success()`（种子需在存储函数内自己删或由后续流程删）。

**注意 `download` 段的 `__post_scripts__` 会被忽略（`deploy.py:267` 的复制粘贴缺陷）**，上面配置若写了 `__post_scripts__` 不会生效。

### 推演 C：`MitmSpider` 的一条 flow

1. `MitmSpider(options={"listen_port": 8080})` → `task_name` 默认 `all` → `run_all` → `run_init`（若没有 `init` 配置且 `make_seeds` 未实现会抛 `NotImplementedError`，被 `_when_run_init` 捕获重试——**所以 mitm 模式实际使用时应把 `task_name` 设为 `"spider"` 或显式覆写 `run_init`**；属源码事实推出的运维结论）。
2. `MitmSpider.run_spider`（包装后）→ `dispatcher.start()` → `create_future(_run_mitmproxy)` → `Master` 启动、移除 `block` addon、挂载 `Addon(self)`。
3. 客户端经过代理发起请求 → `Addon.request`：`f2seeds(flow)` 返回种子 → `BeforeRequest` 事件 → 若 `proxies_key` 非空则用自建 `Request.to_response` 重新请求并把结果写回 flow → `finally` 中（若开启）`request2flow` 改写上行。
4. 响应 → `Addon.response`：`AfterRequest` 事件 → `consume` → `parse` → `BeforePipline`/`item_pipline`/`AfterPipline`（在 `dispatcher` 任务里，`limit=True`）。
5. `run_spider` 的 1 秒轮询：`dispatcher.is_empty()` 且队列空 → `return 0`；但 mitm 的种子由 `f2seeds` 动态产生，**若 `f2seeds` 会写队列，队列永不空则永不退出**（属依赖实现的行为）。

---

## 17. 源码事实 vs 待测假设

**已核实的源码事实**

1. `Spider = BaseSpider = AirSpider`（`__init__.py:10`）；`DeploySpider`/`MitmSpider` 不是默认导出。
2. 实例化即运行：`task_name` 非空时 `MetaForPangu.__call__` 直接 `start_task`（`mixin.py:104-131` + `air.py:86`）。
3. `_when_*` 包装器按名字改写实例属性（`mixin.py:58-64`）：`air.py` 内 11 个，加 `mixin.py` 的 `run`/`before_start`/`before_close`（另有 monitor 相关 2 个：`mixin.py:728`、`mixin.py:933`），清单见 §2.3。
4. `run_init` 的 `count` 从未自增（`air.py:216` 初始化为 0，全文无 `count +=`）。
5. `deploy.py:267` 把 `__post_scripts__` 传成 `settings['__pre_scripts__']`。
6. `deploy.py:543-548` 的异常文案在 `item_pipline` 里写成 `"函数名称: parse"`。
7. `mitm.py:281` 用 `getattr(self, 'spider.threshold', 0)`，点号属性名不存在，恒取 0。
8. `mitm.py:115/130` 对字典 `self.spider._total_number_of_requests` 调 `.increment()`。
9. `DeploySpider.config` / `MitmSpider.config` 恒返回 `{}`（`deploy.py:39`、`mitm.py:230`）。
10. `_when_run` 对非 `fatal` 异常无次数上限地重试（`mixin.py:244-265`）。
11. `before_close` 返回 `STATUS.Failure` 会重跑任务方法（`mixin.py:246-247`）。
12. `_when_put_seeds` 两次迭代 `seeds`（`air.py:1265` 与 `air.py:695`）。
13. `dynamic_condition` 用 `universal.translate` → `exec`；`_wait_for_block_condition` 与 `dynamic_return` 用 `eval`（`deploy.py:112`、`scripts.py:41-62`）。
14. 反爬规则文件路径写死为 `<lego>/templates/anti_crawler_rules.json`，每次检测重新读文件（`air.py:800-811`）。
15. `LocalQueue.is_master` 恒 1（`queues.py:627-638`），本地模式下初始化锁与续锁线程不生效。

**待测假设（需在测试环境验证，未验证）**

1. `mitm.py:115` 的 `dict.increment()` 是否必然抛错——取决于运行期该字典是否已被 `_when_on_request` 写入过计数器对象。mitm 路径不经过 `_when_on_request`，倾向“必抛，被 `except` 吞掉并 `sleep(1)`”，但**未实测**。
2. `AirSpider.listen()`（`air.py:2191-2202`）把 `task_queue` 设为 `empty`；`Listener.get_result` 走 `on_pipline`/`on_parsing` 时若触发 `follow`/`next_step(to_task_queue)`/`NewTask`（都会 `put_seeds`），将落到 `empty` 上。是否在所有情况下都报错，取决于具体配置路径，未实测。
3. `crawl()`（`air.py:1065-1077`）多次调用（同一实例）是否因 `Dispatcher` 线程只能 `start()` 一次而失败，未实测。
4. `init.record.delete=False` 是否必然导致不退出：`LocalQueue.is_make_finished` 依赖 `os.environ` 里 record 键是否为空（`queues.py:647-654`），而 `set_record` 的存储介质是 `os.environ`——在 Windows 上 `os.environ` 对非 ASCII/含特殊字符键的处理与限制可能不同，未实测。
5. Redis 队列路径（`RedisQueue`）下 `renew_master` / `is_master` 的 Lua 语义与本地完全不同，本章只覆盖到 `queues.py:1940` 的签名；`init` 的多节点竞态行为未实测。
6. `exclude` 与 `mapping` 在 `Items.drop` / `process_dict_objects` 的真实效果（含类型转换副作用）未实测。

---

## 18. 有证据的优化候选与验证方式

| # | 候选 | 证据 | 风险 | 验证方式 |
|---|---|---|---|---|
| 1 | 修正 `deploy.py:267` 的 `__post_scripts__` 传参 | 源码明显复制粘贴 | 低；修正后 `download.__post_scripts__` 会开始生效（行为变化需回归） | 构造带 `__post_scripts__` 的 `download` 配置，断言脚本被执行一次而非两次 |
| 2 | 修正 `mitm.py:281` 为 `self.from_settings('spider.threshold', default=0)` | 点号属性名恒不存在 | 低；会让阈值真正生效 | 设 `spider.threshold=5` 并留 5 条未消费种子，确认不退出 |
| 3 | `run_all` 的 `while is_on(Wait): pass`（`air.py:461-463`）改为带 `Event.wait(0.01)` 或 `time.sleep(0)` 的让出 | 忙等空转占用一整核 | 低 | 构造初始化耗时 2s 的爬虫，比较 CPU 占用与唤醒延迟 |
| 4 | `_load_anti_crawler_rules` 增加进程内缓存（按 mtime） | 每次重试都读盘 + `json.load`（`air.py:789-812`） | 低；需支持热更新 | 循环 1e4 次调用计时；对比文件变更后是否自动重载 |
| 5 | `_when_put_seeds` 先 `materialize` 一次 seeds 再复用 | `air.py:1265` 与 `air.py:695` 二次迭代 | 中；需要兼容 `Item` 单值与生成器 | 用生成器作 `seeds`，断言 `log_seed_put_reconcile` 的 `seeds_put_len` 与实际入队数一致 |
| 6 | `item_pipline` 的 `copy.deepcopy(items)`（`deploy.py:527`）改为惰性/按需拷贝 | 每套配置全量深拷贝 | 中；`exclude` 需要隔离 | 构造 1e4 行 `Items` + 3 套 `pipline`，测内存峰值与耗时 |
| 7 | `Request.original_seeds` 的深拷贝（`request.py:199-206`）在批量模式下缓存 | 每次访问 O(n) 深拷贝 | 中；需保证调用方修改不影响原始 | 批量 1e3 种子，测量 `_handle_continue_seeds` 耗时 |
| 8 | 为 `_when_run` 的通用异常重试加最大次数/指数退避 | `mixin.py:244-265` 无上限 | 中；可能改变“永不放弃”的既有语义 | 制造必失败任务，观察是否按配置放弃并进入 `before_close` |
| 9 | 统一 `MitmSpider` 与 `AirSpider` 的 FETTLE 语义（`mitm.py:311-363`） | 两套管道 FETTLE 处理不一致 | 高；影响面大 | 用同一组 `Item` 分别跑两条路径，比对种子/队列最终状态 |

---

## 19. 信任边界与安全相关（仅架构描述）

本章不提供任何规避控制、注入或入侵手法，只记录**信任边界与失败处理**，供加固参考。

1. **配置即代码**：`__pre_scripts__` / `__post_scripts__` / `match` / `factory` / `__return__` / `__callback__` / `block`（字符串）全部经 `eval`/`exec` 在**同一进程**内执行，作用域是 `lego.packages.scripts` 的 globals 叠加调用方注入的 `__env__`（含 `globals()`/`locals()`，见 `deploy.py:191,391,530`）。信任边界结论：**能把配置写进 spider 的人，等价于能在该进程执行任意代码**。加固方向是“配置来源可信 + 只读校验 + 独立降权进程”，而不是试图在脚本内做字符串黑名单。
2. **事件注入**：`DeploySpider.before_start` 会把配置里的 `events` 注册为事件函数（`deploy.py:44-53`），`func` 支持字符串导入路径（`mixin.py:397-421`，`EVENT.do` 里 `load_object(func, reload=True)` 见 `state.py:145-160`）。`guards` 会把配置项交给 `add_background_task`，其中 `func == "$shell"` 分支会构造 `Application` 并 `subprocess.Popen(..., shell=True)`（`mixin.py:535-563`（`$shell` 分支在 `554-558`）、`988-1034`（`Application`））。这两处是“配置 → 事件 / 后台进程”的直连通道，应在配置入库前做来源审计。
3. **代理监听面**：`MitmSpider` 默认 `listen_host="0.0.0.0"`（`mitm.py:201`），并在 `block_global=False`（默认）时**移除 mitmproxy 的 `block` addon**（`mitm.py:252-255`）。这会让代理对外可达且不受全局地址拦截；加固方向是把 `listen_host` 收敛到回环、显式开启 `block_global`、并放置于受控网络平面。
4. **上行改写**：`req2flow=True` 时 `request2flow`（`mitm.py:185-192`）会用 `PreparedRequest` 重写 `flow.request`（含 body/headers）。这是“被动观测 → 主动改写”的开关，默认关闭（`mitm.py:203`）。
5. **外部上报**：`init_history_report_platform`（`queues.py:613-615`、`2005-2012`）、`report`（`queues.py:580-582`、`1883-1893`）、`WorkerView.post`（`core/views.py:88-118`）会把包含 `host` / `client` 公网 IP（`air.py:199-200`）、队列名、统计数量的信息写往外部通道。配置审查时应把它们视同“日志出网”，按需关闭或脱敏。
6. **凭证**：本章不输出任何凭证；维护笔记中请只记录环境变量名或密码管理器条目位置（遵循仓库 `AGENTS.md`）。

---

## 20. 文件清单与读取行号

以下为本章实际逐行读至 EOF 的记录（空文件单独注明；未读完范围见 §21）。

| 相对路径 | 总行数 | 实际读取范围 | 是否到 EOF |
|---|---|---|---|
| `lego/core/spider/__init__.py` | 11 | 1–11 | 是 |
| `lego/core/spider/air.py` | 2305 | 1–250, 251–500, 501–750, 751–1000, 1001–1250, 1251–1500, 1501–1750, 1751–2000, 2001–2305 | 是（末行 `2305` 结尾换行） |
| `lego/core/spider/deploy.py` | 566 | 1–300, 301–566 | 是 |
| `lego/core/spider/mitm.py` | 375 | 1–375 | 是 |

章节中引用的**外部协作者**文件（按需选择性阅读，非穷尽；行号仅覆盖引用段落）：

| 相对路径 | 读到的行号范围 | 用途 |
|---|---|---|
| `lego/core/mixin.py` | 1–300, 301–630, 631–1041（全文） | 元类、`_when_run`、事件注册、状态位、`MixinTask` |
| `lego/core/views.py` | 1–125（全文） | `WorkerView` 外部调用契约 |
| `lego/core/dispatcher.py` | 516–752（`Dispatcher` 类），1–80 的符号清单 | `create_task`/`create_future`/`running`/`shutdown` |
| `lego/state.py` | 1–120, 120–260, 260–300, 300–400, 381–470, 605–660 | `EVENT`/`STATUS`/`iter_events`/`FETTLE` |
| `lego/libs/models/queues.py` | 27–66, 256–360, 617–825；`RedisQueue` 仅读 1835–1865 附近方法清单 | `Item`/`TaskQueue`/`LocalQueue` 语义 |
| `lego/libs/network/request.py` | 101–230, 380–530 | `Request` 构造、`seeds`/`original_seeds`/`to_task_queue`/`__getitem__` |
| `lego/libs/network/response.py` | 1–70（符号清单）、631+ 的 `fmt_cookies` 签名 | `Response` 与反爬检测依赖 |
| `lego/packages/scripts.py` | 1–413（全文） | `dynamic_condition`/`dynamic_insertion`/`dynamic_return`/`next_step`/`turn_page` |
| `lego/packages/make_seeds.py` | 767–804（`load_engine`）+ `grep` 的函数清单 | `init.engine` 分派 |
| `lego/packages/make_request.py` | 1–44（全文） | `config2request` |
| `lego/packages/on_parsing.py` | 1–42（全文） | `mode` 映射与 `rules` 渲染 |
| `lego/packages/item_pipline.py` | 1–59（全文） | 存储引擎分派与隐式 `success` |
| `lego/packages/before_request.py` | 1–86（全文） | `random_ua` / `set_proxies` |
| `lego/packages/after_request.py` | 1–122（全文） | `show_response` / `is_success` |
| `lego/packages/before_pipline.py` | 1–85（全文） | `add_crawler_info` 等 |
| `lego/packages/after_get_seeds.py` | 1–26（全文） | `set_worker_addr` |
| `lego/packages/before_start.py` | 1–67（全文） | Slack/WeChat 启动上报 |
| `lego/utils/universal.py` | 63–100, 462–575, 911–975 + 符号清单 | `iterable`/`generator`/`result`/`translate` |
| `lego/libs/extractors.py` | 349–394 | `JsonExtractor.extract` |
| `lego/core/downloader/base.py` | 30–60 | `BaseDownloader.fetch` 契约 |

## 21. 未读完 / 未覆盖范围（明确声明）

1. **本包其余目录未做全文走读**：`lego/core/downloader/*`（18 个 `.py`：`base.py` + 17 个下载器实现）、`lego/core/pandora/*`、`lego/router/*`、`lego/utils/*`（除 `universal.py` 节选）、`lego/libs/models/variable.py`、`lego/libs/models/counter.py` 等。上述文件只在被本章引用处选择性阅读，**不构成完整覆盖**。
2. `lego/libs/models/queues.py` 的 `RedisQueue`（826–2017）与 `QueueGroup`（2018–2331）**未逐行阅读**，本章关于多节点/分组队列的结论仅依据方法签名与注释，属待验证。
3. `lego/state.py` 的 `STATE`/`VariableG`/`VariableS` 生命周期细节（400–605）未逐行阅读。
4. `lego/core/dispatcher.py` 的 `TaskLock`/`Worker`/`TaskScheduler`/`ResultProcessor` 内部（1–516）未逐行阅读，`running` 的精确语义只依据 `dispatcher.py:683-690`。
5. 本章**未执行任何测试、未运行 `import lego`、未访问任何外部服务**；所有“行为”结论均为静态推导，运行期差异已列入 §17 的待测假设。

---

### 交付说明

- 本章为静态走读产物，可直接作为维护手册章节保存。
- 引用格式统一为 `相对路径:行号`，相对根为 `D:/envs/lego_312/Lib/site-packages/`。
- 未包含任何凭证、真实业务地址；示例 URL 统一使用 `example.com`。
