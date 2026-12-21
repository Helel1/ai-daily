# 第 9 章 Depends 的配置、资源和队列

> 本章读者：维护 `depends-swa` 的工程师。目标是把「配置从哪来、凭证怎么取、资源实例怎么锁、队列怎么落地、失败后怎么收尾」这五条链路讲透，便于你在不改动框架代码的前提下判断一处报错的归属层。
>
> 静态走读范围（本章穷尽范围）：`depends/` 根目录全部 `.py` 与 `VERSION`，以及 `depends/libs/` 下全部 `.py`。为说明调用关系，另选择性阅读了 `depends/templates/v1.py`、`depends/packages/{logs,makeup_task,reporting}.py`、`depends/utils/{cache,ids,eip}.py`、`depends/templates/v5.py`，以及 `lego` 侧基类 `lego/libs/models/queues.py`、`lego/utils/universal.py`、`lego/core/mixin.py`、`lego/core/spider/air.py` 的片段。
>
> 证据约定：所有 `文件:行号` 指安装包内相对路径；未标注即为源码事实，标注「待测假设」的为静态推断、需要在可运行环境中验证。全程只读静态分析，**没有导入执行包、没有联网、没有跑测试**。

---

## 9.1 定位与版本

安装包路径：`D:/envs/lego_312/Lib/site-packages/depends/`。

| 项 | 值 | 证据 |
|---|---|---|
| 分发名 | `depends-swa` 2.3b43 | 题设 + `depends/VERSION` |
| VERSION 文件内容 | `2.3.beta43`（单行，无换行） | `depends/VERSION:1` |
| 运行时版本读取 | `read_version()` 打开同目录 `VERSION` 并 `strip()` | `depends/version.py:10-13` |
| 宿主框架 | 必须有 `lego`，否则 `ImportError` | `depends/__init__.py:9-12` |

`depends/libs/` 是「基础组件层」：不实现业务，只提供被 `depends/packages/`、`depends/templates/` 和 `depends/utils/` 共同复用的**传输、资源、队列、日志**四类底座。本章五个主角：

- **配置** = `depends/settings.py`（常量 + 平台 API 表 + 内外网探测）
- **传输** = `depends/libs/network.py`（签名 / OAuth / 重试 / 超时阶梯）
- **资源** = `depends/libs/factory.py`（把平台资源变成 Redis/Mongo/Kafka/ES/云厂商客户端）+ `depends/libs/resource.py`（资源实例的锁与用量上报）
- **队列** = `depends/libs/queues.py`（多子队列的种子队列组）+ `depends/libs/queue_manager.py`（启动期 temp→current 翻转与分布式锁）
- **日志** = `depends/libs/log.py`

---

## 9.2 `depends/__init__.py`：导入即生效的三件事

全文 46 行，全部是导入期副作用，没有导出符号。

```python
# depends/__init__.py:9-21
try:
    import lego
except ImportError:
    raise ImportError("depends 必须依赖 Lego 框架才可使用, 请先安装 Lego")

try:
    import builtins, sys
    if sys.version_info > (3, 8):
        builtins.__dict__["lego"] = lego
except:  # noqa
    pass
```

三件事：

1. **硬依赖 lego**（`:9-12`）。任一模块 `import depends` 即触发；这也意味着 `depends` 的任何子模块都无法在纯 Python 环境里单独做单元测试，除非伪造 `lego`。
2. **把 `lego` 注入 builtins**（`:18-19`），Python > 3.8 生效。这是全仓库大量代码直接写 `lego.xxx` 而不 import 的原因（如 `depends/libs/factory.py:81` 的 `lego.LocalQueue()`、`depends/libs/queues.py:18` 的 `from lego import RedisQueue`）。副作用：任何第三方包在 `depends` 之后导入，都能看到 `builtins.lego`，属于隐式全局命名空间污染。
3. **自动埋点**（`:23-47`）：

```python
tracking_enabled = os.environ.get('DEPENDS_AUTO_TRACKING', 'true').lower() != 'false'   # :27
lego_tracking   = os.environ.get('DEPENDS_AUTO_TRACKING_LEGO', '').lower()              # :29
depends_tracking= os.environ.get('DEPENDS_AUTO_TRACKING_DEPENDS', '').lower()           # :30
from depends.utils.tracking_manager import UnifiedTrackingManager                       # :32
```

分支语义（`:34-44`）：默认 `tracking_enabled=True` 且两个子开关都为空 → 走 `else`，**同时对 lego 和 depends 打补丁**；若任一子开关为 `'true'` → 进入「分别控制」，只 patch 被显式点名的那个；整段被 `except Exception` 包住，失败仅 `warnings.warn`（`:45-47`），不阻塞导入。

对维护者的实际影响：

- `UnifiedTrackingManager.patch_depends_components()` 声称覆盖「packages、utils、libs 所有组件」（注释 `:40`、`:42`）。也就是说 `libs/queues.py`、`libs/factory.py` 的方法**可能在类级别被替换**，你在调试时看到的 `__wrapped__`、额外耗时、异常栈里多出来的一帧，很可能来自埋点而不是业务代码。
- `depends/utils/tracking_manager.py:256` 与 `depends/utils/tracking_integration.py:244` 里有被注释掉的 `'depends.libs.queues.SeedsQueueGroup.get'`，说明队列热点方法曾被列入埋点名单后又摘除。若要排查「为什么 `get` 慢」，先看这两个文件的名单是否被重新启用。
- 该导入期分支是**唯一**的全局开关位置，且只作用于本进程；分布式部署时逐机设置环境变量，容易出现「一台机器有埋点、一台没有」的观测偏差。

---

## 9.3 `depends/settings.py`：配置总闸

全文 234 行。它是**导入即执行**的模块：`import depends.settings` 会做 DNS/HTTP 探测、写 `sys.path`、取本机 IP。任何模块间接引用它（`depends/libs/network.py:18-19`、`depends/libs/factory.py:16`）都会承担这个成本。

### 9.3.1 两个探测函数

```python
# settings.py:16-27
def ping(addr, count=1, timeout=1):
    system_name = platform.system().lower()
    if system_name == 'windows':
        command = ['ping', '-n', str(count), '-w', str(timeout * 1000), addr]
    else:
        command = ['ping', '-c', str(count), '-W', str(timeout), addr]
    return subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE).returncode == 0
```

`ping` 在 `depends/` 目录内**没有任何调用点**（全量 grep 确认），属于历史遗留工具函数。它的失败模式值得记一笔：`subprocess.run` 未加 `timeout=`，若系统 `ping` 因 DNS 阻塞会挂住调用方；返回值只看 `returncode`，`stderr` 被丢弃。

```python
# settings.py:30-44
def is_private(times=3):
    import urllib.request
    for _ in range(times):
        try:
            request = urllib.request.Request("[服务地址]")
            with urllib.request.urlopen(request, timeout=10) as response:
                content = response.read().decode('utf-8')
                assert "sandalwood platform" in content
                return True
        except AssertionError:
            return False
        except Exception:
            pass
    else:
        return False
```

语义要点：

- **判定「内网」= 目标页正文含特定字样**（`:37`）。能连通但对端返回了别的页面（例如运营商劫持页、门户改版）→ `AssertionError` → 立刻返回 `False`（`:39-40`），不会重试。反过来，任何能把该字样回显给你的人都能把进程「骗」进内网分支。
- 三次尝试、每次 `urlopen(timeout=10)`：最坏约 30s 的**导入期阻塞**；异常吞掉（`:41-42`）后 `else` 返回 `False`。
- 结果直接落到模块常量 `USE_PRIVATE`（`:54`），并在 `depends/libs/factory.py:98,165,208,241`、`depends/libs/network.py:137,190` 作为**默认参数值**固化。这是本章最需要注意的一点：**默认参数在函数定义时求值**，所以运行期改 `settings.USE_PRIVATE` 对已定义函数的默认值无效；要切换网络平面只能改环境变量（`$is_qa`/`$is_dev`，见 9.4.5）或显式传参，或重启进程。

### 9.3.2 模块级常量

| 常量 | 行号 | 说明 |
|---|---|---|
| `BASE_DIR = os.getcwd()` / `sys.path.append(BASE_DIR)` | `:47-48` | 导入即把**当前工作目录**塞进 `sys.path`；cwd 不同 → 可导入模块集合不同，是「本地能跑、调度器上 ImportError」的经典来源 |
| `HOST_IP = str(ip.get_host_ip())` | `:49` | 导入期取本机 IP 一次并缓存 |
| `SECRET_KEY` | `:51` | 请求签名密钥，构建期占位符，运行期由打包/注入流程填值（此处不输出值） |
| `VERSION = "1.0"` | `:52` | 与 `VERSION` 文件的 `2.3.beta43` **无关**，是遗留常量，勿混用 |
| `TOKEN_KEY = "SERVER-AUTH-TOKEN"` | `:53` | Redis 中缓存 OAuth token 的键名 |
| `USE_PRIVATE` | `:54` | 见 9.3.1 |
| `WECHAT_TOKEN_KEY = "WECHAT-ACCESS-TOKEN"` | `:55` | 企业微信 token 缓存键 |
| `DEFAULT_REDIS_CONFIG = {'alias': 'pdd'}` | `:57-59` | 默认 Redis 别名；`network.with_auth` 用它缓存 token（`network.py:163`） |
| `TOPIC` | `:234` | 默认上报 topic（`packages/logs.py:17` 引用） |

### 9.3.3 环境平面表与 API 表

```python
# settings.py:61-69
AC_PLATFORM_HOST = {
    "extranet": "https://<外网域名>/sandalwood",
    "intranet": ["http://<内网IP>:9000", "http://<内网IP>:9000"],
    "qa":       "http://<QA地址>/sandalwood",
    "dev":      "http://<开发地址>/sandalwood"
}
```

- `intranet` 是**列表**，`depends/libs/network.py:213-215` 对它做 `random.choice`，实现内网多入口的朴素负载均衡（无健康检查、无粘性，失败只会走重试）。
- `AC_PLATFORM_API_CONFIG`（`:70-233`）是 `tag -> {api, method, auth, ...}` 的注册表，约 30 个 tag。归类：

