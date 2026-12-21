# 第 12 章　Depends 的工具与外部适配（`depends/utils/`）

- 阅读对象：维护者（需要修改、排障、迁移或评估该目录的人）
- 包版本：`lego-swa 2.3b70`、`depends-swa 2.3b43`
- 覆盖范围：`<site-packages>/depends/utils/` 下**全部 47 个 `.py` 文件（含子包）**，共 7120 行
- 阅读方式：逐文件、逐段分页静态走读至 EOF；**未执行、未导入**任何被测模块，未访问外部服务，未修改仓库或包
- 安全约束：本文件不复制包内出现的真实内网域名、服务 IP、账号/密钥/凭据片段；涉及反自动化、调试注入、远程执行的内容只描述**架构、信任边界、失败处理与防御改进**，不给出规避控制或利用步骤

> 阅读提示：本目录的代码"看起来是工具函数集"，实际是三条彼此耦合的运行链路：
> ①浏览器/移动端自动化链路（`dp_route`、`playwright_utils`、`ocr`、`rpc`、`track`）；
> ②采集平台控制面链路（`eip`、`notice`、`tripartite`、`tecent`、`system_`、`cookies`、`ids`）；
> ③自观测链路（`tracking*`、`redis_monitor`）。
> 维护时务必先判断"我改的是哪条链路"，否则很容易在观测代码里踩到控制面副作用。

---

## 12.1 目录总览与依赖格局

### 12.1.1 包结构

```
depends/utils/
├── __init__.py                  # 仅做 tracking 门面导出 + 两个"彩蛋"类
├── adapter.py                   # requests TLS 指纹适配（密码套件随机化）
├── cache.py                     # 带过期/次数限制的线程安全字典缓存
├── cookies.py                   # 用 Playwright 下载器"取 cookie"
├── curl2spider.py               # 把 curl 命令反序列化成 spider 模板源码文件
├── dp_route.py                  # DrissionPage CDP 请求拦截/改写
├── eip.py                       # 采集平台 EIP 代理池客户端（切换/清理/查询）
├── ids.py                       # 机器级/任务级 ID（环境变量缓存）
├── redis_monitor.py             # Redis 键体积与客户端清单监控
├── track.py                     # 鼠标/触摸轨迹采集与"轨迹回放"取用
├── tracking.py                  # 埋点装饰器 + 上报实现
├── tracking_integration.py      # 埋点一键装配 + 默认组件清单
├── tracking_manager.py          # 统一埋点管理器（运行时 patch 类/函数）
├── notice/                      # 采集平台通知渠道
│   ├── _platform.py             # notice()/get_user_alias() 底层
│   └── wechat.py                # WeChat 单例门面（分组 webhook / 应用消息）
├── ocr/                         # OpenCV 图像与滑块距离计算
│   ├── base.py  captcha.py  contour.py  distance.py  find.py
├── playwright_utils/            # 基于 Playwright 的验证组件
│   ├── base.py                  # UtilBase 生命周期骨架
│   └── slider.py                # 滑块验证实现
├── rpc/                         # 安卓模拟器 + frida RPC
│   ├── adb_tools.py  frida_tools.py  rpc_server.py  utils.py
│   └── emulator/                # base / memu / nox
├── system_/proxy.py             # 系统级代理开关（macOS/Windows/Ubuntu）
├── tecent/                      # 腾讯云账单/监控/EIP 资源
│   ├── bill.py  eip.py  instance.py  play.py
└── tripartite/                  # 第三方任务发布/回执
    ├── base.py  ip.py  server.py  utils.py  wechat_proxy.py
```

### 12.1.2 外部依赖面

| 依赖 | 出现位置 | 性质 |
|---|---|---|
| `lego`（框架） | 几乎每个文件 | `lego.Request/Response`、`lego.utils.universal.{result,iterable,load_object}`、`lego.batch_id`、`lego.G`、`lego.JsonExtractor`、`lego.packages.scripts.dynamic_insertion` |
| `depends.libs.*` | `eip.py`、`notice/_platform.py`、`captcha.py`、`redis_monitor.py`、`tecent/*`、`tripartite/utils.py` | `network.ac_platform`（平台网关）、`factory`（资源工厂） |
| `depends.packages.*` | `curl2spider.py`、`track.py`、`tracking.py`、`tecent/play.py` | `db_platform.query_metadata`、`db.fetch_many`、`logs.put_log`、`notice.alert` |
| 浏览器/图像 | `dp_route`(DrissionPage)、`playwright_utils`、`ocr`(cv2/numpy/PIL)、`cookies` | 重依赖，导入代价高 |
| 移动端 | `rpc/*`(frida, adb)、`track.listen_android`(adb getevent) | 依赖本机 adb/frida 与模拟器 |
| 云 | `tecent/*`(tencentcloud SDK)、`curl_cffi` | 需要资源中心凭据 |

### 12.1.3 一条容易被忽略的导入链（理解本目录的前提）

`depends/__init__.py:31-49` 在**包导入时**就调用：

```python
from depends.utils.tracking_manager import UnifiedTrackingManager
if tracking_enabled:
    UnifiedTrackingManager.patch_lego_components()      # 会 import 并被 patch 数十个 lego 模块
    UnifiedTrackingManager.patch_depends_components()
```

而 `depends/utils/__init__.py:8-18` 又在**包的 `__init__` 里**导入 `tracking` / `tracking_manager` / `tracking_integration`，其中 `tracking.py:12-13` 导入 `depends.packages.logs`，后者经 `depends/packages/storage.py:20-21` 导入 `depends.libs.factory`，`depends/libs/factory.py:19` 又 `from depends.utils.notice.wechat import WeChat`。

即：**`import depends.utils.ids` 这样一个"无害"的工具模块，也会拉起整条埋点 + 平台网络 + 通知链**。
源码事实：`depends/utils/__init__.py:8-18`、`depends/utils/tracking.py:12-13`、`depends/packages/storage.py:20-21`、`depends/libs/factory.py:19`。
待测假设：这条链在首次导入时是否会因"部分初始化的 `depends.utils` 包"而失败，取决于 CPython 对 `from package import submodule` 的回退行为（3.7+ 支持）；**未执行验证**，只作为风险登记（见 12.7）。

---

## 12.2 基础工具层

### 12.2.1 `depends/utils/__init__.py`（39 行）

- 作用：纯门面。导出 `tracking`、`TrackingConfig`、`UnifiedTrackingManager`、`patch_class`、`setup_tracking`、四个 `auto_patch_*`、两份 `DEFAULT_*_COMPONENTS`（`__init__.py:8-30`）。
- **注意点 1**：`AUTO` 常量在 `__init__.py:19-30` 的 `__all__` 中列出，但其中 `DEFAULT_LEGO_COMPONENTS`/`DEFAULT_DEPENDS_COMPONENTS` 来自 `tracking_integration`，而 `patch_class` 同名函数在 `tracking_manager` 与 `tracking_integration` 中都有（后者未导出），存在语义重复。
- **注意点 2**：`__init__.py:32-39` 定义 `Kem`、`Meng` 两个类，`help()` 直接 `raise AttributeError('Sandalwood object has no member ...')`。这是彩蛋/干扰代码，**不要**在排障时被它误导为真实能力缺失。
- 副作用：整个包的导入即触发 12.1.3 的重链路。

### 12.2.2 `depends/utils/ids.py`（36 行）

- `get_client_id()`（`ids.py:15-25`）：把 `uuid.getnode()` 的 48 位 MAC 转成 `xx:xx:...` 形式，取 MD5 十六进制写入 `os.environ['CLIENT_ID']` 并缓存；`IP_REGEX`（`ids.py:11`）定义了但本文件未使用。
- `get_task_id()`（`ids.py:28-35`）：`uuid4()` 写入 `os.environ['TASK_ID']`。
- 下游：`depends/libs/network.py:24` 导入 `ids`，并在 `with_sign()` 中把 `CID=ids.get_client_id()` 放进请求体（`depends/libs/network.py:108-135`）——即**机器指纹参与平台请求签名**。
- 边界/风险：
  - 环境变量是全局可变状态：同一进程内多任务共享同一 `TASK_ID`（除非外部改写）。子进程继承 `CLIENT_ID` 是刻意的（稳定指纹），但如果 fork 后需要"新任务"，必须显式 `os.environ.pop('TASK_ID')`。
  - `uuid.getnode()` 在容器/无网卡环境可能返回随机值（Python 文档行为），此时 `CLIENT_ID` **每次运行都变**；这会让平台侧按客户端聚合的统计失真。属"待核验的运行时行为"，静态阅读无法判定本部署是否命中。

### 12.2.3 `depends/utils/cache.py`（145 行）

结构：`CacheItem`（`cache.py:17-76`）+ `CacheManager(dict)`（`cache.py:78-137`）。

- `CacheItem`：
  - 字段：`id`、`value`、`expire_time`（绝对秒级时间戳）、`max_uses`、`use_count`、`create_time`、`is_empty`（`cache.py:21-29`）。
  - `use()` 用 `itertools.count()` 自增（`cache.py:34-35`）。
  - `check_expired()` 名字与语义相反：**返回 True 表示"未过期"**（`cache.py:37-40`：`expire_time is None` 返回 True；否则 `time.time() < expire_time`）。`can_use() = check_expired() and check_uses()`（`cache.py:47-48`）。
  - `set_expire_time()`（`cache.py:59-77`）三条分支：`int` 且 `>10**10` 视为**绝对**毫秒/秒时间戳（走 `Arrow.get(x).ts(10)`）；`int>0` 视为**相对秒数**（`Arrow.now().shift(seconds=…)`）；其余（含 0、负数）→ `expire_time=None`（永不过期）；非 int 走 `Arrow.get()` 解析，失败则记 error 并置 None。**注意**：`expire_time is None` 参数会**直接 return**（`cache.py:59-61`），保留原有值——与"传 None 表示永不过期"的直觉不同。
  - `set_max_uses()`（`cache.py:50-57`）：仅接受正整数，否则清空为 None（无限制），且**每次**都打 debug 日志（含 `uses is None` 也打，日志噪音）。
  - **确定缺陷**：`__bool__`（`cache.py:31-32`）返回 `self.is_empty is not None`。`is_empty` 恒为 `False` 或 `True`，两者都 `is not None`，所以 **`bool(item)` 恒为 True**；而 `__getitem__` 在"命中失败"时正是用 `CacheItem(None, None, is_empty=True)` 作为哨兵（`cache.py:100-106`）。凡是写 `if cache[key]:` 的调用方都会拿到"永远为真"，只能靠 `.value is None` 判断。