| 类别 | 代表 tag | `auth` | 备注 |
|---|---|---|---|
| 资源池（本章核心） | `RESOURCE`（`:148-153`） | `sign` | 唯一 `sign` 的 tag；`log_flag: False` |
| OAuth | `AUTH`（`:154-171`） | `None` | 走 `intranet_headers` / `extranet_headers` 两套头（`:157-163`），body 为 `client_credentials` 表单（`:164-168`，值不展开） |
| 种子/任务/批次 | `GET-BATCH-ID`、`ACQ-TASK-COMMAND`、`ACQ-WORK-NOTICE`… | `oauth` | |
| Doris / Kafka 数据搬运 | `SUBMIT-DORIS-2-KAFKA`、`QUERY-TOPIC-STATUS`、`DELETE-TOPIC`… | `oauth` | |
| 打码服务 | `CAPTCHA`（`:172-177`） | `oauth` | 全表少数 `log_flag: True` 的 tag，会在 `network.py:298-299` 打印耗时与结果 |
| EIP 代理资源 | `SELECT-EIP-*`、`SWITCH-EIP-*`、`CLEAR-EIP-PROXY`… | `oauth` | 与 `depends/utils/eip.py` 配套 |

维护含义：

1. 这张表就是**外部依赖清单**。新增平台接口只改这里 + 调用 `network.ac_platform(tag=...)`，不需要改传输层。
2. `auth` 缺省值是 `'oauth'`（`network.py:233` `config.get('auth', 'oauth')`），所以漏写 `auth` 的 tag 会被当作 OAuth —— 对不需要鉴权的接口会白跑一次取 token。
3. `AUTH` 的 `body` 与 `headers` 直接在源码里，属于**凭证装配点**：值由占位符注入，不要在本文件里硬编码真实值，也不要把注入后的内容写进日志（`network.py:298-299` 的 `log_flag` 只对显式开启的 tag 打印，`AUTH` 是 `False`，这是有意的）。

---

## 9.4 `depends/libs/network.py`：唯一的出站通道

307 行。`packages/`、`libs/resource.py`、`libs/factory.py`、`utils/eip.py` 全部经由 `ac_platform` 出站；`AUTH` token 的获取也复用同一个函数（自调用）。

### 9.4.1 超时阶梯

```python
# network.py:22-30
_AC_PLATFORM_HTTP_TIMEOUT_STEPS = (30, 120, 300)
_AC_PLATFORM_HTTP_TIMEOUT_CAP = 300

def _ac_platform_http_timeout_for_attempt(attempt_index: int) -> int:
    if attempt_index < len(_AC_PLATFORM_HTTP_TIMEOUT_STEPS):
        return _AC_PLATFORM_HTTP_TIMEOUT_STEPS[attempt_index]
    return _AC_PLATFORM_HTTP_TIMEOUT_CAP
```

第 1 次 30s、第 2 次 120s、第 3 次起 300s。设计意图（见 `:198-199` docstring）是「首跳快失败、后续容忍慢查询」。副作用见 `:243-244`：

```python
# 按重试次序设置递增 timeout（封顶 5 分钟），忽略 options 中的 timeout
op.pop("timeout", None)
```

**调用方传入的 `timeout` 被显式丢弃**。因此 `depends/libs/queues.py:260` 里 `sockets.report(..., timeout=120)` 的 120s 与本层无关（那是另一条链路），而任何 `ac_platform(..., timeout=5)` 的期望都会落空——这是一个静默的语义变更点，排障时「为什么这个请求挂了 5 分钟」先查这里。

### 9.4.2 响应格式化器（把 HTTP 变成业务结构）

| 函数 | 行号 | 断言 | 返回 |
|---|---|---|---|
| `fmt_res_for_captcha` | `:40-50` | `code == 200` | `result` |
| `fmt_res_for_captcha_by_for_result` | `:53-61` | 不断言 | `result` |
| `fmt_res_for_resource` | `:64-74` | `success` 且 `result.MCTX.code == 0` | `result.MCTX` |
| `fmt_res_for_db_platform(passcode=(0,))` | `:77-83` | `code in passcode` | 整个 json |
| `fmt_res_extract_for_db_platform(passcode, result_key)` | `:86-92` | 同上 | `JsonExtractor.extract(...)` |
| `fmt_res_for_auth` | `:95-105` | 必须含 `access_token` 与 `token_type` | 整个 json |

这些格式化器把「HTTP 200」与「业务成功」解耦成两层：`ac_platform` 只对 HTTP 层做 `assert res.ok`（`:275`），业务码由格式化器断言；断言失败即 `AssertionError`，被 `:280-289` 当成可重试错误。**重要边界**：`fmt_res_for_resource` 返回的是 `MCTX`，所以 `factory._get_resource`（`factory.py:61`）与 `Resource.*`（`resource.py:81,148,169,193,218,243`）拿到的对象再取 `['result']['records']` / `['result']`——即「MCTX 里还嵌一层 result」。读代码时容易把两层 `result` 混淆。

### 请求认证与令牌生命周期

`network.py` 封装平台请求的认证。维护时检查缓存是否按环境隔离、令牌过期后是否刷新，以及异常日志中的敏感材料处理。
### 9.4.5 主函数 `ac_platform`：环境选择、重试、清理

```python
# network.py:186-303（关键片段）
assert any([tag, config]), "tag 与 config 至少存在任意一个"        # :209
is_qa = os.environ.get("$is_qa"); is_dev = os.environ.get("$is_dev")
if is_qa: api_key = "qa"
elif is_dev: api_key = "dev"
elif use_private: api_key = "intranet"
else: api_key = "extranet"                                        # :222-231
config = config or AC_PLATFORM_API_CONFIG[tag]
auth_type = config.get('auth', 'oauth')                           # :233
headers.setdefault("Content-Type", "application/json")            # :235
```

环境优先级：**`$is_qa` > `$is_dev` > `USE_PRIVATE` > 外网**。`get_api()`（`:211-220`）在 `config['api']` 是绝对 URL 时**直接使用该 URL**，绕过 `AC_PLATFORM_HOST`；否则拼接。这是有意的扩展点（联调指向临时地址），也是信任边界：任何能构造 `config` 入参的代码都可以把请求发到任意主机，并仍会附带 OAuth 头（`use_private` 决定用哪套 token）。

重试循环与清理路径：

```python
loop = itertools.count() if retry == -1 else range(retry)          # :259-262
for times in loop:
    op["timeout"] = _ac_platform_http_timeout_for_attempt(times)   # :265
    ...
    try:
        op["url"] = api
        res = requests.request(**op)
        assert res.ok, res.text
        return fmt_resp(res) if callable(fmt_resp) else res        # :272-276
    except (KeyboardInterrupt, SystemExit):
        raise                                                      # :277-278
    except AssertionError as e:
        if auth_type == "oauth" and '"code":505' in str(e):
            logger.warning(...); op.update({"headers": with_auth(op["headers"], reset=True)})
            sleep_time = 1                                         # :280-285
        else:
            logger.error(...); sleep_time = min(30 * (times + 1), 600)   # :286-289
    except Exception as e:
        logger.error(...); sleep_time = min(5 * (times + 1), 300)        # :291-295
    finally:
        end_ts = int(time.time() * 1000)
        config.get('log_flag', False) and logger.debug(f'{tag} api 耗时 {end_ts - start_ts} s, ...')
        retry not in [0, 1] and sleep_time and time.sleep(sleep_time)    # :296-300
else:
    raise RuntimeError(f'[{tag}] 请求到了最大重试次数, API: {op["url"]}, 重试次数: {retry}')  # :302-303
```

逐条边界：

1. **递增退避**：业务失败（HTTP 非 2xx 或格式化器断言失败）按 `30*(n+1)` 秒、上限 600s；连接/超时类异常按 `5*(n+1)`、上限 300s。差别在于「服务端明确说不」比「网络抖动」惩罚更重——这是有意的限流保护。
2. **505 特判**：仅当 `auth_type == 'oauth'` 且异常文本里出现 `'"code":505'`（`:282`）才刷新 token。**这是对响应文本做子串匹配**，不是解析结构——响应体里若把 `"code":505` 放在别的字段（或被格式化器的 `res.text` 拼接进来），也会命中。505 语义 = token 失效。
3. **`finally` 里 `retry not in [0, 1]`**：`retry=0/1` 时不退避。`retry=1` 是内部取 token 用的快速路径；但 `retry=0` 有更严重的问题：
4. **`retry=0` 会抛 `KeyError` 而不是 `RuntimeError`**：`range(0)` 一次都不迭代，`for...else` 直接执行 `:303`，而 `op["url"]` 只在循环体内被赋值（`:273`），此时不存在 → `KeyError: 'url'`。调用方若靠捕获 `RuntimeError` 做降级（如 `with_auth:176`），会漏掉这个分支。（待测假设：是否有生产代码传入 `retry=0`；静态检索未发现显式 `retry=0`。）
5. **`retry=-1` 无上限**：`itertools.count()` 永久重试，退避封顶后就是「每 10 分钟一次、永不放弃」。对 `RESOURCE` 这类同步阻塞调用，意味着**线程会被长期占住**；若该线程是调度主线程，任务表现为「不结束也不报错」。
6. **`KeyboardInterrupt/SystemExit` 直通**（`:277-278`）：优雅退出不会被吞。但 `finally` 仍会执行日志与 sleep 判定（`sleep_time` 此时为 0，故不 sleep），没有资源需要清理（`curl_cffi.requests.request` 每次自建连接）。
7. **没有连接池复用**：`requests.request(**op)` 是模块级便捷函数（`:274`），每次调用创建/销毁会话。高频 tag（`CAPTCHA`、`RESOURCE`）在重试阶梯下会放大握手次数。
8. **`op` 复用导致状态泄漏**：`op` 在整个循环共享，`op["headers"]` 会被 505 分支替换（`:284`）。因此**同一次调用的后续重试会带新 token**（正确），但也意味着 `headers` 被就地改写——传入的 `options['headers']` dict 会被改写（`options.setdefault('headers', {})`，`:234`），调用方若复用自己的 headers 字典，会看到 `Authorization` 被注入。

---

## 9.5 `depends/libs/factory.py`：把「资源名」变成可用客户端

452 行，模块末 `factory = Factory()`（`:452`）是全包共享的**单例**（不是单例模式，而是模块级实例；`from depends.libs.factory import factory` 在 20+ 文件出现）。

### 9.5.1 资源类型映射与统一查询

```python
# factory.py:40-61
resource_map = {
    "kafka": 1673599548226392066,
    "elasticsearch": 1673599805715582977,
    "redis": 1664451016568279041,
    "mongo": 1752242229341523970,
    "第三方服务": 1752256385352404994,
}
body = {"MTYPE": "Q_RESOURCE_ENTITY_LIST", "REPLY": "1",
        "MCTX": {"resourceId": resource_map[tag], "pageSize": page_size, "pageNo": page_num,
                 "superJsonQueryParams": json_query_params, "superQueryParams": query_params,
                 "superQueryMatchType": match_type}}
return network.ac_platform('RESOURCE', body, fmt_resp=network.fmt_res_for_resource)
```