- `CacheManager`：
  - `__init__` 用 `kwargs.pop('expire_time'/'max_uses')` 取默认值后再 `super().__init__(*args, **kwargs)`（`cache.py:79-83`），随后建 `threading.Lock`。**注意**：若调用方把 `expire_time` 当**初始数据键**传入（`CacheManager(expire_time=…)`）会被吞掉。
  - `__setitem__`（`cache.py:85-92`）：键强制 `str()`，非 `CacheItem` 值会被包装并套用默认过期/次数。
  - `__getitem__`（`cache.py:94-107`）：持锁 → 不存在返回空项；`can_use()` 为假时 **`del self[key]`（读操作触发写）**，返回空项；命中则 `use()` 后返回。
  - `clean()`（`cache.py:109-117`）、`set_expire()`（`cache.py:119-123`）、`set_max_uses()`（`cache.py:125-129`）、`set_expire_time()`（`cache.py:131-135`）。`set_expire` 用 `x is not None and self.set_...()` 的短路写法（`cache.py:121-122`），风格上等同 if。
- 死锁/重入边界：全部方法都在 `with self._lock` 内；`__getitem__` 内部 `del self[key]` 走的是 `dict.__delitem__`（未重写），不会重入锁——安全。但 `clean()` 遍历 `self.items()` 时同样只调用 `item.can_use()`，不碰 `__getitem__`，也安全。
- 下游：`depends/libs/queues.py:22` 导入 `CacheManager` 用于队列侧缓存。
- 扩展方式：需要 TTL 语义时**优先新增方法**（如 `get_value(key)`），不要再写 `if cache[k]`。

### 12.2.4 `depends/utils/adapter.py`（36 行）

- `RCiphers(HTTPAdapter)`（`adapter.py:14-32`）：构造时 `kwargs.pop('ciphers_options', {})` 生成密码套件串，`init_poolmanager` 里 `create_urllib3_context(ciphers=self.CIPHERS)` 注入 `ssl_context`（`adapter.py:29-32`）。
- `get_ciphers()`（`adapter.py:21-27`）：取默认套件串 → `split(':')` → **`random.shuffle`** → 拼回 + `ciphers_suffix`（默认 `:!aNULL:!eNULL:!MD5`）。
- 用途与边界：用于让 TLS ClientHello 的套件顺序每次不同，降低基于套件指纹的一致性关联。**这是被动规避指纹关联的适配层，不改变协议语义**；`!MD5` 后缀仍保留安全底线。
- 风险：
  1. 打乱顺序会削弱服务端按优先级协商的能力，极端情况可能出现"偶发握手失败"且难以复现（无日志、无 seed）。
  2. `random` 使用全局 PRNG，多线程下顺序不可预测；如果需要可复现实验，应支持注入 `random.Random(seed)`（当前不支持）。
  3. 未设置 `SSLContext` 的其他参数（`minimum_version` 等），会被 urllib3 默认值接管——版本升级时行为可能漂移。

### 12.2.5 `depends/utils/redis_monitor.py`（60 行）

- `RedisMonitor.__init__`（`redis_monitor.py:17-23`）：`assert redis or alias`；`alias` 为空时从传入 `redis.database` 反推 `db`；`self.info` 用于日志标识。
- `keys_size()`（`redis_monitor.py:25-41`）：`self.redis.keys()` 全量取键（**O(N) 阻塞风险**），逐键 `memory_usage(key)`；`size is None` 时最多再试 5 次（`redis_monitor.py:28-35`），**但循环结束后第 36 行又无条件重算一次**，等于白跑；结果换算成 MB 并按大小降序（`redis_monitor.py:37-39`）。
- `client_list()`（`redis_monitor.py:43-49`）：`execute_command('CLIENT LIST')` 后遍历 `client.get('addr')`，按 IP 计数。**这依赖 redis-py 的响应回调**（本环境 `redis 6.1.1` 的 `_parsers/helpers.py:349` 有 `parse_client_list`，`helpers.py:726` 注册），若换用更低版本/自定义解析，返回会是原始字符串，遍历得到字符并 `.get` 失败。
- `depends/libs/factory.py:90-139` 提供 `get_redis_db`（先查资源中心拿 host/port/password，再用默认参数覆盖回去，注意返回值里 `**config` 在 `**{host,port,...}` 之后覆盖）。
- 边界：`keys_size` 对大库（百万键）不可用；`__main__`（`redis_monitor.py:52-59`）循环扫 0..14 号库，是最容易在生产误触的入口。

### 12.2.6 `depends/utils/system_/proxy.py`（226 行）——**最高优先级的"意外副作用"**

- `SystemProxy`（`proxy.py:16-45`）：`check_enable()` 用 `if not (...) raise ValueError` 取代 assert（`proxy.py:26-29`，注释说明是为规避 `-O`）；`proxy_url(mode)` 拼 `http://`/`socks://`，有账号密码时插入 `user:pass@`（`proxy.py:37-45`）。
- 平台实现：
  - `MacosProxy`（`proxy.py:48-93`）：`networksetup -setwebproxy/-setsecurewebproxy/-setsocksfirewallproxy`，遍历所有网络服务；`mode='all'` 时用 `itertools.chain` 展开全部目标（`proxy.py:49-56`）；禁用走 `-set…proxystate off`（`proxy.py:73-93`）。
  - `WindowsProxy`（`proxy.py:95-122`）：写注册表 `HKCU\...\Internet Settings` 的 `ProxyEnable`/`ProxyServer`。
  - `UbuntuProxy`（`proxy.py:124-179`）：`nmcli connection modify <conn> proxy.http|https|socks <url>` 后 `nmcli connection up`。
- 分发：`play(action, plat='auto', **kwargs)`（`proxy.py:181-218`）；`plat='auto'` 由 `platform.system()` 映射 Darwin/Windows/Linux（`proxy.py:186-199`）；`cls_extend` 允许注入自定义类（`proxy.py:183`）。
- **确定性风险**：`proxy.py:223` 在**模块顶层**执行 `play(action='disable')`。也就是说 —— **任何 `import depends.utils.system_.proxy`（或任何触达该模块的间接导入）都会静默关闭整机代理**。同时 `proxy.py:222` 的注释里残留了一条带账号口令的示例调用（本文件不复述其内容）。
  - 影响：CI/容器里导入即改宿主网络设置；多进程并发导入互相竞争注册表；无法通过参数关闭。
  - 建议：把这行移入 `if __name__ == '__main__':`，或改成 `if os.environ.get('DEPENDS_PROXY_AUTODISABLE')=='1': play('disable')`；并清空注释中的凭据示例。
  - 现状下若必须导入该模块，唯一稳妥做法是在**导入前**备份注册表/网络服务状态，导入后复位——这本身说明该设计需要修。

---

## 12.3 网络/身份适配层

### 12.3.1 `depends/utils/cookies.py`（70 行）

- `get_cookie(request, hooks='default', retry=-1, driver='chromium', options=None, reusable=False)`（`cookies.py:14-63`）：
  1. 函数内**延迟导入** `PlaywrightDownloader`（`cookies.py:25`），避免模块级拉起浏览器依赖；
  2. 定义 `Cookie = namedtuple('Cookie', ['success','cookie','response'])`（`cookies.py:27`）；
  3. `dict` 入参被转成 `lego.Request(**request)`（`cookies.py:37`）——**注意这是就地重绑定，原 dict 不变**；
  4. `request.to_response(hooks=..., retry=..., downloader=downloader)`（`cookies.py:39-43`）；
  5. 成功时把 `response.cookies` 拼成 `k=v; k=v` 字符串（`cookies.py:45-52`），失败只记 `logger.error('获取 cookie 失败, 正在重试')` 并返回 `success=False`（`cookies.py:54-59`）。
- 边界：
  - 日志文案说"正在重试"，但本函数**不做重试**，重试完全交给 `to_response(retry=…)`；`retry=-1` 的语义由 lego 决定。
  - 返回 `cookie` 是扁平的 `"; "` 串，**丢失 domain/path/expiry 属性**；跨域场景必须自己用 `response` 重新取。
  - `driver` 只做 `Literal` 标注，无枚举校验；非法值会在 Playwright 启动时才炸。
- 下游：被业务 spider 用于"先过 JS 挑战拿 cookie，再交给 requests 系下载器"的两段式流程。

### 12.3.2 `depends/utils/curl2spider.py`（286 行）

把一段浏览器复制出来的 curl 命令，转换成一个可直接运行的 spider 源码文件。

- 模板：`templates_template`（`curl2spider.py:19-88`）产出 `BasicSpiderTemplates` 子类，含 `config` 的 `init/download/parse/pipline/events` 五段；`downloads_template`（`curl2spider.py:90-98`）与 4 个子模板（`curl2spider.py:100-103`）分别渲染 `json/data/params/cookies`。
- `Curl2Spider.__init__`（`curl2spider.py:108-116`）：`spider_name` 默认 `"Spider"`，`parse_ignore_list` 默认 `['modify_at','batch_id','host_ip']`。
- 关键流程 `start()`（`curl2spider.py:138-143`）：`get_parse → get_downloads → get_init → format_template → save`。
  - `parse_curl()`（`curl2spider.py:197-206`）：用 `lego.Request.from_curl` 解析，然后**手工切 `?` 与 `&` / `=`** 把 query 拆成 params（会破坏含 `=`、`&`、编码字符的值）；URL 被就地截断。
  - `get_metadata()`（`curl2spider.py:208-219`）：`while True` 调 `depends.packages.db_platform.query_metadata(index)`，异常只 `sleep(1)` 后**无限重试**；成功时按 `tableCode` 过滤字段并剔除 `parse_ignore_list`，返回 `{key: jsonKey}`。`query_metadata` 的签名见 `depends/packages/db_platform.py:169-181`（返回整包 JSON，故此处取 `meta["data"]`）。
  - `get_downloads()`（`curl2spider.py:165-187`）：`Content-Type` 含 `json` 且 body 可解析时走 `json=`，否则走 `data='''…'''` 三引号块；cookies/params 分别渲染。
  - `parse_dict()`（`curl2spider.py:221-226`）：`repr()` 逐行拼，缩进硬编码 24 空格。
  - `save()`（`curl2spider.py:231-234`）：`snake_case` 文件名写盘，**不建目录、不检查已存在**（会静默覆盖）。
- 生成物正确性风险（源码可见）：
  - `format()` 用 `Template.safe_substitute`（`curl2spider.py:228-229`），拼错的占位符**不会报错**，会原样留在生成文件里；
  - 模板里 `"engine": {"$config": 0}`（`curl2spider.py:104-114`）是给框架的占位契约，改动前要看 lego 侧约定；
  - 模板顶部把 `BATCH_ID_ALIAS`、`row_keys`、`is_success.match` 留成 TODO（`curl2spider.py:24-27, 45-47, 56-63`），生成后必然需要人工补齐。
- `__main__` 段（`curl2spider.py:245-286`）记录了一条真实的业务 curl（含业务域名、Cookie、访问 Token 头）。**维护时不要把这部分复制到任何文档或 ticket**；建议从包内删除示例或做脱敏。

### 12.3.3 `depends/utils/eip.py`（436 行）——采集平台代理池客户端

`Eip` 是"一台边缘代理机"的对象化封装，所有动作都通过 `depends.libs.network.ac_platform(tag=…)` 打到采集平台（tag→API 映射见 `depends/settings.py:178-232`，例如 `SWITCH-EIP-PROXY`、`CLEAR-EIP-PROXY`、`SELECT-EIP-BY-ANY`）。

- 构造（`eip.py:24-46`）：`id/intranetIp/externalIp/port/macAddress` 用 `kwargs.pop` **必填**（缺则 KeyError，注释明说是刻意保留）；其余字段 `.get` 可选；最后 `for k,v in kwargs.items(): setattr(...)` 兜底，`resource` 用 `lego.empty` 兜底。
- 状态读取：
  - `info`（属性，`eip.py:103-118`）：**每次访问都发一次 HTTP**（`ac_platform(SELECT-EIP-DATA, retry=5)`），然后 `_set_status()` 覆盖本地字段并 `return self`。所有"读状态"都是网络调用。
  - `switch_status`（属性，`eip.py:120-136`）：`self.info._switch_status` 映射为中文（0 切换成功 / 1 切换失败 / 2 切换中 / 3 清理中 / 4 未切换 / 5 清理成功 / 6 清理失败）；未知值返回 `None`（导致调用方按"非切换中且非成功"落入 `elif` 链外、循环空转）。
  - `city_list`（`eip.py:138-157`）：首次访问拉 `SELECT-EIP-CITY-LIST`，拍平成 `{市, 省, …}` 列表并按 `count` 倒序，用 `hasattr(self,'_city_list_cache')` 做实例级缓存（**不随数据变化刷新**）。
- 切换与等待：`flush(ip_flag=True, debug_log=True, retry_times=30, error=True)`（`eip.py:68-101`）
  1. 先读 `old_ip`（失败直接 raise）；
  2. `change_node()`；
  3. `for i in range(retry_times)`：`sleep(10)` → 读 `info.switch_status`（**又一次网络调用**）→ 分支：`切换中` 继续；`切换成功` 时 `if ip_flag and old_ip != self.real_ip: continue`，否则 `return True`；`切换失败` 且 `i>2` 则 break；
  4. 收尾：`error=False` 返回 False，否则 `raise Exception('切换代理失败')`。
  - **逻辑可疑（源码事实 + 语义推断）**：`eip.py:91-95` 的条件写成"IP 变了就继续等、IP 没变就判成功"，与"等 IP 变化"意图相反。按字面读，`flush(ip_flag=True)` 会在 IP **已变化**时继续等到超时，在 IP **未变化**时立刻返回 True。建议核对需求后改为 `if ip_flag and old_ip == self.real_ip: continue`。
  - 时长上界：`retry_times*10s`（默认 300s），但每次循环内含一次 HTTP（`retry=5`，`ac_platform` 的 timeout 阶梯见 `depends/libs/network.py:22-31`），**真实最坏耗时远大于 300s**。
- 批量与查询：
  - `fmt_ids(*others, me=True)`（`eip.py:159-170`）：接受 str/int/Eip/list/set，未知类型静默丢弃。
  - `clear_node` / `flush_status` / `change_node`（`eip.py:172-225`）：统一 `ac_platform(..., fmt_resp=fmt_res_extract_for_db_platform([200]), retry=5)`。
  - `change_node_kwargs`（`eip.py:226-245`）：可选 `block/param/edge_count/city_id` → `SWITCH-EIP-PARAM`，**没有 retry 参数**（默认 -1 无限重试）。
  - `get_eip_list_by_resources`（`eip.py:247-258`）：只处理 `supplier_name == 'EIP'` 的资源。
  - `get_eip_by_resource`（`eip.py:260-291`）：pageSize 固定 250，`superJsonQueryParams`/`superQueryParams` 序列化失败会记日志后 re-raise。
  - `get_eip_by_any(port, mac='', public_ip='', internal_ip='')`（`eip.py:320-340`）：三者**有且只能有一个**（否则 ValueError）；结果取 `res[0]`，`pop('resourceId')` 后构造 `Resource`。
  - `filter_eip`（`eip.py:342-350`）：`all(getattr(eip,k)==v for k,v in kwargs.items() if v is not None)`——**注意 `if v is not None` 在生成器里**，即只比较非 None 条件；`setdefault` 让显式传入的 None 也不生效。
  - `clear_eip`（`eip.py:352-370`）：body 里三个列表字段空则 `[]`，`resourceId` 取参数或 `self.resource.resource_id`。
- 代理形态：`proxy(proxy_type=None, public=None)`（`eip.py:293-318`）返回 `{'http':…,'https':…}` / `custom:…` / 裸 URL；`public_proxy`、`proxy_type` 是**类属性默认值**（`eip.py:21-22`）——改类属性是全进程生效的隐式全局。
- 示例段：`flush()`（`eip.py:399-414`）成功则 `sleep(300)`；`submit_flush()`（`eip.py:416-436`）为每个 `status==1` 的 EIP 起一个线程，主线程死循环。`qa_test()`（`eip.py:380-397`）用 `$is_qa` 环境变量切换环境（影响 `depends/libs/network.py:36-39,217-226` 的 host 选择）。
- 调用方：`depends/templates/mitm.py:207-220` 把 EIP 当上游代理（`upstream:[服务地址]`）。

### 12.3.4 `depends/utils/notice/_platform.py`（173 行）

- `fmt_res(res)`（`_platform.py:18-31`）：`res.json()` 后若 `success` 为假 → 记 error 并 `raise ValueError`。
- 枚举：`NoticeType`（`SMS/EMAIL/WX/SYS/LOCAL_EMAIL/WEBHOOK/WWA/WX_AUTO`，`_platform.py:34-43`）、`WXMsgType`（`text/markdown`，`_platform.py:45-47`）。
- `notice(...)`（`_platform.py:50-133`）：
  1. 参数校验：`msg` 必须 str、`to_emails` 必须 list/None、`extra_json_params` 必须 dict 且可 `json.dumps`（`_platform.py:80-90`）；
  2. `title` 默认"采集平台通知"；
  3. **只接受** `WX_AUTO/WEBHOOK/WWA` 三类；其它（含枚举里声明的 SMS/EMAIL/WX/SYS/LOCAL_EMAIL）一律 `raise ValueError("不支持的通知类型")`（`_platform.py:92-97, 115-116`）——**枚举与实现不一致**，文档字符串里的参数说明（`_platform.py:51-77`）也已过期；
  4. `WX_AUTO` 按 `extra_json_params` 是否含 `url` 二选一（`_platform.py:94-96`）；
  5. 正文统一加 `# {title}` 前缀（Markdown 一级标题）；
  6. `WEBHOOK` 必须带 `url`，并 `json.dumps` 进 `extraJsonParam`（`_platform.py:105-113`）；
  7. 最终 `network.ac_platform(tag="ACQ-WORK-NOTICE", body=body, retry=retry, fmt_resp=fmt_res)`（`_platform.py:119-125`），异常分两支记录并 re-raise（`_platform.py:126-133`）。
- `get_user_alias(retry=-1)`（`_platform.py:136-172`）：`ACQ-WORK-USER-ALIAS` → `r.get("result", {})`，返回 `{别名: 邮箱}`。
- 边界：所有异常都会向上抛，**没有本地降级**；`retry=-1` 意味着网关层无限重试（`depends/libs/network.py:262-268`）。

### 12.3.5 `depends/utils/notice/wechat.py`（100 行）

- 单例：`__new__` 缓存 `cls.ins`（`wechat.py:21-25`），`__init__` 用 `_initialized` 守卫防重入（`wechat.py:27-35`）。
- `send_msg(*rows, title='采集平台通知', msg='', receivers=None, remind=None)`（`wechat.py:37-90`）：
  1. 按 `receivers` 是否在 `self.user_alias` 里分成"应用内接收人"与"群 webhook"两组（`wechat.py:48-52`）；
  2. `remind` 映射成邮箱（`wechat.py:54`）；
  3. `msg` 统一 `["\n", *msg, "\n"]`；每个 `row` 渲染成 `>N. key: <font color='comment'>value</font>` 的 Markdown 引用块（`wechat.py:57-65`）；
  4. 群：`notice(notice_type=WEBHOOK, msg_type='markdown', extra_json_params={'url': webhook, 'atAll': False}, retry=self.retry)`，**逐个 try/except 并把错误降级为 logging.error**（`wechat.py:66-82`）；
  5. 应用内：`notice(notice_type=WWA, to_emails=…, retry=-1)`，同样降级（`wechat.py:83-90`）。