`_get_resource` 是**所有 `get_*` 的唯一取数入口**：按 `resourceTag` 精确匹配（`{"rule": "eq", "type": "string", "val": alias.lower(), "field": "resourceTag"}`），默认 `page_size=1` 只取第一条。`tag` 不在 `resource_map` 里会 `KeyError`（`:53`），没有兜底——这是硬约束：新增资源类别必须同时改这张表和平台侧资源类型 id。

### 9.5.2 队列构造：`get_task_queue`

```python
# factory.py:71-87
@functools.lru_cache(maxsize=None)
def get_task_queue(self, alias: str, **kwargs):
    if not alias:
        return lego.LocalQueue()
    redis_db = self.get_redis_db(alias)
    queue_cls = lego.universal.load_object(kwargs.pop('queue_cls', 'lego.libs.models.queues.RedisQueue'))
    from_redis = getattr(queue_cls, 'from_redis')
    return from_redis(redis_db, **kwargs)
```

调用方：`depends/templates/v1.py:99-109`。

```python
# v1.py:99-111
if group_config := kwargs.get('group_config'):
    self.TASK_QUEUE_KWARGS.update({
        "queue_cls": "depends.libs.queues.SeedsQueueGroup",
        "group_config": group_config
    })
self.task_queue: TaskQueue = self.from_settings("task_queue") or self.factory.get_task_queue(
    self.TASK_QUEUE_ALIAS, **self.TASK_QUEUE_KWARGS)
super().__init__(**kwargs)
self.task_queue.spider = self
```

数据流（种子分组场景）：

```
spider(kwargs.group_config=str)
  → TASK_QUEUE_KWARGS 代入 queue_cls + group_config        (v1.py:100-105)
  → factory.get_task_queue(alias, queue_cls=..., group_config=...)
      → get_redis_db(alias)                                (factory.py:83)
          → _get_resource('redis', tag=alias)              (factory.py:111-114)
              → network.ac_platform('RESOURCE', body, sign) (factory.py:61)
      → load_object('depends.libs.queues.SeedsQueueGroup') (factory.py:84)
      → SeedsQueueGroup.from_redis(redis_db, group_config=...)
          → 从 connection_pool.connection_kwargs 还原 host/port/db/username (lego queues.py:1865-1875)
          → SeedsQueueGroup(**params) → init_queue(json.loads(group_config)) (queues.py:298-303)
  → task_queue.spider = spider                              (v1.py:111)
```

三个必须知道的语义：

1. **`lru_cache(maxsize=None)` → 无界缓存 + 强引用**。`self`（全局 `factory`）加上 `alias`、`kwargs` 一起进键。要求**所有 kwargs 值可哈希**：传 `dict`（例如某个 spider 想通过 `TASK_QUEUE_KWARGS` 传嵌套配置）会直接 `TypeError: unhashable type`。v1 只传字符串，所以当前安全。
2. **同一进程内相同参数的队列是同一对象**。多 spider 同进程（`run_all` 场景）会共享队列实例与 Redis 连接；不同进程间靠 `TaskQueue` 元类的 `singleton` 键（`lego/utils/universal.py:801-820`，键含 `cls/args/kwargs` 的 JSON）再次去重。
3. **`kwargs.pop('queue_cls')`** 在 `lru_cache` 内部执行，只影响本次调用的局部副本；`group_config` 被透传给 `from_redis`，随后在 `SeedsQueueGroup.__init__` 被 `pop`（`queues.py:290`），不会漏进 `Redis(...)` 构造。

### 9.5.3 Redis / Mongo 的取数与**静默回退**

```python
# factory.py:111-139（Redis 节选）
res = self._get_resource("redis", query_params=[... resourceTag == alias ...])
if res['result']['records']:
    record = res['result']['records'][0]
    extra_field = record["extraField"]
    config = {
        "host": extra_field['private_ip'] if use_private else extra_field['public_ip'],
        "port": int(extra_field["port"]),
        "password": extra_field["password"],
    }
    if 'username' in extra_field:
        config["username"] = extra_field["username"]
    else:
        config["username"] = username
else:
    config = {"username": username}
return lego.db.Redis(**{"host": host, "port": port, "database": database,
                        "password": password, "username": username, **config, **kwargs})
```

- 内/外网切换靠 `extra_field['private_ip']` vs `['public_ip']`，判据是 `use_private`（默认 `settings.USE_PRIVATE`，见 9.3.1）。
- **失败路径危险**：`records` 为空时 `config = {"username": username}`，最终连的是**默认 `127.0.0.1:6379`**（`:93-95`）。也就是说「资源别名写错/资源被删」不会被报成「资源不存在」，而是变成「连本地 Redis」。若本地恰有 Redis，会出现**悄悄写错库**；若没有，报的是连接拒绝，误导排障方向。`Mongo` 同构（`:168-205`，默认 `127.0.0.1:27017/admin`）。
- `username` 优先级：`extra_field['username']` 覆盖函数入参；`host/port/password/database` 则由 `config` 覆盖，故平台值是权威。
- `@functools.lru_cache(maxsize=None)`（`:89`）：**资源变更（改密码、换 IP）在进程生命周期内不会被感知**，必须重启。这是运维上「改了平台资源但任务仍连旧地址」的原因。

### 9.5.4 Kafka / ES / 云厂商 / 通知客户端

| 方法 | 行号 | 关键默认 | 备注 |
|---|---|---|---|
| `get_kafka_producer` | `:207-238` | `alias` 缺省按内外网推成「内网/外网」；`acks=1`、`compression.type=lz4`、`retries=10`、`queue.buffering.max.ms=0`、`message.max.bytes=10485880` | `acks=1` 意味着 leader 写入即返回，不保证 ISR 复制；`max.ms=0` 关闭了批量攒批，吞吐换延迟 |
| `get_kafka_consumer` | `:240-268` | `auto.offset.reset=earliest`、`isolation.level=read_committed`、`enable.auto.commit=false` | **未缓存**（无 `lru_cache`）：每调用新建消费者。`earliest` + 手动提交 = 新 group 会重放历史 |
| `get_elasticsearch` | `:270-289` | `hosts=extra_field['host']`、`http_auth=(user, pass)` | |
| `get_tencent_client` | `:291-309` | alias 缺省「腾讯云广州」，走「第三方服务」资源 | 取 `access_key_id/secret/region_id` |
| `get_cos` | `:311-329` | 同上 | |
| `get_slack` / `get_wechat` | `:331-337` | 直接 new，不查资源 | |
| `get_sms` / `get_phone` | `:339-388` | `product=11000000300006`、固定 `template_id`、`sign_name`、`retry=3` | 模板与产品号**硬编码**，换供应商要改代码 |

`property` 短接（`:24-29`）：`factory.default_kafka`、`default_elasticsearch`、`factory.cos`、`factory.wechat`、`factory.slack`。`v1.py:86-87` 在 `__init__` 就取 ES 与 Kafka，因此**任何 spider 启动都会触发至少两次资源查询**（外加 Redis、Mongo 视使用而定），这也是启动变慢的固定成本。

### 9.5.5 `get_seeds_info`：把队列状态翻译成「还差多少种子」

```python
# factory.py:390-441（节选）
task_queue = self.get_task_queue(**task_queue_kwargs) if (task_queue_kwargs := kwargs.get('task_queue_kwargs')) else kwargs.get('task_queue')
for queue_name in lego.universal.iterable(queue_names):
    seeds_count += task_queue.size(queue_name)
    if record := (task_queue.get_record(queue_name) or task_queue.get_record(queue_name, exprs='history')):
        if history_list := record.get('history_list'):
            for history in history_list:
                history = json.loads(history)
                for h in history.values():
                    queue_total += int(h.get('export_count', 0))
        elif history := record.get('history'):
            for h in history.values():
                queue_total += int(h.get('export_count', 0))
        if queue_total <= 0:                      # :416-418
            queue_total = int(record.get('total', 0) or record.get('current_total', 0) or 0)
        total_seeds += queue_total
        success_seeds += int(record['success'])
        if output := record.get('output'):
            if not isinstance(output, str):
                continue
            if repetition := re.findall(r'总量: (\d+)/(\d+);', output):
                repetition_seeds += int(repetition[0][1]) - int(repetition[0][0])
need_scrapy_seeds = total_seeds - repetition_seeds - success_seeds + seeds_count   # :427
return {"queue_seeds_count": ..., "total_seeds": ..., "success_seeds": ..., "need_scrapy_seeds": max(need_scrapy_seeds, 0)}
```

- 依赖 `SeedsQueueGroup.get_record` 注入的 `history_list`（`queues.py:416-421`），这是两个文件的隐式契约：谁改了 `history_list` 的结构，必须同步这里。
- `history_list` 里每个元素是 **JSON 字符串**，逐层 `json.loads` 后遍历 `history.values()` 累加 `export_count`——`history` 的形状是 `{batch: {...}}`（`lego` 侧 `backup_record` 写入，见 `lego/libs/models/queues.py` `backup_record` 段）。
- `repetition_seeds` 来自对 `output` 文本做正则 `总量: (\d+)/(\d+);`（`:425`）。这是**解析人类可读字符串**，格式一变统计就静默归零。`output` 非 `str` 时 `continue`（`:423-424`）会跳过后续统计（实际已无后续）。
- 整个函数被 `try/except Exception` 包住（`:391,434-441`），异常时返回**全 0 + `error` 字符串**。上游若只读 `need_scrapy_seeds`，会得到「不需要补种」的错误结论——这是「监控显示无事但任务空转」的典型诱因。

### 9.5.6 其余

- `default_kafka` 等属性缓存的是**客户端对象**，`confluent_kafka.Producer` 不是线程安全的；多线程共用同一 producer 时需自行加锁（源码未加）。
- `get_requirements_info`（`:443-449`）返回 `{'lego': read_lego_version(), 'depends': read_depends_version()}`，是**唯一**同时暴露两个包版本的口子，适合接进启动日志。
- `get_batch_id`（`:63-69`）用 `getattr(batch_id.batch_id, alias)` 动态派发到 `lego.utils.period.batch_id` 的方法；`kwargs.get("shift")` 等三行是**无副作用的占位**（`:65-67`），不做校验，拼错参数名不会报错。
- `get_bloom`（`:141-153`）把 `bloom_capacity/bloom_key/bloom_database` 透传给 `get_redis_db`，靠 `lego.db.Redis.bloom` 属性拿到布隆过滤器；因为 `get_redis_db` 带缓存，**同一 alias 不同 capacity 会命中同一个 Redis 对象**（缓存键含 kwargs 故不会串，但连接数会随组合增长）。

---

## 9.6 `depends/libs/resource.py`：资源实例的锁与用量上报

291 行。`Factory` 关心的是「资源 → 连接配置」，`Resource` 关心的是「资源下的**实体**（entity）→ 取用/上锁/上报」。二者共用同一个 `RESOURCE` tag（`settings.py:148-153`），差别只在 `MTYPE`。

### 9.6.1 构造与环境注入

```python
# resource.py:17-45（节选）
class Resource:
    extra_param: dict = {}
    resource_name: str = ""
    resource_type: str = ""
    supplier_id: str = ""
    supplier_name: str = ""
    resource_extra_field: dict = {}
    supplier_extra_field: dict = {}
    sort: int                       # :25 只有注解，没有初值

    def __init__(self, resource_id: str = "", task_id: str = "", task_pid: str = "", **kwargs):
        self.resource_id = resource_id
        self.task_id = task_id or str(uuid.uuid4())
        self.task_pid = task_pid or str(uuid.uuid4())
        fingerprint = json.loads(os.environ.get('$fingerprint', '{}'))
        resource_kwargs = json.loads(os.environ.get('$resource_kwargs', '{}'))
        fingerprint.setdefault('task_id', self.task_id)
        fingerprint.setdefault('task_pid', self.task_pid)
        resource_kwargs[self.resource_id] = kwargs
        os.environ['$fingerprint'] = json.dumps(fingerprint)
        os.environ['$resource_kwargs'] = json.dumps(resource_kwargs)
        for k, v in kwargs.items():
            setattr(self, k, v)
```

要点与风险：

1. **构造即写环境变量**（`:42-43`）。`$resource_kwargs[resource_id] = kwargs` 把**整个资源 kwargs（含凭据类字段）**序列化进 `os.environ`。环境变量会被子进程继承（`subprocess`、`multiprocessing` 默认继承），也会出现在某些崩溃转储/`/proc/<pid>/environ` 里。从安全角度，这是本章最值得改的一处（见 O3）。此处不展开任何具体值。
2. `setdefault` 语义：**已有 `$fingerprint` 优先**。因此 `v1.py:122-129`（`set_sockets`）先写 `task_id/task_pid/schedule_id/task_start_time`，之后 `Resource` 不会覆盖；只有独立使用时才生成随机 `uuid4`。`task_pid` 是「父任务」标识，队列/上报/资源三方都用它做归属判定（见 `queues.py:76,84,96,109,122,136`）。
3. `**kwargs` 全部 `setattr` 到实例（`:44-45`），所以 `Resource(**resource_dict)` 直接把平台下发的字段变成属性；也与类属性同名覆盖。`sort: int`（`:25`）没有默认值，**取用 `resource.sort` 之前必须已被赋值**，否则 `AttributeError`。`templates/v5.py:31` 先 `sorted(resources, key=lambda x: int(x['sort']))` 再构造，规避了这个问题。
4. 类属性 `extra_param: dict = {}` 是**可变类属性**：若某处写 `Resource.extra_param['x']=...`，所有实例共享；实例级赋值（`setattr`）才会隔离。`depends/utils/eip.py:338` 通过 `resource=Resource(resource_id=..., supplier_name="EIP")` 造轻量实例，走的就是默认空 `extra_param`。

### 9.6.2 七个 API 调用面

| 方法 | 行号 | `MTYPE` | 返回 | 关键入参 |
|---|---|---|---|---|
| `resources()` | `:47-82` | `Q_RESOURCE_LIST` | `MCTX['result']` | `supplierId`（默认 `self.resource_id`）、分页、`superQuery*` |
| `get()` | `:84-149` | `Q_RESOURCE_ENTITY`（`resource_type=1`）或 `Q_RESOURCE_ENTITY_LIST`（`resource_type=0`） | `MCTX['result']` | `parentTaskId=task_pid`、`taskId`、`isLock`（字符串 `"0"/"1"`）、`lockDuration` |
| `add()` | `:151-169` | `Q_RESOURCE_ENTITY_ADD` | `MCTX` | `resourceTag`、`status`、`extraField` |
| `set_status()` | `:171-193` | `Q_RESOURCE_ENTITY_UPDATE_STATUS` | `MCTX` | `entityIds` 为空则直接 return |
| `lock()` | `:195-219` | `LOCK_RESOURCE_ENTITY` | `MCTX['result']` | `lockDuration` 默认 `28800`s（8h） |
| `release()` | `:221-244` | `UNLOCK_RESOURCE_ENTITY` | `MCTX['result']` | 顶层 `DELAY`（不参与签名，见 9.4.3） |
| `report()` | `:246-280` | 非平台：走 Kafka/ES（`put_log`） | `None` | `status` 1 成功 / 0 失败 |

边界细节：

- `get()` 的默认 `is_lock=True` 会**在查询时顺带上锁**（`:141-142`）：`"isLock": str(int(bool(is_lock)))`，`lockDuration` 默认 8 小时。也就是说默认 `r.get()` 是「原子取一个并锁 8 小时」，不是只读查询。这在多个 worker 并发取同一资源池时是正确性关键，但**忘了解锁 = 资源 8 小时不可用**。
- `resource_type` 只区分 `0` 与「非 0」（`:118`）：传 `2` 会走 `else` 分支，与 `1` 等价。参数语义比名字窄。
- `super_query_params` 的优先级链：显式入参 → `self.extra_param[...]` → `[]`（`:114-116`）。`templates/v5.py` 与 `utils/eip.py` 都靠 `extra_param` 传固定过滤条件，属推荐用法。
- `set_status` / `lock` / `release` 在 `entity_ids` 为空时**静默 return `None`**（`:180-181,204-205,229-230`），与其它路径的返回值类型不一致（`None` vs dict）。上游若 `res['result']` 会 `TypeError`。
- `report()`（`:246-280`）：

```python
if not path.startswith('es_'): path = 'es_' + path
msg = [{"parent_task_id": self.task_pid, "task_id": self.task_id, "resource_id": self.resource_id,
        "entity_id": eid, "success": int(status == 1), "fail": int(status == 0)}
       for eid in entity_ids if isinstance(eid, str) and eid.isdigit()]
kwargs = {'$TOPIC': path, 'default_fields': {'batch_id': str(datetime.date.today())}}
put_log(topic=path, msg=msg, mapping=True, **kwargs)
success = functools.partial(report, status=1)
failure = functools.partial(report, status=0)
```

  - **实体 id 必须是纯数字字符串**（`eid.isdigit()`）。平台下发的 id 常是 `int`，直接传 int 会被**静默过滤掉**，上报列表变成空 → `put_log` 里 `if not (msg and topic): return`（`packages/logs.py:40-41`）→ 完全无日志、无异常。这是「用量报表缺数据」的高频原因。
  - topic 同时以 `topic=` 与 `$TOPIC` 传入（`:270-277`），`depends/packages/storage.items2kafka` 两条路都收；属冗余但无害。
  - `batch_id` 默认取**当天日期**，不是任务批次——同一任务跨天会分裂成两个批次键。

---

## 9.7 `depends/libs/queues.py`：种子队列与队列组

669 行，本章主体。三层结构：

```
RedisQueue (lego)                     单 Redis 上的多命名队列
  └── SeedsQueue                      一个「子队列」= 一个爬取批次(分组)
        └── (组合) SeedsQueueGroup    多个子队列的逻辑聚合，对外仍是一个 TaskQueue
```

### 9.7.1 `SeedsQueue`：单子队列

```python
# queues.py:25-45
class SeedsQueue(RedisQueue):
    _is_empty_cache_manager = CacheManager(expire_time=300)
    reported = False

    def __init__(self, queue_config: dict, **kwargs):
        super().__init__(**kwargs)
        self.queue_name = queue_config.get('queue_name')
        self.queue_id = queue_config.get('queue_id')
        self.init_config = queue_config.get('init_config', {})
        self.is_make_up = queue_config.get('is_make_up', False)
        self.active_flag = queue_config.get('active', True)
        self.active_msg = queue_config.get('active_msg', "")
        self.task_id = queue_config.get('task_id', uuid4().hex)
        self.task_pid = get_env_fingerprint_value('task_pid', "")
        self.master = False
        self.config = queue_config.copy()
        self._state_lock = threading.RLock()
        self.set_active(self.active_flag, msg=self.active_msg)
        self.spider: AirSpider = kwargs.get('spider')
```

配置字段全部来自 `group_config`（JSON 字符串 → dict 列表，`queues.py:298-301`）里的单个元素：

| 字段 | 默认 | 作用 |
|---|---|---|
| `queue_name` | `None` | Redis key 前缀；为 `None` 会直接把 `None` 传给 `name2key` 而报错 |
| `queue_id` | `None` | 业务侧分组标识，`$queue_id` 路由与 `find()` 都靠它 |
| `init_config` | `{}` | 交给初始化流程（`make_seeds` 消费） |
| `is_make_up` | `False` | 是否补爬队列，影响 `is_make_finished` 的参与资格（`:369-375`） |
| `active` | `True` | 是否参与消费；`False` 时 `get` 直接返回 `None`、`is_empty` 恒 `True` |
| `active_msg` | `""` | 停用原因，随 history 上报 |
| `task_id` | `uuid4().hex` | 分组级任务 id |
| `task_pid`（推断） | `$fingerprint.task_pid` | 归属父任务；用于 `cycle_info` 校验（`:96`） |

注意 **类属性 `reported = False`**（`:27`）与实例赋值混用：`report_platform` 写的是实例属性（`:250`），所以互不影响；但 `_get_reported`（`:58-61`）读的是 `self.reported`，在从未上报过的实例上会读到类属性 `False`，语义一致。真正的坑是 `_is_empty_cache_manager`：**类级共享**（`CacheManager(expire_time=300)`，300s 过期），所有实例共用一个字典，键是 `queue_id`（`:166,179,192,196`）。若两个分组配置了相同的 `queue_id`，空判定缓存会互相污染。

**状态读写（`set_active` / 周期标记）**

```python
# queues.py:63-76
def set_active(self, flag, msg='', task_id=None):
    with self._state_lock:
        if msg: self.active_msg = msg
        if task_id: self.task_id = task_id
        if flag: self.reported = False          # 重新激活 → 允许再次上报
        self.active_flag = flag
        master = self.master
    if master:
        self.update_history(stop_time=None if flag else str(Arrow.now()), seed_task_id=task_id)
```

- **锁纪律**：所有共享状态读写都过 `_state_lock`（RLock，`:42`）；Redis 操作一律**在锁外**执行（`:73-76` 的注释明说「避免持有锁时进行 Redis 操作」）。这是本文件最好的一处设计，改动时请保持。
- `master` 为假时**不写 history**：构造期 `set_active` 因此是空操作（`master=False`，`:39`），不会在拿到控制权前污染 record——`:74-75` 的注释就是在解释这个顺序依赖。
- `flag=True` 时把 `reported` 复位（`:69-70`），这是「重新激活的分组允许再报一次 finish」的开关。
- `update_history`（`:129-138`）先看 `record` 再看 `history`，找到一个就 `record.update(**kwargs)` 回写。两个 key 都不存在 → `for...else: return`，**静默丢弃**本次更新。