- `_init_user_alias()`（`wechat.py:92-100`）：初始化即调 `get_user_alias()`，失败只 `logging.warning`，保持空字典。
- 注意：
  - 这里用标准库 `logging`，其它模块用 `loguru`，**日志会分叉**（同一进程出现两套格式/两份 handler 配置）。
  - `retry=-1` + 每接收人一个请求：接收人越多，网关压力越大；且失败重试期间会阻塞整个 `send_msg`。
  - `WeChat` 实例是进程级单例，`webhook_alias`/`user_alias` 一旦注入不会刷新（除非重建 `ins`）。
- 调用方：`depends/libs/factory.py:19` 导入，`factory.get_wechat(...)`（`factory.py:336-338`）对外提供。

### 12.3.6 `depends/utils/tripartite/*`（5 文件）

`tripartite`（"第三方"）是一条**把本机任务发布到远端执行、并接收回执**的通道。它在安全上是本章最需要关注的信任边界，因此这里只描述架构与防御点，不给操作细节。

- `base.py`（38 行）：`TripartiteBase(access_key_id, access_key_secret)`，`cookie=''`，三个 `NotImplementedError` 钩子 `login/get_data/send_req`（`base.py:9-33`）。**纯接口，无实现**，接入方需自行子类化。
- `utils.py`（72 行）：`send_req(url, retry=5, **options)`（`utils.py:16-72`）
  - `method` 默认 `POST`；`curl_cffi.requests.request`；
  - `!res.ok` → ValueError；`res.json()['result']` 为空 → ValueError；
  - **响应码分支**（`utils.py:46-61`）：`code==10` → 取出 `result[0]['scripts']` → `lego.packages.scripts.dynamic_insertion(scripts=scripts)` 然后 `raise Exception`；`code==1` → 业务错误 ValueError；`code!=0` → 未知码 ValueError；`code==0` → 返回 `result_item.get('result')`。
  - 所有异常统一"重试 `retry` 次、每次 `sleep(1)`、最后一次 re-raise"（`utils.py:63-72`）。
  - **信任边界（重点）**：`code==10` 意味着**服务端响应体可以驱动本进程执行脚本**。当前实现没有任何签名/来源/白名单校验，`dynamic_insertion` 的沙箱能力取决于 lego 侧实现（本目录不可见）。防御建议：①对 `$submit/$report` 的响应做 HMAC/签名校验并绑定 `resource_id`；②为 `dynamic_insertion` 提供 `allowlist` + 超时 + 只读上下文；③在配置层提供"禁止远程脚本"开关（默认关），并把 `code==10` 记成审计事件而非 debug 日志。
- `server.py`（104 行）：`get_server_info(...)`（`server.py:16-62`）与 `report(...)`（`server.py:64-104`）
  - 都从环境变量读 `$fingerprint`、`$resource_kwargs`（JSON 解析失败 → warning + 空 dict）；
  - `get_server_info` 会给 fingerprint 补 `task_id`/`task_pid`（各一个 `uuid4()`）并**写回 `os.environ['$fingerprint']`**（`server.py:44-46`）——环境变量作为跨调用共享状态；
  - 请求体 `{action, resource_id, project, func, kwargs}` / `{action, resource_id, status, kwargs}`；
  - **默认 `url` 是硬编码的服务地址**（`server.py:23` 与 `server.py:71`），生产改地址必须显式传参——这是隐式配置债。
- `wechat_proxy.py`（118 行）：`get_proxy_info`/`report` 与 `server.py` 逻辑几乎逐行重复，仅默认 `url` 不同，并且一进来就 `warnings.warn(..., DeprecationWarning)`（`wechat_proxy.py:22` 与 `wechat_proxy.py:71`）声明"已被 `tripartite.server` 替代"。**属于待删除的复制品**。
- `ip.py`（430 行）：`IpZanArea(Enum)`（`ip.py:13-411`）——全国省/市 → 行政区划码的静态映射（含大量历史命名，如"襄樊市"/"襄阳市"并存、"莱芜区"、"巢湖市"等）；`name2area(name)`（`ip.py:413-417`）线性遍历，未命中返回 `None`；`dict()`/`json()`（`ip.py:419-427`）用于序列化。纯数据文件，改动风险 = 与上游供应商编码表不一致。

---

## 12.4 图像与浏览器工具

`ocr/` 负责图像输入、变换和匹配，`playwright_utils/` 封装页面交互。验证图像计算时应固定图像形状、颜色通道和坐标系，把计算误差与页面状态变化分开。

## 12.5 移动端适配

`rpc/` 将设备、模拟器和进程的生命周期封装成组件，`dp_route.py` 处理浏览器请求事件。诊断时区分设备尚未就绪、连接中断、回调异常和资源释放超时。
## 12.6 观测与数据链路

### 12.6.1 `track.py`（417 行）：轨迹采集与复用

- 全局：`lock = threading.Lock()`、`track_queue = Queue()`（`track.py:22-24`）；`put2queue`（27-28）、`iter_queue`（31-35，`while True` 空转 + `yield`）。
- `listener(filename=None, save=False, tag='default', plat='pc', min_length=100, interval=0.001, **kwargs)`（`track.py:38-79`）：
  - **`assert bool(save) != bool(filename)`**（`track.py:57`）——`-O` 下失效，属契约漏洞；
  - 起一个 daemon 线程跑 `save()` 消费队列（`track.py:60-70`）；
  - `plat='pc'` → `listen_pc(interval)`；`'android'` → `listen_android(**kwargs)`；否则 ValueError。
- `listen_android(device='/dev/input/event2', window_size=None, max_xy=None)`（`track.py:82-175`）：`adb shell getevent -lt <device>` 流式读取；正则解析 `ABS_MT_POSITION_X/Y` 与 `BTN_TOUCH DOWN/UP`；坐标乘以 `radio = 屏幕分辨率 / 输入设备最大值`（`track.py:85-114`）；`UP` 时 `put2queue(track_list.copy())` 并清空状态；`finally: process.terminate()`（`track.py:172-175`）。
  - 边界：`t != int(float(ts)*1000)` 时 `x=0; continue`（`track.py:151-154`）——X/Y 不同帧的点被丢弃；`x,y,t` 全非零才记录（`track.py:156-162`）。
- `listen_pc(interval)`（`track.py:177-216`）：依赖 `pynput`，缺失时打印带镜像源的安装提示（`track.py:179-185`），**不抛异常**；`on_move` 记录相对位移与相对时间并 `sleep(interval)`；`on_click` **翻转 `flag`**（即"点一下开始、再点一下结束"），结束时 `put2queue(res.copy())`。
- `save_data(...)`（`track.py:218-240`）：先 `data = [_ for _ in data if len(_) > min_length]` 过滤；无数据则 debug 返回；`filename` 时按 `save_mode` 写文件；否则 `save=True` 时调 `init()`。
  - **确定缺陷**：`save_mode != 'override'` 分支（`track.py:228-236`）先 `data = json.load(f)` **覆盖了入参 data**，随后 `data.extend(data)`（`track.py:234`）是**自我扩展**——新采集的轨迹丢失，文件内容翻倍。应改为 `old = json.load(f); old.extend(data)`。
- `init(track_data, file_name='track.json', index='webscraping_acquisition_platform_track_list', interval=0.001, tag='default')`（`track.py:242-291`）：无 `track_data` 时读文件；`index` 强制 `es_` 前缀；每条轨迹生成 `{uuid: md5(json), interval, track, last_x, on_delete=False, batch_id: batch_id.daily(), modify_at, tag}`（`track.py:270-282`）；`put_log(topic=index, msg=items, row_keys=['uuid'], $TOPIC=index)`（`track.py:283-290`）。**`topic` 与 `$TOPIC` 同时传**，实际生效取决于 `put_log` 的取值顺序（`depends/packages/logs.py:20-45`）。
- `get_track(distance, track_list=None, max_dis=1000, interval=0.001, sql='', min_node=100, tag=None)`（`track.py:294-410`）：
  - 默认 SQL 查 `webscraping_acquisition_platform_track_list`（**SQL 字符串拼接 `tag`/`interval`，无参数化**，`track.py:312-317`）；
  - `get_track_list()` 走 `depends.packages.db.fetch_many(sql, source='doris')`（`track.py:321-333`，`db.fetch_many` 语义见 `depends/packages/db.py:18-45`）；
  - `binary_search`（`track.py:335-358`）；
  - `get_one_track()`（`track.py:360-374`）：随机取一条，`len < min_node` 时**递归**重取（轨迹少时可能深递归 → `RecursionError`）；
  - `get_target_track()`（`track.py:376-394`）：反复取直到 `last-start >= distance`；裁剪到 `target_index+2`；以首行为原点做差值；`while _result[-2][0] >= _distance: pop()` 保证倒序裁剪；末点 x 强制对齐 `target - start_row[0]`；
  - **缓存**：`while not (track_list or G[f'$track_list_{tag}']):`（`track.py:393-402`）用 lego 全局 `G` 做进程级缓存，`lock` 保护"取数"，但 `G` 无 TTL，**进程内永不刷新**；
  - 断言与校验：`assert track_list != []`（`track.py:404`）、`distance > max_dis` → ValueError（`track.py:406-407`）。
- 复用位点：`playwright_utils/slider.py:278-300` 的 `get_track` 是**同名但不同实现**（slider 的是本地生成，track 的是从库里取样）——维护时极易混淆，建议重命名其一。

### 12.6.2 `tracking.py`（250 行）：埋点装饰器