`cycle_info`（实时清洗场景）：

```python
# queues.py:78-127
def set_is_last_cycle(self, is_last_cycle=True):
    ... self.set_record(self.queue_name, record={"is_last_cycle": 1/0, "task_pid": self.task_pid,
                                                 "update_time": str(Arrow.now())}, exprs='cycle_info')
def get_is_last_cycle(self):
    ...
    if self.task_pid and str(task_pid) != str(self.task_pid): return False   # :96-97
    return cycle_info.get("is_last_cycle") == 1
```

- 同样是「仅 master 可写」（`:80-81`），读侧无限制。
- **`task_pid` 不匹配则返回 `False`**（`:96-97`）：他机写入的 cycle 标记对本进程不可见，避免串任务。`self.task_pid` 为空时只 `warning` 并继续（`:92-93`），此时**任何**标记都会被采纳——环境变量缺失会让隔离失效。
- `set_is_cycle_finished` / `get_is_cycle_finished`（`:103-127`）复用同一 key，额外写 `is_finished`，且 `set_is_cycle_finished` **强制 `is_last_cycle=1`**（`:108`）——完成必然意味着已是最后一批，这个隐式耦合值得注意。

**四个钩子装饰器**

```python
# queues.py:140-199
def _when_is_master(self, func):
    def inner(name, *args, **kwargs):
        res = func(name, *args, **kwargs)
        with self._state_lock:
            self.master = res == 1
            if self.spider is not None:
                self.spider.make_seeds_started = True
        return res
    return inner

def _when_put(self, func):
    def inner(name, *values, **kwargs):
        res = super_when_put(func)(name, *values, **kwargs)
        values and self._is_empty_cache_manager.pop(self.queue_id, None)
        return res
    super_when_put = super()._when_put
    return inner

def _when_get(self, func):
    def inner(*args, **kwargs):
        with self._state_lock: active_flag = self.active_flag
        if not active_flag: return None
        res = super_when_get(func)(*args, **kwargs)
        not res and self._is_empty_cache_manager.pop(self.queue_id, None)
        return res
    super_when_get = super()._when_get
    return inner

def _when_is_empty(self, func):
    def inner(*args, **kwargs):
        with self._state_lock: active_flag = self.active_flag
        if not active_flag: return True
        use_cache = kwargs.pop('use_cache', False)
        if use_cache and (cache := self._is_empty_cache_manager[self.queue_id]).value is not None:
            return cache.value
        use_cache and kwargs.update(check_lock=False)
        res = func(*args, **kwargs)
        self._is_empty_cache_manager[self.queue_id] = res
        return res
    return inner
```

这些方法是 lego 元类约定的「包装器」，**不是普通装饰器**：`TaskQueue` 的元类在实例化时扫描 `dir(instance)` 里所有 `_when_*`，把同名原方法替换掉（`lego/utils/universal.py:826-843`，`wrapper_attrs='default'`）。所以：

- `SeedsQueue.get` 实际是 `_when_get(RedisQueue.get)`，`put`/`is_empty`/`is_master` 同理。
- `SeedsQueueGroup` **不继承 `SeedsQueue`**（`queues.py:286` `class SeedsQueueGroup(RedisQueue)`），所以它用的是基类 `_when_get/_when_put`（`lego/libs/models/queues.py:447,474`，只做 `Item` 转换），**没有** active_flag 门禁与空缓存。队列组层面的「停用」必须靠 `active_flag` 的子队列生效——这与 `SeedsQueueGroup.get` 的 `find(..., not_empty=True)` 协同完成。
- 语义收益：`put` 之后清空空缓存（避免「刚投完仍判空」）、`get` 取空后清缓存（避免「已空仍判非空」）、`is_empty(use_cache=True)` 命中 300s 缓存且把 `check_lock` 关掉（省一次锁存在性检查）。`use_cache` 只影响「读」，**写缓存无条件执行**（`:196`）。
- 风险：缓存是**进程内 + 类共享**，跨 worker 不可见。A 机器投了种子，B 机器的 300s 内 `is_empty(use_cache=True)` 可能仍返回 `True`。`SeedsQueueGroup.find(not_empty=True)`（`:322-325`）就是用 `use_cache=True` 判空——极端情况下会「认为所有子队列都空」而取不到种子。依赖方（`v1.py` 的调度循环）需要能容忍这种抖动。

**完成判定与上报**

```python
# queues.py:201-224
def finished_reportable(self, name):
    is_finished = not self._redis.exists(
        self.name2key(name, 'lock'), self.name2key(name, 'make_up_lock'),
        self.name2key(name, 'record'), self.name2key(name, 'current'),
        self.name2key(name, 'temp'), self.name2key(name, 'failure')
    ) and self._redis.exists(self.name2key(name, 'history'))
    return is_finished
```

六个 key 全不存在 + `history` 存在 = 可上报完成。注意它比基类 `is_make_finished`（`lego/libs/models/queues.py:981-990`，只看 `lock/make_up_lock/record`）**更严格**：多了 `current/temp/failure`。二者的判定差异会导致「生产者认为完成、上报认为未完成」，比对时要看清调的是哪一个。

```python
# queues.py:226-280
def report_platform(self, state, msg, sockets=None, daemon=True):
    with self._state_lock:
        if self.reported: 
            logger.debug(f'{self.queue_id}已上报过，跳过本次上报'); return
        self.reported = True          # :250 先标记，后上报
    def report():
        try:
            if sockets:
                sockets.report({"state": state, "result": msg}, MTYPE='T_SEED_REPORT', timeout=120)
            else:
                logger.warning(f'{self.queue_id}上报失败：sockets参数为空')
        except Exception as e:
            logger.error(f'{self.queue_id}上报{state}状态失败: {str(e)}', exc_info=True)
    threading.Thread(target=report, name=f'{self.queue_id}-report-{state}', daemon=daemon).start()
```

- **先标记后上报**（`:248-250`，注释 `:248-249` 明说即使失败也不重试）：这是「宁可丢一次上报，不要重复上报」的取舍。若平台侧重试语义敏感，需要在这里加失败回滚。
- 后台 **daemon 线程**：主进程退出会直接杀掉正在进行的上报（`:275-280`）。`depends/templates/v1.py` 的 `after_close` 阶段若依赖上报完成，需要外部 `join` 或改成非 daemon。
- `sockets` 为空只 `warning`，不抛错（`:263-264`）。

### 9.7.2 `SeedsQueueGroup`：多子队列的聚合层

```python
# queues.py:286-303
class SeedsQueueGroup(RedisQueue):
    queue_list: List[SeedsQueue]

    def __init__(self, **kwargs):
        group_config = kwargs.pop('group_config')
        super().__init__(**kwargs)
        self.init_queue(group_config, **kwargs)
        task_id = JsonExtractor.extract(os.environ.get('$fingerprint', "{}"), 'task_id', default=str(os.getpid()))
        self.report_id = f"status:{task_id}"
        self.spider: AirSpider = kwargs.get('spider')
        self._warned_invalid_worker_addr = set()

    def init_queue(self, group_config, **kwargs):
        group_config = json.loads(group_config)
        group_config = sorted(group_config, key=lambda x: x.get('queue_index', 100))
        self.queue_list = [SeedsQueue(queue_config, **kwargs) for queue_config in group_config]
        if not self.queue_list:
            raise ValueError(f'队列组未包含正确实例')
```

- `group_config` **必传**（`pop` 无默认值 → 缺参数直接 `KeyError`），类型是 **JSON 字符串**，不是 list（`json.loads` 在 `:299`）。
- 排序键 `queue_index`，缺省 `100`（`:300`）——决定 `find(force=False)` 的默认首选与遍历顺序，不是优先级队列。
- 空列表 → `ValueError`（`:302-303`）；但**单元素**是允许的。
- `report_id = f"status:{task_id}"`（`:294`）覆盖了 `RedisQueue.__init__` 里基于 `task_id` 的同义构造（`lego queues.py:850` 附近），但 `task_id` 来源不同：这里优先取 `$fingerprint.task_id`，退化到 `os.getpid()`。
- 每个子队列**各自** `super().__init__(**kwargs)` → 各自 new 一个 `lego.db.Redis`（`RedisQueue.__init__` 会按 host/port/db 建连接，并 `atexit.register(self.release_locks)`）。N 个子队列 = N+1 个连接对象 + N+1 个 atexit 回调。**这是本文件的固定资源成本**，`queue_list` 很长时值得注意（见 O5）。

**active / 周期设置的批量入口**（`:305-315`）：`set_queue_active(*queue_ids, flag, msg, task_id)`、`set_is_last_cycle(*queue_ids, ...)` 都走 `self.find(queue_id)`，**找不到就静默跳过**（`if q := self.find(...)`），没有任何 warning。传错 id 表现为「设置没生效也不报错」。

**`find`：一个容易踩的查找语义**

```python
# queues.py:317-327
def find(self, queue_id=None, not_empty=False, force=True) -> Optional[SeedsQueue]:
    if queue_id:
        for q in self.queue_list:
            if q.queue_id == queue_id: return q
    if not_empty:
        for q in self.queue_list:
            if not q.is_empty(q.queue_name, use_cache=True): return q
    if not force:
        return self.queue_list[0]
```

组合语义表：

| 入参 | 结果 |
|---|---|
| `queue_id` 命中 | 该子队列 |
| `queue_id` 未命中 + `not_empty=True` | **回退到「第一个非空子队列」**（不是 None） |
| `queue_id` 未命中 + `force=True` | **返回 `None`** |
| `queue_id=None` + `force=False` | 固定返回 `queue_list[0]` |
| `queue_id` 为 `0`/`""` | 视为未传（truthiness 判定） |

「未命中的 id 悄悄变成别的队列」是 `get`/`put` 里最隐蔽的行为（`:468-478`、`:488-515`），也是 `queue_id=0` 这类合法但 falsy 的 id 会失效的根因。

**主从与完成判定**

```python
# queues.py:345-375
def is_master(self, name, threshold=0, **kwargs):
    if self.spider is not None: self.spider.make_seeds_started = True
    return 1                                  # :358-360

def is_make_finished(self, name, **kwargs) -> int:
    for q in self.queue_list:
        if not q.is_make_up:
            if not q._get_active_flag(): continue
        if not q.is_make_finished(q.queue_name, **kwargs): return False
    return True
```