- `TrackingConfig`（`tracking.py:15-25`）：`es_topic="es_webscraping_platform_depends_tracking_vdi"`、`topic="webscraping_platform_depends_tracking_logs"`、`enabled=True`、`default_report_mode='once'`。
- 模块级状态：`_reported_cache: set`（`tracking.py:28`）、`_reporting_flag: bool`（`tracking.py:30`）。**注释写"线程本地存储"，实际是模块全局变量**——多线程下会出现"一个线程正在上报 → 另一线程的埋点被整体跳过"的丢点。
- `_get_original_func`（`tracking.py:33-46`）：沿 `__wrapped__` 链回溯到未包装函数（与 `tracking_manager._wrap_function` 里手工设置 `wrapper.__wrapped__` 呼应，`tracking_manager.py:748`）。
- `_get_batch_id`（`tracking.py:49-59`）：优先 `lego.utils.period.BatchID.daily()`，失败回落 `datetime.date.today()` 字符串（**类型不一致：str vs 原生 batch_id**）。
- `_report_component_to_es(component_name, file_path, report_mode='once')`（`tracking.py:62-128`）：
  - 递归保护：`if _reporting_flag: return`（`tracking.py:76-78`），try 里置 True，finally 置 False（`tracking.py:126-128`）；
  - `once` 模式先查 `_reported_cache`（`tracking.py:83-89`），**先加缓存再上报**——若上报抛异常（被 `except: pass` 吞掉），该组件在**本进程内再也不会补报**；
  - 数据体 `{file_path, component_name, timestamp(ms), batch_id}`；
  - `put_log(topic=TrackingConfig.topic, msg=[data], row_keys=["file_path","component_name"], $TOPIC=es_topic)`（`tracking.py:107-118`），其中 `es_topic = TrackingConfig.es_topic or ("es_" + TrackingConfig.topic)`（`tracking.py:112`）；
  - 全链路 `except Exception: pass`（`tracking.py:120-122`）——**故障静默**，排障时无任何线索。
- `_report_to_es(func, report_mode)`（`tracking.py:130-170`）：`module.qualname` 组 `component_name`；`inspect.getfile` 失败回落 `"unknown"`；**若 qualname 含 `.`，额外上报一条"类级"埋点**（`tracking.py:163-169`）。
- `tracking(report_mode='once', enabled=None, es_topic=None)`（`tracking.py:173-260`）：
  - `is_enabled` 在**装饰时**求值（`tracking.py:197-200`）——装饰后再改 `TrackingConfig.enabled` 不会解除装饰（但 `_wrap_function` 里是运行时判断，见 `tracking_manager.py:729-731`，**两套语义并存**）；
  - **`es_topic` 参数完全未被使用**（`tracking.py:173-205` 内无引用）——装饰器文档承诺的"自定义 topic"实际无效，属于确定缺陷；
  - 同步 `wrapper`（`tracking.py:207-224`）与 `async_wrapper`（`tracking.py:226-244`）各一份，按 `inspect.iscoroutinefunction` 选择（`tracking.py:246-249`）；
  - 均为"先执行原函数、成功后上报"，上报异常一律 `except: pass`。

### 12.6.3 `tracking_manager.py`（874 行）：运行时 patch 引擎

- 类级状态（`tracking_manager.py:19-25`）：`_patched_modules`（**既存模块路径也存 `module.Class.method` 组件路径**，命名误导）、`_failed_modules`、`_logged_missing_modules`、`_silent_import_failures=True`。辅助方法 `set_silent_import_failures`（28-36）、`clear_failed_modules_cache`（38-41）。
- `patch_lego_components(components=None, class_methods=None, functions=None)`（`tracking_manager.py:43-209`）：
  - 显式传 `class_methods`/`functions` 时**直接 return**（`tracking_manager.py:57-73`），不再处理 `components`；
  - `components is None` 时用内置两份默认清单（类方法清单 `tracking_manager.py:80-142`，含大量被注释掉的"刻意不埋"条目及理由；函数清单 `tracking_manager.py:146-196`）；
  - 旧格式兼容：`components` 为字符串/元组列表，元组形式 `(path, is_class_method)`（`tracking_manager.py:197-209`）；
  - 所有 `_patch_component` 调用都包 `try/except: pass`（多处），**任何单点失败都不可见**。
- `patch_depends_components`（`tracking_manager.py:213-355`）：同构；内置清单在 `tracking_manager.py:252-330`（类方法仅 1 条 `XposedRpcDownloader.fetch`，函数为 `make_seeds`/`db_platform` 系列）。
- `_check_module_exists(module_path)`（`tracking_manager.py:358-381`）：`importlib.util.find_spec`；捕获 `ImportError/ValueError/AttributeError/ModuleNotFoundError` 后记入 `_failed_modules` 并返回 False。**注意**：`find_spec('a.b.c')` 会**先导入父包**，所以"不实际导入"的承诺只在父包已缓存时成立；父包有副作用时（如 `depends.utils.system_.proxy` 的顶层 `play('disable')`）会被触发。
- `_patch_class_all_methods(module_path, class_name, include_init=False)`（`tracking_manager.py:384-495`）：
  - `inspect.getmembers(target_class)` 遍历；`__` 开头只允许 `['__call__']`（`include_init=True` 时加 `__init__`/`__new__`）（`tracking_manager.py:423-427`）；
  - 跳过 `property`；`classmethod`/`staticmethod` 取 `__func__`；`isfunction` 直接取；`ismethod` 取 `__func__`；其它可调用对象跳过（`tracking_manager.py:436-458`）；
  - 已在 `_patched_modules` 的 `module.Class.method` 跳过（`tracking_manager.py:465-468`）；
  - 按 `iscoroutinefunction` 选 `_wrap_async_function`/`_wrap_function`，`setattr` 替换（`tracking_manager.py:470-492`）；
  - **整体包 `try/except: pass`**（`tracking_manager.py:493-495`）。
- `patch_class(class_path, include_init=False)`（`tracking_manager.py:498-527`）：去尾部 `.*`，`rsplit('.',1)` 拆模块/类名。
- `_patch_component(component_path, is_class_method=None)`（`tracking_manager.py:530-698`）：
  - `.*` → `patch_class`（`tracking_manager.py:546-548`）；
  - **自动识别启发式**：`rsplit('.',2)` 后若"倒数第二部分首字母大写"就当作 `Class.method`，否则当模块级函数（`tracking_manager.py:592-618`）。这条规则会误判：`module.ClassName`（不带方法）会被拆成 `module.Class` + 末段方法；全小写类名/全大写函数名同样会误判；
  - 若 `is_class_method=True` 但类不存在 → 回退为函数处理（`tracking_manager.py:650-656`）；
  - `classmethod` → 取 `__func__` 并保持 `is_class_method=True`（`tracking_manager.py:663-668`）；`ismethod`/`isfunction` → 置 `is_class_method=False`（实例方法，`tracking_manager.py:669-676`）；
  - 替换：有 `target_class` 则 `setattr(target_class, method_name, wrapped)`，否则 `setattr(module, func_name, wrapped)`（`tracking_manager.py:690-696`）；
  - 异常分流：`ImportError` → `_failed_modules`；其它 → `pass`（`tracking_manager.py:697-698`）。
- `_wrap_function`（`tracking_manager.py:700-757`）：
  - 处理 `classmethod` 入参（`tracking_manager.py:703-713`），记 `is_real_classmethod`；
  - `wrapper`：先调原函数（异常原样 re-raise，`tracking_manager.py:719-729`）→ 若 `TrackingConfig.enabled` 为假直接返回（**运行时开关**）→ `_report_to_es(func=original_func, report_mode=TrackingConfig.default_report_mode)`，异常静默（`tracking_manager.py:731-745`）；
  - 手工 `wrapper.__wrapped__ = original_func`（`tracking_manager.py:748`）；**只有真类方法才返回 `classmethod(wrapper)`**（`tracking_manager.py:752-756`），避免实例方法被误转成类方法。
- `_wrap_async_function`（`tracking_manager.py:760-780`）：`await` 原函数后上报；**没有检查 `TrackingConfig.enabled`**（与同步版不一致，属确定缺陷）。
- 便捷函数：`auto_patch_lego_components`（784-797）、`auto_patch_depends_components`（799-812）、`auto_patch_all_components`（814-832）、`patch_class`（834-859）；`__all__`（862-874）**包含 `tracking`/`TrackingConfig`，但本模块只是从 `tracking` import 了它们**（`tracking_manager.py:14`），因此 `from depends.utils.tracking_manager import tracking` 能工作但不是定义处。

### 12.6.4 `tracking_integration.py`（273 行）：装配入口

- `setup_tracking(enable_lego_tracking=False, enable_depends_tracking=False, lego_components=None, depends_components=None, es_topic=None, enabled=True)`（`tracking_integration.py:9-52`）：设 `TrackingConfig.enabled` / `es_topic`，再按开关调 `UnifiedTrackingManager.patch_*`。**默认两个开关都是 False**，即"显式调用 `setup_tracking()` 不会埋点"——这与 `depends/__init__.py:31-49` 的"默认全开"形成两种相反默认值，是维护时的常见困惑点。
- `DEFAULT_LEGO_COMPONENTS`（`tracking_integration.py:56-162`）：与 `tracking_manager.py:80-196` 的清单**内容重叠但不同源**（前者是"组件路径字符串列表"，后者分 class_methods/functions 两份）。两处清单需要同步维护，已出现漂移（例如 `tracking_integration` 保留了 `depends.utils.dp_route.mock_raw` 的注释残留，而 `tracking_manager.py:325` 注明"模块不存在，已移除"）。
- `DEFAULT_DEPENDS_COMPONENTS`（`tracking_integration.py:165-246`）。
- 便捷别名 `auto_patch_*`（`tracking_integration.py:249-260`）与 `__all__`（`262-273`）。

---

## 12.7 云资源与账单适配（`tecent/`）

> 这四个文件都通过 `depends.libs.factory.factory.get_tencent_client(alias=…)` 拿凭据（`depends/libs/factory.py:292-310`：从"第三方服务"资源按 `resourceTag` 查 `access_key_id/secret/region`），因此**凭据不在代码里，而在资源中心**。

### 12.7.1 `tecent/bill.py`（131 行）