- **队列组永为主**：不加远端锁、不判种子数量（`:355` 注释解释了「主任务队列不加锁」）。抢占权下放到子队列或由外部（`queue_manager`）协调。副作用是 `spider.make_seeds_started` 在每次 `is_master` 调用时被置 `True`（`:358-359`），`depends/packages/reporting.py` 依赖这个标志判断「是否已开始投放」。
- `is_make_finished` 的参与规则（`:369-372`）：**非补爬队列**必须 `active` 才参与；**补爬队列（`is_make_up=True`）无论 active 与否都参与**。也就是停用的补爬队列仍可能让整组永远「未完成」——若其 `history` 从未写入，`is_make_finished` 恒 `False`。这是「任务不结束」的候选原因之一（待测假设：需验证停用补爬队列是否会写 history）。

**记录聚合：`set_record` / `get_record`**

```python
# queues.py:377-422
def set_record(self, name, record: dict, qtypes=None, exprs='record'):
    total = success = 0; start = ""
    for q in self.queue_list:
        for k in ['record', 'history']:
            if _record := self.get_record(q.queue_name, exprs=k):
                total += _record.get("total", 0)
                success += _record.get("success", 0)
                if not start: start = _record.get("start", "")
                elif record.get("start"): start = min(start, record.get("start"))   # :397-398
                break
    record.update({"start": start, "total": total, "success": success})
    return super().set_record(name, record, qtypes, exprs)

def get_record(self, name, qtypes=None, exprs='record'):
    record = super().get_record(name, qtypes, exprs)
    if not record: return {}
    record['history_list'] = []
    for q in self.queue_list:
        q_record = q.get_record(q.queue_name, qtypes, 'record') or q.get_record(q.queue_name, qtypes, 'history') or {}
        record['history_list'].append(json.dumps(q_record.get('history', {})))
    return record
```

- `set_record` **先做一次全量聚合再写**：每次调用都对 N 个子队列做 2N 次 Redis 读（`record`/`history`），是 O(N) 的放大。高频调用路径（`put` 每次都调，`:514`）在 N 大时会明显拖慢（见 O4）。
- `:397-398` 的 `min(start, record.get("start"))` 用的是**入参 `record`**（组级记录），不是刚读到的 `_record`；语义应为「取各子队列 start 的最小值」。当前实现在子队列 start 之间**不会取最小**，只在「组 record 的 start」与「首个有值子队列的 start」之间取最小。属疑似缺陷，但影响有限（start 只用于展示/统计）。
- `get_record` 返回值多了 `history_list`：**每个元素是 JSON 字符串**，内容是子队列的 `history` 字段（可能为空 dict）。`factory.get_seeds_info`（`factory.py:406-413`）依赖此结构，且对空 dict `json.loads` 后 `.values()` 为空 → 统计为 0。

**读写路由：`get` / `put` / `replace` / `remove`**

```python
# queues.py:468-478
def get(self, name, **kwargs):
    queue_id = kwargs.pop('queue_id', None)
    q = self.find(queue_id, not_empty=True)
    return (q and q.get(q.queue_name, **kwargs)) or None
```

- 只取**一个**子队列的种子，且优先「非空」探测 → 天然做轮转偏置：先非空的总是那几个，负载不均。`find` 里用的是带缓存的 `is_empty`（300s），会加剧偏置。
- `put`（`:488-515`）路由优先级：显式 `queue_id` → 种子内的 `$queue_id`（字符串走 `json_or_eval`，dict 直接取键）→ `find(None, force=False)` 即**永远第一个子队列**。解析失败 `logger.error` 后返回 `None`（`:504-506`）。
- 写完立刻 `self.set_record(name, {"current_total": len(values), "current_success": v})`（`:514`）→ 触发上面那次 O(N) 聚合；且 `current_total/current_success` 是「本批」语义（`lego` 侧 `cannot_directly_setting_fields`，`lego queues.py:259-264`）。
- `replace`（`:517-533`）与 `remove`（`:535-563`）语义不同：先用 `find(queue_id)`（**不要求非空**），命中则只操作该子队列；`queue_id` 缺失/未命中时**广播到所有子队列**并累加返回。`replace` 的 id 来源是 `single(old)`（`lego.utils.universal.single`，取单个元素），若 `old` 是列表则可能取错。
- `get_statistics_id`（`:480-486`）：有 `$queue_id` 时**委托给子队列**，否则返回组自身 id。这与统计上报的键空间有关。

**批量操作与状态**

| 方法 | 行号 | 语义 |
|---|---|---|
| `clear` | `:565-567` | 对每个子队列 `clear`，默认清 `current/temp/lock/record/failure` |
| `size` | `:569-580` | 求和，默认 `current/temp/failure`（不含 `lock`） |
| `reverse` | `:582-595` | `find(None, not_empty=True)` 命中的子队列做 `reverse`，若存在 history 则补写 `current_none_time` |
| `smart_reverse` | `:597-613` | 同上，透传 `timeout/status` |
| `is_empty` | `:615-624` | `all(...)` 语义：**任一子队列非空即非空**；透传 `timeout/threshold` |
| `running` | `:661-662` | 子队列 `running` 求和（用于 `queue_manager` 的翻转判定） |
| `continue_` | `:329-343` | 自实现：只要存活子队列的 `size` 之和 `>= maxsize` 就 `sleep(interval)` 循环；注意基类 `continue_` 用 `self.size(name)`（`lego queues.py` 附近），组内重写以避免重复求和 |

`reverse`/`smart_reverse` 只在**单个**子队列上翻转，且 `is_history` 判定用 `q.key_exist(q.name2key(q.queue_name, 'history'))`（`:592`）——`RedisQueue.key_exist` 是 `keys(f'{name}*')` 前缀匹配（`lego queues.py:1893-1894`），并非精确存在性，前缀相似的队列名会误判。

**`report`：worker_addr 驱动的状态键续期**

```python
# queues.py:626-659
def _resolve_queue_from_worker_addr(self, addr_id):
    q = self.find(queue_id=addr_id)
    if q: return q
    addr_str = str(addr_id)
    for candidate in self.queue_list:
        if str(candidate.queue_id) == addr_str: return candidate
    return None

def report(self, name, item, **kwargs):
    super().report(name, item, **kwargs)
    if self.spider:
        addr = self.spider.dispatcher.get_worker_addr()
        if addr:
            addr_counts = Counter(addr)
            for k, v in addr_counts.items():
                q = self._resolve_queue_from_worker_addr(k)
                if q is None:
                    k_key = str(k)
                    if k_key not in self._warned_invalid_worker_addr:
                        self._warned_invalid_worker_addr.add(k_key)
                        logger.warning(f"[status键续期] worker_addr 无法匹配的 queue_id: {k}，已跳过（同 ID 仅告警一次）")
                    continue
                q.report(q.queue_name, v, **kwargs)
        else:
            for q in self.queue_list:
                if q._get_active_flag():
                    q_kwargs = kwargs if kwargs else {}
                    q_kwargs["qtypes"] = q.report_id
                    q.report(q.queue_name, item, **q_kwargs)
```

- 双分支：**有 worker_addr** → 按 `queue_id → 子队列` 精确续期（只给正在跑的队列续 `status` 键）；**无 worker_addr** → 给所有 `active` 子队列续期。
- `_resolve_queue_from_worker_addr` 先走 `find`（要求 `queue_id` truthy 且相等），再退化到字符串比较——专门修 `str/int` 类型不一致（docstring `:627`）。`queue_id=0` 在这里同样失效（`find` 内 truthiness）。
- 无法匹配的 id **只告警一次**（`_warned_invalid_worker_addr`，`:647-651`）：这是有意的告警去抖，但也意味着**首次告警之后的失败完全静默**。若某队列长期匹配不上，表现为「状态键 5s 后消失、队列被误判为停止」，而日志里只有一条历史 warning。
- `q_kwargs = kwargs if kwargs else {}` + `q_kwargs["qtypes"] = q.report_id`（`:657-658`）**原地修改**了调用方传入的 kwargs dict（当它非空时）。若同一 dict 被循环外的其他调用复用，会串 `qtypes`。
- `super().report(...)` 先执行（`:638`），写的是组级 `status:<ip>` 键（`RedisQueue.report` 的 `SETEX`，`lego queues.py:1883-1895`，默认 TTL 5s）。因此组级状态键和子队列状态键是**两套键**，排查「状态键在不在」要先确认看的是哪一套。

### 9.7.3 一个子队列/组的 Redis key 一览

由 `name2key(name, type)`（`lego/libs/models/queues.py:311-322`，`name` 已以 `:type` 结尾时原样返回）推导，`SeedsQueue` 会触碰：

| 后缀 | 写入者 | 读/清理者 |
|---|---|---|
| `current` / `temp` | `put`/`get`/`reverse` | `size`/`clear`/`finished_reportable` |
| `failure` | 失败投递 | `size`/`clear` |
| `lock` / `make_up_lock` | `acquire_lock` / 补爬 | `is_master`/`is_make_finished`/`finished_reportable` |
| `record` | `set_record`（含 `total/success/start/output/current_*`） | `get_record`/`update_history` |
| `history` | `backup_record`（`delete_record` 时触发） | `get_seeds_info`/`finished_reportable`/`reverse` |
| `cycle_info` | `set_is_last_cycle`/`set_is_cycle_finished` | `get_is_last_cycle`/`get_is_cycle_finished` |
| `startup_reverse_lock` | `queue_manager.startup_reverse_lock` | 同左（`finally` 释放） |
| `status:<ip>` / `status:<report_id>` | `report`（`SETEX`，默认 5s） | 平台/调度侧心跳 |

---

## 9.8 `depends/libs/queue_manager.py`：启动期的 temp→current 翻转

86 行，唯一职责是「启动时把上一轮残留的 `temp` 翻成 `current`，且全局只让一个实例做」。

```python
# queue_manager.py:13-37
class QueueManager:
    def __init__(self, spider):
        self.spider = spider

    def startup_reverse_lock(self, queue_name):
        lock_key = self.spider.task_queue.name2key(queue_name, 'startup_reverse_lock')
        lock_acquired = bool(self.spider.task_queue.acquire_lock(lock_key, timeout=15, block=False))
        if not lock_acquired:
            logger.debug(f"[temp->current] 未能获取锁: {lock_key} 不翻转")
            return False, lock_key
        return True, lock_key
```