- `get_pay_by_mode(client=None, client_alias=None)`（`bill.py:22-42`）：`DescribeBillSummaryByPayMode`；**`PayerUin` 与 `BeginTime/EndTime` 都是硬编码常量**（`bill.py:28-32`，且时间窗固定在某个月），作为工具函数只能在当次场景使用；异常记日志后 re-raise。
- `get_pay_by_detail(start_time, end_time, action_type="按量计费小时结", page=1, limit=300, search_data=None, …)`（`bill.py:44-71`）：`Offset=(page-1)*limit`、`NeedRecordNum=0`、`search_data` 透传；返回 `json.loads(resp.to_json_string())`（**已转成 dict 再给调用方**，与 `_get_eip` 返回字符串不一致）。
- `get_pay_by_cos(batch, cos_bucket=<硬编码桶名>, down_folder='cos_download')`（`bill.py:73-118`）——**生成器**：
  - 文件名拼 `f'<硬编码账号>-{batch去连字符}-按计费周期-明细账单.zip'`（`bill.py:100`）；
  - `get_file()`（`bill.py:74-96`）：建目录 → `factory.get_cos()`（`factory.py:312-330`，`lru_cache`）→ 最多 5 次 `download_file`，最后一次失败 re-raise；
  - `noun_zip_file()`（`bill.py:97-106`）：`extractall(down_folder)` 后返回 `namelist()`；
  - 只取 `zip_list[0]` 交给 `from_csv`（`bill.py:107-115`），**多文件 zip 只处理第一个**；
  - 生成器内 `try/except` 会 re-raise（`bill.py:116-118`），即**迭代时才暴露下载/解压错误**（对调用方而言是"延迟失败"）。
- 安全/维护提醒：`extractall` 无路径校验（zip-slip 面），虽然来源是自家 COS，仍建议加成员名过滤。

### 12.7.2 `tecent/eip.py`（89 行）

- `_get_eip(page=0, limit=100, address_ips=None, …)`（`eip.py:16-46`）：`Filters` 固定 `address-type in (WanIP, EIP)`；`address_ips` **长度 ≥100 直接 ValueError**（`eip.py:24-25`）；返回 `resp.to_json_string()` **字符串**。
- `get_eip_list_by_ips(address_ips=None, match_rules=None, try_count=5, …)`（`eip.py:49-86`）：
  - 默认 `match_rules` 用 `lego.JsonExtractor` 的 `AddressSet.$` 映射到 `{ip, eip_id, instance_id}`；
  - `address_ips` 为空直接 `[]`；
  - 双层循环：外层 `try_count` 次，内层按 100 条分批；`len(res)==len(address_ips)` 才 break，否则 `else: raise Exception(...)`（`eip.py:83-86`）；
  - **每次重试都 `res = []` 重头再来**（`eip.py:60`），大列表下成本高；分批内异常直接 re-raise（`eip.py:70-73`），使外层重试形同虚设。
- 与 `depends/utils/eip.py` 的区别：前者是**云厂商 EIP 资源查询**，后者是**采集平台代理池**，命名冲突、语义不同，务必看清 import。

### 12.7.3 `tecent/instance.py`（249 行）

- `_get_monitor_info(instances, monitor_type='cpu', monitor_key=None, period=3600, start_time=None, end_time=None, max_retry=5, …)`（`instance.py:19-68`）：`monitor_mapping` 把 `cpu/memory/wan/gpu/disk` 映射到指标名（`instance.py:30-36`）；`Namespace='QCE/CVM'`；`start_time` 默认"一个月前"的 ISO8601 +08:00；**重试耗尽后返回 None**（函数末尾无 return，`instance.py:67-68`），调用方必须处理 None。
- `_get_instance(project_ids=None, limit=100, offset=0, filters=None, …)`（`instance.py:71-95`）：`project_ids` 默认 `["1228132"]`（硬编码项目）；`factory.get_tencent_client(alias=…)` **未显式传 client 类**，依赖 factory 内部默认（`factory.py:292-310` 用 `tencent.Client`）。
- `get_instance_list(project_ids=None, match_rules=None, filters=None, …, max_iterations=1000)`（`instance.py:97-140`）：
  - 默认 `match_rules` 过滤 `OsName` 含 `Ubuntu` 的实例并只取 `InstanceId`（`instance.py:107-115`）；
  - 循环分页直到 `offset >= TotalCount`；到 `max_iterations` 只 warning（`instance.py:135-136`）；
  - `lego.JsonExtractor.extract(row_instance_data, 'TotalCount')` 直接从**字符串**里抽（`instance.py:128`）。
- `get_instance_all_monitor(instance_list, monitor_types, …)`（`instance.py:142-180`）：按 10 台一批；`DataPoints.$` 抽出 `instance_id(max_value via Rules)/values/times/monitor_type`；**`max_value` 的默认值 100 在 `factory` 里写死**（`instance.py:154`）；单批失败降级为"空 values + max_values=100"（`instance.py:167-174`），注意**降级字典的键是 `max_values`（复数）而正常路径是 `max_value`（单数）**，两者不一致，下游 `deal_monitor_data` 的过滤函数读的是 `['max_value']`（`instance.py:186-192`）→ 降级数据会在 `filter_kwargs` 场景触发 KeyError。
- `deal_monitor_data(data, filter_func=None, filter_kwargs=None)`（`instance.py:182-201`）：当未传 `filter_func` 但传了 `filter_kwargs` 时，内部定义默认过滤函数；`_data.pop('instance_id')`/`pop('monitor_type')` **会修改入参 dict**。
- `monitor(instance_list=None, monitor_types=None, filter_func=None, filter_kwargs=None, project_ids=None, no_show_keys=None)`（`instance.py:203-235`）：默认 `monitor_types=['cpu','memory','wan']`、`no_show_keys=['values','times']`；未给 `instance_list` 时按 `project_ids` 拉实例；最后按键裁剪字段。
  - **默认过滤函数的比较方向可疑**：`if v.get('max_value') and _data[key][k]['max_value'] > v.get('max_value'): flag = False`（`instance.py:190-191`）——即"超过阈值就排除"，与 `filter_kwargs={'cpu': {'max_value': 50}}`（`instance.py:238`）的"筛出高负载"直觉相反。

### 12.7.4 `tecent/play.py`（164 行）

- `get_ins_resource(project_ids=None, client=None, client_alias=None)`（`play.py:19-90`）：
  - `project_ids` 默认 `["0"]`；`get_ins_list()`（`play.py:25-57`）过滤 `instance-charge-type in (POSTPAID_BY_HOUR, SPOTPAID)`，`match_rules` 取 `instance_id/instance_name/disk_id/ip`；
  - 主流程：取实例 → **丢弃无 ip 的实例**（`play.py:73`）→ 用 IP 查 EIP（`play.py:79-80`）→ `merge_ins_resource()`（`play.py:59-71`）；
  - `merge_ins_resource` **按索引 `i` 对齐实例与 EIP**（`play.py:67`：`if i < len(eip_data)`）——顺序依赖，两边长度/顺序不一致就会错配；且两次 `ins_resource[...].update()` 分别以 `instance_id` 与 `eip_instance_id` 为键，可能产生"幽灵键"。
  - 无有效 IP 时 warning 后返回空 `defaultdict`（`play.py:74-77`）。
- `monitor_bill(batch_id='', min_notice_cost=10)`（`play.py:92-155`）：
  1. `get_ins_resource(["0","1228132"])`；
  2. 建三张反查表 `instance_check/eip_check/disk_check`，合并为 `need_check`（`play.py:96-100`）；
  3. 时间窗取"昨天整天"；`batch_id` 默认 `lego.batch_id.daily(shift=-1)`；
  4. 遍历 `get_pay_by_cos(batch=batch_id)` 的每行，按 `资源ID` 命中 → 累加 `现金支付(元)`；`开始使用时间 >= batch_id` 的额外计入 `result_days`（**字符串比较日期**，`play.py:113`）；
  5. `cash_payment` 转 float 失败则 warning + 0（`play.py:107-113`）；
  6. 命中 `result_days > min_notice_cost` 的实例进 `notice_dict`，回填 `cost/days_cost/name`（`play.py:122-132`）；
  7. 按 25 条一批调 `alert(msg=..., title='账单通知', alerts=[{'receivers': <硬编码接收人>}])`（`play.py:134-152`），单批失败只记日志。
  - 注意：`alert` 的分支判定读 `_alert.get("type")`（`depends/packages/notice.py:26-30`），而这里传入的 dict **没有 `type` 字段** → 在 `alert` 里不会命中 `slack`/`sms` 分支，等于"通知静默不发"。这是**跨模块契约不一致**，属高价值排查点。

---

## 12.8 关键数据流与状态机

### 12.8.1 EIP 切换状态机（`eip.py`）

```
[初始] --change_node()--> (平台侧: 切换中/2)
                              │
                ┌─────────────┼──────────────┬─────────────┐
                ▼             ▼              ▼             ▼
          切换成功/0      切换失败/1     清理中/3      未切换/4
                │             │              │             │
        flush 判定见下    i>2 才 break    继续轮询      继续轮询
```

`flush` 的实际判定（`eip.py:85-94`）：`切换中` → 等；`切换成功` → 若 `ip_flag` 且 **IP 已不同** 则继续等（可疑，见 12.3.3），否则返回 True；`切换失败` 且 `i>2` → break。状态值到中文的映射在 `switch_status`（`eip.py:120-136`），**未知状态返回 None** → 三个 `elif` 全不命中 → 循环继续但什么也不做（空转 30 次 × 10s）。

### 12.8.4 遥感（埋点）数据流

```
@tracking() / patch_class / auto_patch_*
   → wrapper 执行原函数
   → _report_to_es(func)
        → _get_original_func（剥 __wrapped__）
        → component_name = module.qualname (+ 类级一条)
        → _report_component_to_es
             → 递归保护(_reporting_flag) / once 缓存(_reported_cache)
             → put_log(topic, msg=[{file_path,component_name,timestamp,batch_id}],
                       row_keys=[file_path, component_name], $TOPIC=es_topic)
                  → depends.packages.storage.items2kafka → Kafka → ES(主键去重)
```

去重完全依赖 ES 主键 `(file_path, component_name)`；`once` 模式在**进程内**还有一层 `_reported_cache`。

---

## 12.9 信任边界与失败处理总览

| 边界 | 入口 | 现状 | 防御建议 |
|---|---|---|---|
| 第三方响应驱动本地执行 | `tripartite/utils.py:46-53`（`code==10` → `dynamic_insertion`） | 无签名、无白名单、无超时，仅 debug 日志 | 响应签名校验；脚本 allowlist + 沙箱 + 超时；配置默认禁用；审计日志 |
| Shell/ADB 命令拼接 | `rpc/adb_tools.py:26-59`、`rpc/utils.py:12-24`、`emulator_base.py:88-118` | f-string 拼接 + `shell=True`/`command.run`；`while True` 重试 | 改 list 形式调用；字段白名单；有界重试 + `TimeoutError` |
| 系统级配置写入 | `system_/proxy.py:96-122`（注册表）、`49-93`（networksetup）、`125-179`（nmcli） | **模块导入即 `play('disable')`**（`proxy.py:223`） | 移除导入期副作用；改环境变量显式开启；导入前备份/导入后复位 |
| 调试注入（frida/JS） | `rpc/frida_tools.py:35-102`、`rpc/emulator/__init__.py:12-45` | `-l 0.0.0.0`、`su` 提权、脚本来自配置 | 绑定 127.0.0.1；脚本哈希校验；移除 `__init__.py` 里的硬编码示例 |
| 云凭据 | `tecent/*` + `depends/libs/factory.py:292-330` | 凭据从资源中心取，不落代码（**良好**） | 保持；补 `lru_cache` 刷新策略 |
| 硬编码业务标识 | `bill.py:28-32`（PayerUin/时间窗）、`bill.py:73`（桶名）、`play.py:143`（接收人）、`tripartite/server.py:23,71`（默认服务地址） | 散落在库代码里 | 提取为函数参数或配置项，删除示例值 |
| 网络失败处理 | `depends/libs/network.py:262-268`（`retry=-1` 无限）、`adb_tools.py:50-59`、`emulator_base.py:88-105`、`memu.py:17`、`nox.py:18`、`rpc_server.py:171-180`、`curl2spider.py:210-218` | 大量"永久重试" | 全部改为有界 + 退避 + 可观测计数 |

**观察**：本目录的失败处理风格高度统一 —— "记日志 + 无限重试" 或 "记日志 + 静默吞掉"，缺少"区分可重试/不可重试"的中间态。这带来两个后果：①故障时进程不退出、也不报警；②`tracking` 侧的上报失败被 `except: pass` 完全掩埋（`tracking.py:120-122`、`tracking_manager.py:743-745`）。维护建议是引入统一的 `depends.utils.errors`（`RetryableError` / `FatalError`）并让所有重试点遵守上限。

---

## 12.10 扩展方法（写给要加功能的维护者）

1. **新增一个通知渠道**：改 `notice/_platform.py:34-43` 的枚举 + `notice()` 内的分支（当前只放行三类，`_platform.py:92-97,115-116`）；不要新建平行模块（`tripartite/wechat_proxy.py` 就是复制品的后果）。
2. **新增一个验证组件**：继承 `playwright_utils/base.py:16` 的 `UtilBase`，实现 `start/before/do/after/success`；`run()` 已把 cookie 返回和 `ErrorForRaise` 语义封装好。**不要**再写一套 `to_response` 调用。
3. **新增一个模拟器**：继承 `rpc/emulator/emulator_base.py:12` 的 `BaseEmulator`，实现 `start/quit/reboot`，然后注册进 `rpc_server.py:19-21` 的 `EMULATOR_MAPPING`（或直接用 `load_object` 路径）。
4. **新增一个埋点**：优先 `@tracking()`（`tracking.py:173`）；若要整体埋一个类，用 `patch_class('mod.Cls.*')`（`tracking_manager.py:498`）。**注意**：`tracking(es_topic=...)` 当前无效（见 12.6.2），需要自定义 topic 只能改 `TrackingConfig.es_topic`。
5. **新增 CDP 改写规则**：`DpRoute.on('request'|'response', <正则 target>, func)`（`dp_route.py:306-308`），`func` 接受 `request`（和 `response`），改 `request.url/headers/post_data/response` 或调用 `fail_request`。**务必**在回调内 try/except 并保证终态（continue 或 fail）。
6. **新增平台 API**：在 `depends/settings.py` 的 `AC_PLATFORM_API_CONFIG` 里加 tag（含 `api/method/auth`），然后 `network.ac_platform(tag=...)`；本目录的 `eip.py`/`notice/_platform.py` 都是这样接的。
7. **轨迹来源扩展**：`track.get_track(track_list=...)` 支持绕过 Doris（`track.py:404`）；或用 `track.init(track_data=...)` 直接落库（`track.py:242`）。

---

## 12.11 代表性离线推演（不执行代码，仅按源码走读）

> 声明：以下为**静态推演**，用于校准理解；未在任何环境运行。

### 推演 A：`CacheManager` 的哨兵判断

```python
cm = CacheManager(expire_time=1)     # 默认 1 秒
cm['k'] = 'v'
item = cm['k']                       # 命中，use_count=1
bool(item)                           # → True（正常）
time.sleep(2)
item2 = cm['k']                      # can_use()=False → del self['k'] → 返回 CacheItem(None,None,is_empty=True)
bool(item2)                          # → True  ← 缺陷：期望 False
item2.value                          # → None  ← 唯一可靠的判断方式
```
依据：`cache.py:21-32`、`cache.py:37-48`、`cache.py:94-107`。

### 推演 B：`flush` 的 IP 判定

设 `old_ip = A`，平台在 20 秒后把节点切到 `B`，`switch_status` 依次为 `切换中` → `切换成功`。

- 第 1 次循环：状态 `切换中` → continue；
- 第 2 次：状态 `切换成功`，`old_ip(A) != real_ip(B)` 为真 → continue（**本该返回 True**）；
- 之后状态仍为 `切换成功`，IP 一直是 `B` → 继续 continue，直到 `retry_times` 耗尽；
- 收尾：`error=True` → `raise Exception('切换代理失败')`。

若平台切到同 IP（例如节点池只有一台），则第 2 次即 `return True`。
结论：**成功/失败语义被反转**，与 `flush` 文档"是否等待 ip 变化"的意图不符（`eip.py:68-101`，尤其 91-94）。修复方向：`if ip_flag and old_ip == self.real_ip: continue`。

### 推演 D：`monitor_bill` 的通知为何可能不发

`monitor_bill` 组 `alerts=[{'receivers': <名>}]`（`play.py:143-147`）→ `alert()` 遍历时 `ntype = _alert.get("type")` 为 `None`（`depends/packages/notice.py:26-30`）→ 既不是 `'slack'` 也不是 `'sms'` → **循环体无匹配分支，函数正常返回**。调用方看不到任何异常，账单提醒静默失效。据此推断：该函数在当前 `alert` 实现下"只算不发"，需要补 `type` 字段或改调用方式。

### 推演 E：`save_mode` 非覆盖分支

```python
# 文件已有 [[0,0,0]]，本次采集 [[1,1,1]]
data = json.load(f)      # data = [[0,0,0]]  ← 入参被覆盖，新数据丢失
data.extend(data)        # data = [[0,0,0],[0,0,0]]
json.dump(data, f)       # 文件变成两条旧数据
```
依据 `track.py:228-236`。修复：`old = json.load(f); old.extend(data); data = old`。

---

## 12.12 优化候选（附证据与验证方式）

| # | 位置 | 问题 | 证据 | 建议 | 验证方式 |
|---|---|---|---|---|---|
| 1 | `system_/proxy.py:223` | 模块导入即关闭系统代理 | 顶层 `play(action='disable')` | 移入 `__main__` 或环境变量开关 | 新进程 `import depends.utils.system_.proxy` 后检查注册表/`networksetup -getwebproxy`（在隔离环境做） |
| 2 | `eip.py:91-94` | 切换成功判定疑似反转 | 条件写 `old_ip != self.real_ip → continue` | 改为 `==` 后继续等 | 用 mock 的 `ac_platform` 返回"成功+IP 已变"，断言 `flush` 在 1~2 轮内返回 True |
| 3 | `track.py:234` | 追加模式丢数据并自增 | `data.extend(data)` | 先 `old=json.load` 再 `old.extend(data)` | 单测：预置文件 1 条 + 传入 1 条 → 期望 2 条 |
| 4 | `cache.py:31-32` | `__bool__` 恒真 | `is_empty is not None` | 改 `return not self.is_empty` | 单测：空哨兵 `bool()` 为 False |
| 5 | `tracking.py:173-205` | `es_topic` 参数无效 | 函数体内无引用 | 传给 `_report_to_es` / `_report_component_to_es` | 单测：mock `put_log`，断言 `$TOPIC` 等于传入值 |
| 6 | `tracking_manager.py:760-780` | 异步 wrapper 不检查 `enabled` | 无 `TrackingConfig.enabled` 判断 | 与同步版对齐 | 单测：`enabled=False` 时 async 函数不产生 `put_log` 调用 |
| 7 | `dp_route.py:310-322` | `_request` 无回收 → 泄漏 | 只 `__setitem__` | 在 `continue_request`/`fail_request` 成功后 `pop(request_id)` | 压测：拦截 10k 请求后断言 `len(DpRoute._request) == 0` |
| 8 | `ocr/contour.py:79-97` | 逐像素 Python 循环 | 双重 `for` + `np.linalg.norm` | 向量化：`np.linalg.norm(img - bg, axis=2) < 40` + `np.where`；或 `cv2.inRange` | 同一图片对比输出 mask 的 `np.array_equal`，并测耗时 |
| 9 | `redis_monitor.py:25-41` | 全量 `keys()` + 每键 RTT，且第 36 行重复计算 | `keys()`、三次 `memory_usage` | 用 `SCAN` 分页 + `pipeline`；删掉冗余重算 | 在 10 万键测试库上对比耗时与结果一致 |
| 10 | `tecent/instance.py:167-174 vs 186-192` | 降级数据键名 `max_values` 与正常路径 `max_value` 不一致 | 两处字面量不同 | 统一为 `max_value` | 构造"监控接口抛异常"的 stub，跑 `monitor(filter_kwargs=…)` 断言不抛 KeyError |
| 11 | `play.py:143-147` + `depends/packages/notice.py:26` | `alerts` 缺 `type` 导致静默不发 | 两处源码对照 | 补 `"type": "slack"` 或改 `alert` 默认分支 | 单测：mock `factory.get_slack` 断言被调用 |
| 12 | `adb_tools.py:50-59` 等多处 | 无限重试无出口 | `while True` | 加 `max_retries` + 指数退避 + 抛 `TimeoutError` | 用不存在的 `device_name` 跑一次，断言在 N 秒内抛错 |
| 13 | `tripartite/wechat_proxy.py` 全文 | 与 `server.py` 逐行重复 | 两文件对比 | 保留 `server.py`，`wechat_proxy` 改为薄封装 + 弃用告警（现已 warn） | 静态：`diff` 两文件函数体 |
| 14 | `tracking_manager.py:19` | `_patched_modules` 语义混杂 | 同时存模块路径与 `a.b.C.m` | 拆成 `_patched_components` / `_imported_modules` | 静态阅读 + 单测断言两集合内容 |
| 15 | `depends/utils/__init__.py:8-18` | 包 `__init__` 触发重链路 | 导入即拉起 tracking/logs/factory | 改为惰性（`__getattr__`）导出 | 新进程 `import depends.utils; sys.modules` 中断言未加载 `depends.packages.logs` |