```python
# queue_manager.py:39-85
def reset_temp2current(self):
    if isinstance(self.spider.task_queue, SeedsQueueGroup):
        for q in self.spider.task_queue.queue_list:
            if q.active_flag:
                self.process_queue_temp2current(q, queue_name=q.queue_name)
    else:
        self.process_queue_temp2current(self.spider.task_queue, queue_name=self.spider.queue_name)

def process_queue_temp2current(self, queue, **kwargs):
    queue_name = kwargs.get('queue_name')
    lock_acquired = False; lock_key = None
    try:
        lock_acquired, lock_key = self.startup_reverse_lock(queue_name)
        if not lock_acquired: return
        running_count = queue.running(queue_name)
        if isinstance(running_count, int) and running_count == 0:
            if queue.size(queue_name, qtypes=("temp",)) > 0:
                queue.temp2current(queue_name)
            else:
                logger.debug(f"[temp->current] 队列名称: {queue_name} temp为空 不翻转")
        else:
            logger.debug(f"[temp->current] 队列名称: {queue_name} 正在运行中 不翻转")
    except Exception as e:
        logger.exception(f"[temp->current 失败] {queue_name}: {e}")
    finally:
        if lock_acquired and lock_key:
            try: self.spider.task_queue.release_lock(lock_key)
            except Exception as release_error:
                logger.warning(f"[temp->current] 释放锁失败 {queue_name} lock_key={lock_key}: {release_error}")
```

要点：

1. **锁是「瞬时互斥」，不是「全程持有」**：`timeout=15`（锁自身 TTL 15s）、`block=False`（不等待），拿到后只做「查 running / 查 temp / 翻转」这几步，`finally` 立刻释放（`:79-85`）。因此它是**降低并发翻转**的概率性保护，而不是严格串行：A 释放后 B 可能立刻进入并再次翻转。
2. **锁粒度是「队列组级」还是「子队列级」**：`name2key(queue_name, 'startup_reverse_lock')` 用队列名做键，而 group 场景下逐子队列加锁（`:46-48`），所以每个子队列各自一把锁。
3. **三重前置条件**：拿到锁 + `running == 0` + `temp` 非空。`running_count` 非 `int`（某些实现返回 list/None）时**走 else 分支**（`:69`），日志写「正在运行中」——实际含义是「类型不符，放弃翻转」，日志措辞会误导。
4. **异常处理是「记录并继续」**（`:77-78`）：`logger.exception` 打印完整栈，循环继续下一个子队列。单队列失败不影响其它队列，但**任务会带着未翻转的 temp 继续跑**，表现为「上一轮种子丢失」。
5. **释放失败降级为 warning**（`:84-85`）：锁残留最多 15s（TTL）后自动过期，因此不会永久死锁。
6. **日志用 `loguru`**（`:8` `from loguru import logger`），而不是本包的 `depends.libs.log.logger`。所以 `$log` 环境变量控制**不生效**，这条链路始终输出到 loguru 的 sink。排查「为什么 DEBUG 日志时有时无」时先看这一点。
7. 调用点：`depends/templates/v1.py:117`（构造）→ `:319`（`before_start` 钩子 `_reset_temp2current`）→ `:531-535` 委托。`v1.py:521`、`:523-529` 也保留了对 `startup_reverse_lock` / `process_queue_temp2current` 的直通包装，供子类覆写。

---

## 9.9 `depends/libs/log.py` 与 `depends/libs/batch_id.py`

### 9.9.1 `log.py`（39 行）

```python
# log.py:13-35
class Log(object):
    debug = lego.logger.debug
    info = lego.logger.info
    ...
    def __getattribute__(self, name):
        default = lambda *args, **kwargs: None
        log_levels = ['debug', 'info', 'warning', 'error', 'critical', 'exception']
        log_level = os.environ.get('$log')          # :24
        if not log_level or name not in log_levels: return default
        if log_level not in log_levels: log_level = 'debug'
        if log_levels.index(name) < log_levels.index(log_level): return default
        return object.__getattribute__(self, name)

os.environ['$log'] = 'info'                          # :34
logger = Log()
```

- 门面对象，用 `__getattribute__` 做**级别过滤**；级别顺序即 `log_levels` 的下标。
- **`:34` 无条件把 `$log` 覆写成 `'info'`**：任何外部预设的 `$log`（例如想设为 `debug`）在导入时被抹掉。要开 debug 必须在 `import depends.libs.log` **之后**再改 `os.environ['$log']`。这是排障时最常见的困惑点。
- 未知级别值 → 降级为 `debug`（`:27-28`），即「写错就全开」。
- 默认 `info` 之下，`network.py` 里大量 `logger.debug`（`network.py:237`、`:298-299`）**默认不输出**，包括 `log_flag=True` 的耗时日志。想看到打码/资源接口耗时，必须先改 `$log`。
- `logger.error` 永远可用（`error` 下标 ≥ `info`），所以错误日志不会丢。
- 与 `queue_manager.py:8` 的 `loguru` 并存 = 两套 sink，输出格式与级别控制互不相干。

### 9.9.2 `batch_id.py`（7 行）

```python
from lego.utils.period import batch_id  # noqa
from lego.utils.period import *        # noqa
```

纯再导出，无逻辑。`star import` 让 `depends.libs.batch_id` 获得 `lego.utils.period` 的全部公开名；`factory.get_batch_id`（`factory.py:68`）通过 `batch_id.batch_id.<alias>` 派发。`depends/libs/__init__.py` 是 6 行空注释头，无导入，属纯包标记。

---

## 9.10 端到端数据流与离线推演

### 9.10.1 一次 `Resource.get()` 的完整路径

```
Resource.get(page_num, page_size, is_lock=True, lock_time=28800, resource_type=1)
  ├─ 合并 superQuery* 优先级：入参 > extra_param > 默认      resource.py:114-116
  ├─ resource_type==1 → body.MCTX = {parentTaskId, taskId, resourceId,
  │                                  isLock:"0"/"1", lockDuration, ...}   resource.py:132-147
  ├─ network.ac_platform('RESOURCE', body, fmt_resp=fmt_res_for_resource)
  │    ├─ tag/config 断言                                   network.py:209
  │    ├─ 选 api_key（$is_qa > $is_dev > USE_PRIVATE > extranet） network.py:222-231
  │    ├─ auth_type = 'sign'（settings.py:151）              network.py:233
  │    ├─ headers.setdefault('Content-Type','application/json') network.py:235
  │    ├─ body 是 dict → op['json'] = body                    network.py:250-251
  │    ├─ with_sign(body) 追加 MID/CID/TS/NONSTR + SIG        network.py:108-134
  │    ├─ for times in range(-1)=itertools.count()            network.py:259-262
  │    ├─ op['timeout'] = 30/120/300...                       network.py:265
  │    ├─ requests.request(**op)                              network.py:274
  │    ├─ assert res.ok → 失败进 AssertionError 分支           network.py:275,280
  │    └─ fmt_res_for_resource(res) → 断言 success + MCTX.code==0 → 返回 MCTX
  └─ return res['result']                                     resource.py:149
```

推演：若平台返回 HTTP 200 且 `success=true`、`MCTX.code=0`，`res` 是 `MCTX`，其中含 `result`；`resource.get()` 返回 `MCTX['result']`。若 `MCTX.code=1`，`fmt_res_for_resource` 断言失败 → 被 `network.py:280` 当业务错误，按住 `min(30*(n+1),600)` 退避重试，`retry=-1` 时**永不返回**。

### 9.10.2 一次 OAuth 请求的 token 生命周期

推演（平台 token 已过期）：

1. 首次 `ac_platform(tag=...)`，`auth_type='oauth'` → `with_auth(headers)`（`network.py:257`）。
2. `factory.get_redis_db(alias='pdd')` 命中 `lru_cache` 或触发一次 `RESOURCE` 查询（`network.py:163`）。
3. `get(TOKEN_KEY)` 拿到旧 token → 直接返回，`headers['Authorization'] = 'Bearer xxx'`（`network.py:180-182`）。
4. 业务请求返回 505 → `AssertionError`，文本含 `'"code":505'` → `with_auth(headers, reset=True)`（`network.py:282-284`）。
5. `reset=True` 跳过读缓存，`get_token()` → `ac_platform('AUTH', retry=1)`；`auth_type=None` 故不再递归。成功后 `setex(TOKEN_KEY, expires_in, ...)`。
6. 本次请求用新 token 重发（`op['headers']` 已替换，`network.py:284`），`sleep_time=1` 后重试。
7. 若第 5 步失败（平台不可达）：`ac_platform(retry=1)` 抛 `RuntimeError` → `except RuntimeError` 再读缓存（仍为空）→ `while` 立即下一轮（无 sleep）→ 快速循环。**这是 O1 的现场。**

### 9.10.3 一次「投种 → 取种 → 完成」在队列组上的流转

推演：`group_config = '[{"queue_id":"A","queue_name":"qA","queue_index":10},{"queue_id":"B","queue_name":"qB","active":false}]'`

1. `SeedsQueueGroup.__init__`：`pop group_config` → `RedisQueue.__init__`（建组级连接）→ `init_queue`：`json.loads` → 按 `queue_index` 排序（A=10, B=100）→ 两个 `SeedsQueue`，各自再建一个 Redis 连接 → `queue_list=[A,B]`。
2. `A.__init__`：`active_flag=True` → `set_active(True)`，但 `master=False` 故不写 history；`B` 同理但 `active_flag=False`。
3. `task_queue.spider = spider`（`v1.py:111`）。
4. `put(name, seeds)`（`v1.py` 的投放流程）→ `SeedsQueueGroup.put`：无 `$queue_id` → `find(None, force=False)` → `queue_list[0]` = A → `A.put('qA', ...)`（经 `_when_put` 包装，投完清空空缓存）→ 回到组层 `set_record(name, {"current_total": n, "current_success": m})`，内部对 A、B 各读 record/history 求和后写组 record。
5. `get(name)` → `find(None, not_empty=True)` → 先查 A 的 `is_empty(use_cache=True)`：`active_flag=True`，缓存未命中 → `func(...)`（带 `check_lock=False`）→ 结果写入类级缓存 300s。A 非空 → 返回 A → `A.get('qA')`。
6. B 因 `active_flag=False`，`_when_get` 直接返回 `None`（`queues.py:176-177`），`_when_is_empty` 直接返回 `True`（`:189-190`）——**停用队列不消耗、也永远判空**。
7. `report(...)`：若 `dispatcher.get_worker_addr()` 有值（例如 `["A"]`）→ 只给 A 续 `status:A` 键；否则给所有 active 队列（只有 A）续期。
8. 结束：`finished_reportable('qA')` 需要 6 个 key 都不存在且 `history` 存在；`report_platform('finish', ...)` 先置 `reported=True` 再起 daemon 线程上报。

### 9.10.4 集群启动期翻转竞争

推演：3 台机器同时 `before_start`。

1. 三台都调 `startup_reverse_lock('qA')` → `acquire_lock(key, timeout=15, block=False)` 只有一台成功（Redis SETNX 语义）。
2. 失败者 `debug` 一行「不翻转」并直接返回（`queue_manager.py:34-36`）——**它这一轮就再也不翻转了**，不会等待重试。
3. 成功者查 `running('qA') == 0` 且 `size(qA, qtypes=('temp',)) > 0` → `temp2current` → `finally` 释放锁。
4. 若第 3 步的 `running` 返回非 int（实现差异），走 else → 日志「正在运行中 不翻转」，实际是类型兜底。