---

## 12.13 未验证事项与风险登记（区分事实与假设）

**源码事实（静态可确认）**

- `system_/proxy.py:223` 顶层执行 `play(action='disable')`。
- `track.py:234` `data.extend(data)`。
- `cache.py:31-32` `__bool__` 恒真。
- `tracking.py` 的 `es_topic` 形参未被使用；`_reporting_flag` 是模块全局而非线程本地（注释与实现不符）。
- `tracking_manager.py:760-780` 异步 wrapper 未检查 `TrackingConfig.enabled`。
- `notice/_platform.py:92-116` 只支持三类通知，枚举里其余类型会抛 ValueError。
- `tecent/instance.py` 两处 `max_value`/`max_values` 键名不一致。
- `play.py:143-147` 的 `alerts` 缺 `type`，与 `depends/packages/notice.py:26-30` 不匹配。
- `dp_route.py` 的 `_request` 只增不减；`fulfill_request` 为空实现。
- `rpc_server.py:110-143` 存在跨线程 `release()` 并被 `except RuntimeError: pass` 吞掉。
- `curl2spider.py:221-226`、`track.py:312-317` 存在字符串拼接式构造（缩进/SQL）。
- `eip.py:91-94` 的 IP 比较分支与"等待 IP 变化"的文档语义相反（**语义判断属推断**，代码字面事实明确）。

**待测假设（静态阅读无法确认，需实测）**

- 12.1.3 的循环导入链在当前解释器下是否实际成功（未导入验证）。
- `ocr/base.py:176` 的 `draw.text(..., fontScale=10)` 在目标 Pillow 版本是否抛 `TypeError`。
- `redis_monitor.client_list()` 依赖的 redis-py `CLIENT LIST` 回调在**所有**部署版本可用（本环境 grep 到 `redis 6.1.1` 有该回调，但未运行）。
- `ocr/find.py:86-88` 把 `cv2.COLOR_RGB2BGR`(=4) 当 `imdecode` flags（恰等于 `IMREAD_ANYCOLOR`）：当前"能跑"是巧合，换 OpenCV 版本常量值不变但语义仍是巧合，**未实测**。
- `ids.get_client_id()` 在容器环境（`uuid.getnode()` 返回随机值）是否能保持稳定。
- `depends/utils/system_/proxy.py` 的注册表写入在非交互会话/服务账号下是否有权限（未执行）。
- `postData`/`rawResponse` 的 base64 处理在不同 CDP 版本下的字段名兼容性（`dp_route.py:80-104`、`200-218`）。

**范围外但相关**

- `lego.packages.scripts.dynamic_insertion` 的实际沙箱强度（在 lego 包内，本章未走读）。
- `depends.packages.logs.put_log` / `storage.items2kafka` 的 topic 优先级（仅在调用处引用了签名）。

---

## 12.14 文件清单与读取进度（逐文件）

> 说明：行号为该文件总行数（`wc -l`）与本次实际读到的末行；**全部文件均已读到 EOF**。无空文件。

| # | 相对路径 | 总行数 | 已读至 | 备注 |
|---|---|---|---|---|
| 1 | `depends/utils/__init__.py` | 39 | 39 | 门面 + 彩蛋类 |
| 2 | `depends/utils/adapter.py` | 36 | 36 | |
| 3 | `depends/utils/cache.py` | 145 | 145 | |
| 4 | `depends/utils/cookies.py` | 70 | 70 | |
| 5 | `depends/utils/curl2spider.py` | 286 | 286 | `__main__` 含业务信息，未复述 |
| 6 | `depends/utils/dp_route.py` | 394 | 394 | |
| 7 | `depends/utils/eip.py` | 436 | 436 | |
| 8 | `depends/utils/ids.py` | 36 | 36 | |
| 9 | `depends/utils/notice/__init__.py` | 10 | 10 | 空实现 |
| 10 | `depends/utils/notice/_platform.py` | 173 | 173 | |
| 11 | `depends/utils/notice/wechat.py` | 100 | 100 | |
| 12 | `depends/utils/ocr/__init__.py` | 9 | 9 | 空实现 |
| 13 | `depends/utils/ocr/base.py` | 186 | 186 | |
| 14 | `depends/utils/ocr/captcha.py` | 53 | 53 | |
| 15 | `depends/utils/ocr/contour.py` | 158 | 158 | |
| 16 | `depends/utils/ocr/distance.py` | 116 | 116 | |
| 17 | `depends/utils/ocr/find.py` | 115 | 115 | |
| 18 | `depends/utils/playwright_utils/__init__.py` | 9 | 9 | 空实现 |
| 19 | `depends/utils/playwright_utils/base.py` | 142 | 142 | |
| 20 | `depends/utils/playwright_utils/slider.py` | 378 | 378 | 分 2 页读完（1-200、201-378） |
| 21 | `depends/utils/redis_monitor.py` | 60 | 60 | |
| 22 | `depends/utils/rpc/__init__.py` | 9 | 9 | 空实现 |
| 23 | `depends/utils/rpc/adb_tools.py` | 59 | 59 | |
| 24 | `depends/utils/rpc/emulator/__init__.py` | 45 | 45 | 含硬编码示例，未复述 |
| 25 | `depends/utils/rpc/emulator/emulator_base.py` | 120 | 120 | |
| 26 | `depends/utils/rpc/emulator/memu.py` | 51 | 51 | |
| 27 | `depends/utils/rpc/emulator/nox.py` | 47 | 47 | |
| 28 | `depends/utils/rpc/frida_tools.py` | 115 | 115 | |
| 29 | `depends/utils/rpc/rpc_server.py` | 231 | 231 | |
| 30 | `depends/utils/rpc/utils.py` | 28 | 28 | |
| 31 | `depends/utils/system_/__init__.py` | 10 | 10 | 空实现 |
| 32 | `depends/utils/system_/proxy.py` | 226 | 226 | 顶层副作用 |
| 33 | `depends/utils/tecent/__init__.py` | 10 | 10 | 空实现 |
| 34 | `depends/utils/tecent/bill.py` | 131 | 131 | 硬编码标识，未复述 |
| 35 | `depends/utils/tecent/eip.py` | 89 | 89 | |
| 36 | `depends/utils/tecent/instance.py` | 249 | 249 | |
| 37 | `depends/utils/tecent/play.py` | 164 | 164 | |
| 38 | `depends/utils/track.py` | 417 | 417 | 分 2 页读完（1-220、221-417） |
| 39 | `depends/utils/tracking.py` | 250 | 250 | |
| 40 | `depends/utils/tracking_integration.py` | 273 | 273 | |
| 41 | `depends/utils/tracking_manager.py` | 874 | 874 | 分 4 页读完（1-200、201-420、421-650、651-874） |
| 42 | `depends/utils/tripartite/__init__.py` | 9 | 9 | 空实现 |
| 43 | `depends/utils/tripartite/base.py` | 38 | 38 | |
| 44 | `depends/utils/tripartite/ip.py` | 430 | 430 | 分 2 页读完（1-220、221-430） |
| 45 | `depends/utils/tripartite/server.py` | 104 | 104 | 默认地址未复述 |
| 46 | `depends/utils/tripartite/utils.py` | 72 | 72 | |
| 47 | `depends/utils/tripartite/wechat_proxy.py` | 118 | 118 | |

**合计**：47 文件 / 7120 行，全部读至 EOF。

**未读完范围**：无。

**为理解调用关系而额外阅读的文件（非本章逐行范围）**

| 文件 | 读取范围 | 用途 |
|---|---|---|
| `depends/__init__.py` | 1-49 | 埋点自动装配入口 |
| `depends/libs/network.py` | 1-300 | `ac_platform` / fmt_resp / 超时阶梯 / `with_sign` |
| `depends/libs/factory.py` | 90-145、292-335 | `get_redis_db` / `get_tencent_client` / `get_cos` |
| `depends/settings.py` | 150-236 | EIP/CAPTCHA 等 tag→API 映射 |
| `depends/packages/logs.py` | 1-45 | `put_log` 签名 |
| `depends/packages/db.py` | 18-45 | `fetch_many` 语义 |
| `depends/packages/db_platform.py` | 169-181 | `query_metadata` |
| `depends/packages/storage.py` | 7-21 | 导入链 |
| `depends/packages/notice.py` | 17-45 | `alert` 的 `type` 分支 |
| `lego/utils/universal.py` | 63-90、243-262、462-500 | `iterable`/`load_object`/`result` |

**声明**：本次为只读静态走读，**未执行任何测试、未导入被测包、未访问任何外部服务、未修改仓库或安装包**；文中所有"性能/耗时/是否抛错"判断均标注为待测假设。

---

## 12.15 给维护者的三条最短结论

1. **先看 `system_/proxy.py:223`**：这行导入副作用会静默改宿主网络配置，是本章唯一"导入即造成环境变更"的地方，应优先修掉。
2. **分清三套 `eip`**：`depends/utils/eip.py`（代理池）、`depends/utils/tecent/eip.py`（云 EIP 查询）、`depends/utils/tripartite/ip.py`（行政区码表）——同名不同事，且 `Eip.flush` 的成功判定疑似反转。
3. **观测层不要信任"静默"**：`tracking` 全链路 `except: pass`、`tracking_manager` 全面 `except: pass`、`_patched_modules` 语义混杂。任何"埋点没数据"的问题，第一步不是查 ES，而是查 `put_log` 是否被调用（`tracking.py:107-118`、`tracking_manager.py:731-745`）。