结论：翻转是**尽力而为**。若集群在最坏时刻（锁持有期间）发生网络分区，可能出现「无人翻转」，需要人工/下一轮补偿。

---

## 9.11 失败路径与防御改进清单

| 场景 | 现状（源码事实） | 建议 |
|---|---|---|
| 资源别名不存在 | 静默回落 `127.0.0.1`（`factory.py:128-139,192-205`） | `records` 为空时 raise 明确异常，或至少 `logger.error` 带 alias |
| 平台不可达 + `retry=-1` | 永久重试、退避封顶 600s（`network.py:259,289`） | 引入总时长预算或最大尝试次数，由调用方声明 |
| `retry=0` | `KeyError: 'url'`（`network.py:303`） | 参数校验或改用 `op.get("url")` |
| token 拿不到 | 无退避忙等（`network.py:167-177`） | 失败分支加 `sleep`/指数退避 + 最大轮次 |
| 响应文本子串匹配 505 | `'"code":505' in str(e)`（`network.py:282`） | 改为解析 JSON 的 `code` 字段 |
| 调用方 timeout 被丢弃 | `op.pop("timeout", None)`（`network.py:243-244`） | 语义应显式化：新增 `timeout_override` 参数，默认保留阶梯 |
| `$log` 被强制覆盖 | `log.py:34` | 仅在未设置时赋默认值（`os.environ.setdefault`） |
| 子队列 Redis 连接放大 | 每子队列一个 `Redis`（`queues.py:301` → `lego queues.py:826-850`） | 复用组级连接池（同一 host/port/db 可共享 pool） |
| `set_record` O(N) 放大 | 每次写前 2N 次读（`queues.py:390-401`） | 用 pipeline/`hgetall` 批量读，或缓存子队列 record |
| 空判定缓存跨机不一致 | 类级 `CacheManager(expire_time=300)`（`queues.py:26`） | 允许按 `queue_id` + 实例隔离；或缩短 TTL 并只在调度线程用 |
| worker_addr 不匹配 | 只告警一次（`queues.py:646-651`） | 加计数指标（Prometheus/日志聚合），而非单条 warning |
| `report` 改写入参 kwargs | `q_kwargs["qtypes"] = ...`（`queues.py:657-658`） | 复制 dict：`q_kwargs = {**kwargs, "qtypes": q.report_id}` |
| 资源 kwargs 进环境变量 | `os.environ['$resource_kwargs']`（`resource.py:41-43`） | 改为进程内注册表（模块级 dict）/直接挂 spider 属性 |
| 实体 id 类型过滤 | `eid.isdigit()`（`resource.py:268`） | 兼容 int（`str(eid).isdigit()`）并统计被丢弃数量 |
| daemon 上报线程 | `daemon=True`（`queues.py:278`） | 关闭流程里 `join(timeout=)` 或改用同步短超时 |
| 集群并发刷新 token | 无锁（`network.py:162-177`） | 用 `SET NX` 单飞锁，避免 N 机同刷 |

---

## 9.12 扩展点（不改本层代码的推荐做法）

1. **新增平台接口**：只在 `settings.AC_PLATFORM_API_CONFIG` 加条目（写法参考 `settings.py:70-233`），调用 `network.ac_platform(tag=...)`；需要新内/外网入口时同时补 `AC_PLATFORM_HOST`（`:61-69`）。**不要**把 `auth` 留空给无鉴权接口（默认 `oauth`）。
2. **自定义响应格式**：写 `fmt_res_*`，签名 `(requests.Response) -> Any`，断言业务码；参考 `network.py:64-92`。需要参数化的用闭包（`fmt_res_for_db_platform`）。
3. **对接自定义队列实现**：`factory.get_task_queue(alias, queue_cls='your.module.QueueCls', **kw)`（`factory.py:84`）。要求：类上可 `getattr('from_redis')` 且签名 `from_redis(redis_db, **kwargs)`；kwargs 必须可哈希（`lru_cache`）。
4. **扩展子队列配置**：往 `group_config` 元素里加键，`SeedsQueue.__init__` 只认固定几个键（`queues.py:31-40`），但 `self.config = queue_config.copy()`（`:40`）保留了全量，下游可读 `q.config['your_key']`。这是**不侵入 `SeedsQueue` 的官方扩展缝**。
5. **覆写队列行为**：子类化 `SeedsQueueGroup` / `SeedsQueue` 并覆盖本文档列出的方法；注意 `TaskQueue` 元类会按 `_when_*` 名字自动包装（`lego/utils/universal.py:826-843`），新增钩子命名必须遵守 `_when_<method>`。
6. **资源过滤**：构造时用 `extra_param={'superQueryParams': [...]}`（`resource.py:47-82,84-149` 的优先级链），而不是改 `Resource` 代码；参考 `resource.py:284-287` 的示例。
7. **资源**：`Resource.success(...)` / `Resource.failure(...)`（`resource.py:279-280`）是现成的上报入口，优先用它而不是直接调 `put_log`。

---

## 9.13 源码事实 / 待测假设 分界

**源码事实**（可直接引用行号）：

- `VERSION` = `2.3.beta43`；`settings.VERSION = "1.0"` 与之无关。
- `USE_PRIVATE` 在导入期由一次 HTTP 探测决定，并作为多处默认参数固化（`settings.py:54`；`factory.py:98,165,208,241`；`network.py:137,190`）。
- `ac_platform` 忽略调用方 `timeout`（`network.py:243-244`），按 30/120/300 阶梯（`:22-30`）。
- `retry=0` 会走 `for...else` 且 `op['url']` 未定义（`:259-262,273,303`）。
- `with_auth` 在 `RuntimeError` 且缓存为空时无退避循环（`:167-177`）。
- `with_sign` 不覆盖 `MCTX`（`:130`）。
- `SeedsQueueGroup` 不继承 `SeedsQueue`，故无 active_flag 相关钩子（`queues.py:286` vs `:25`）。
- `find()` 在 `queue_id` 未命中且 `not_empty=True` 时返回「第一个非空」（`queues.py:317-327`）。
- `SeedsQueue.set_record` 的 `start` 取最小用的是入参 `record`（`queues.py:397-398`）。
- `queue_manager` 使用 loguru，`$log` 不生效（`queue_manager.py:8`）。
- `log.py:34` 无条件覆写 `$log='info'`。
- `Resource.report` 只接受纯数字字符串的实体 id（`resource.py:268`）。
- `Resource.__init__` 把 kwargs 写入 `os.environ['$resource_kwargs']`（`resource.py:41-43`）。

**待测假设**（需运行环境验证，勿当结论）：

- 生产代码是否存在 `ac_platform(retry=0)` 调用（静态检索未发现显式 `retry=0`）。
- 停用的补爬子队列是否一定写 `history`；若不写，`is_make_finished` 是否会让整组永远不完成（`queues.py:369-375`）。
- `running` 返回非 `int` 的具体实现与频率（`queue_manager.py:69`）。
- 类级 `_is_empty_cache_manager` 300s 缓存在多 worker 部署下的实际偏置程度（`queues.py:26,192-197`）。
- `is_history` 用前缀 `keys(f'{name}*')` 是否会在真实 key 命名下误判（`queues.py:592`；`lego queues.py:1893`）。

---

## 9.14 文件清单与实际读取行号

### 本章穷尽范围（逐行读完，均到 EOF）

| 相对路径 | 总行数 | 读至行 | 备注 |
|---|---|---|---|
| `depends/VERSION` | 1 | 1 | 单行 `2.3.beta43`，无换行 |
| `depends/__init__.py` | 47 | 见阅读记录 | 最后一行无换行 |
| `depends/settings.py` | 234 | 234 | |
| `depends/version.py` | 13 | 13 | |
| `depends/libs/__init__.py` | 6 | 6 | 仅文件头注释，无代码 |
| `depends/libs/batch_id.py` | 7 | 7 | |
| `depends/libs/factory.py` | 452 | 452 | |
| `depends/libs/log.py` | 39 | 39 | |
| `depends/libs/network.py` | 307 | 307 | |
| `depends/libs/queue_manager.py` | 86 | 86 | |
| `depends/libs/queues.py` | 669 | 669 | |
| `depends/libs/resource.py` | 291 | 291 | |

合计 2152 行（含 `VERSION` 1 行及末尾无换行的最后一行），范围内**无未读完文件**。

### 为说明调用关系而选择性阅读（非本章穷尽范围，未读完）

| 相对路径 | 读取范围 | 用途 |
|---|---|---|
| `depends/templates/v1.py` | 30-135、290-330、600-640、785-860 | 队列构造、启动钩子、`$queue_id` 路由、`bye` |
| `depends/templates/v5.py` | 30-60 | `Resource` 的实例化与 `sort` |
| `depends/packages/logs.py` | 1-60 | `put_log` 签名与空消息短路 |
| `depends/packages/makeup_task.py` | 100-130 | 补爬队列的 history / size 用法 |
| `depends/packages/reporting.py` | 465-485 | 组级 finish 上报与 `active` 判定 |
| `depends/utils/cache.py` | 1-160 | `CacheManager` 过期与 `is_empty` 语义 |
| `depends/utils/ids.py` | 1-36 | `get_client_id`（签名 CID 来源） |
| `depends/utils/eip.py` | 330-348 | `Resource` 在 EIP 场景的用法 |
| `depends/utils/tracking_manager.py` | 250-260 | 队列方法埋点名单（已注释） |
| `depends/utils/tracking_integration.py` | 240-250 | 同上 |
| `lego/libs/models/queues.py` | 256-340、352-420、440-505、826-880、981-1060、1860-1915 | `TaskQueue`/`RedisQueue` 基类语义（`name2key`、`set_record`、`from_redis`、`report`、`running`） |
| `lego/utils/universal.py` | 780-900 | `with_metaclass` 的 `_when_*` 自动包装机制 |
| `lego/core/mixin.py` | 30-110 | `modify_ins` 的同类包装逻辑 |
| `lego/core/spider/air.py` | 690-715 | `task_queue.get/put` 的真实调用点 |
| `lego/utils/db/RedisDB.py` | `Redis.__init__` 附近（119-145） | 构造签名与 `**kwargs` 透传 |

### 明确未覆盖

- `depends/packages/`（除上表片段）、`depends/utils/`（除上表片段）、`depends/templates/`（除上表片段）**未逐行读完**，它们不属于本章穷尽范围，后续章节另行覆盖。
- `lego` 侧文件只读上述片段，未做全量走读。
- 本章**未执行**任何测试、未导入包、未联网；9.10 的推演均为静态演算，非实测结果。
