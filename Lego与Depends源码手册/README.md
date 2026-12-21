# Lego 与 Depends 源码手册

本手册面向需要理解和改进框架的维护者。`lego` 提供任务运行、事件派发、下载、解析和管道。`depends` 在这套机制上接入平台资源、队列、存储、上报和项目模板。本机安装的 `depends-swa 2.3b43` 声明依赖 `lego-swa >=2.3.beta70`，本次阅读的 Lego 版本为 `2.3b70`。[包依赖声明](<D:/envs/lego_312/Lib/site-packages/depends_swa-2.3b43.dist-info/METADATA:11>)

**第一次读，建议先读第 2 章第 8 节，再读第 11 章第 2 节。** 前者解释一件工作怎样从 `Request` 走到 `Items`，后者展示项目模板怎样接入这条链。回头读启动和调度时，就能把基础设施和已经认识的业务对象联系起来。[第 2 章](<02 Spider 生命周期与配置执行.md>) · [第 11 章](<11 Depends 模板与扩展点.md>)

**带着运行现象查手册时**，从[跨章节行为专题](跨章节行为专题.md)进入。它按一次任务的执行顺序串起 Clash、步骤切换、重试、投放断点、启动恢复和 Kafka 确认，每个问题都附有判断条件和源码入口。

## 从一个具体问题进入架构

**假设第一页返回一个商品，任务随后还要抓它的详情。哪一步决定该商品是写入存储，还是拿去构造下一次请求？** 可以顺着下面三处看。它们解释了为什么单看业务 spider 的 `config`，常常看不全执行过程。

1. **先看步骤号在哪里生效。** `DeploySpider.make_request` 从种子读 `$config` 选 `download`。`parse` 再从响应关联的请求选择 `parse`。对于非空配置列表，`load_config` 用索引对列表长度取模。假设种子里的步骤号是 `2`，`download` 只有两项，它会选中下标 `0`；同一步骤的 `parse` 选中哪项还取决于它自己的列表长度。两个列表要分别核对。[配置读取](<D:/envs/lego_312/Lib/site-packages/lego/core/spider/deploy.py:56>) · [构造请求](<D:/envs/lego_312/Lib/site-packages/lego/core/spider/deploy.py:216>) · [第 6 章的 next_step 推演](<06 种子回调与数据处理.md>)
2. **再看对象上有没有回调。** `AirSpider.on_request` 选择下载器。得到 `Response` 后，`on_parsing` 优先调用 `response.callback`，否则使用 `self.parse`。处理 `Items` 时，`on_pipline` 又会检查 `items.callback`。因此查“为什么没进我写的 parse”时，首先确认收到的对象及其回调。排查“为什么进了 parse 却没写入”则从 `Items` 和管道回调入手。[请求分派](<D:/envs/lego_312/Lib/site-packages/lego/core/spider/air.py:996>) · [管道分派](<D:/envs/lego_312/Lib/site-packages/lego/core/spider/air.py:1027>)
3. **最后看哪一层负责存储和种子确认。** 配置管道选择字符串引擎时，`load_engine` 优先找 spider 的 `items2<engine>` 方法。Depends 的 v1 模板正好在这里提供 `items2kafka`。引擎是否声明 `success` 参数也会改变框架是否代调 `items.success()`。研究重复处理时，需要分别确认写入发生在哪里、种子在哪里确认，以及这两个动作之间失败时会发生什么。[管道引擎](<D:/envs/lego_312/Lib/site-packages/lego/packages/item_pipline.py:9>) · [Depends 模板接入](<D:/envs/lego_312/Lib/site-packages/depends/templates/v1.py:189>) · [存储实现](<D:/envs/lego_312/Lib/site-packages/depends/packages/storage.py:26>)

还有一条与对象流交错的**事件链**。`STATUS.iter_events` 选择当前目标和事件类型的处理函数，检查 `match`，再依次处理返回值。`STATUS.generator` 会把布尔值转成 `FETTLE`；遇到成功、失败或终止状态，`iter_events` 产出该状态后结束本轮事件遍历。要判断会不会重试，还要接着看 Spider 在对应阶段怎样消费这个状态。这个区别能解释为什么同一个布尔返回值放到不同回调位置，不能只按 Python 的真假值推断最终结果。[事件派发](<D:/envs/lego_312/Lib/site-packages/lego/state.py:326>) · [状态对象](<D:/envs/lego_312/Lib/site-packages/lego/state.py:612>) · [Spider 生命周期](<02 Spider 生命周期与配置执行.md>)

## 十二章目录

| 章节 | 带着什么问题读 |
| --- | --- |
| [01 启动入口与运行配置](<01 启动入口与运行配置.md>) | 安装包里的 `lego` 命令和项目里的 `main.py` 各自负责什么？项目配置什么时候加载？ |
| [02 Spider 生命周期与配置执行](<02 Spider 生命周期与配置执行.md>) | 种子由谁投放和消费？哪段代码决定继续、重试、切步或结束？ |
| [03 调度与并发](<03 调度与并发.md>) | 元类如何安装钩子？任务什么时候进入 worker？关闭时谁负责回收？ |
| [04 下载器接口与实现](<04 下载器接口与实现.md>) | 不同后端如何实现 `fetch`？超时、连接复用、异常转换和资源释放有哪些差异？ |
| [05 请求、响应与队列模型](<05 请求响应与队列模型.md>) | `Request`、`Response`、`Items` 如何关联？内存队列与 Redis 队列怎样追踪处理中的种子？ |
| [06 种子、回调与数据处理](<06 种子回调与数据处理.md>) | 如何从配置选取引擎？`next_step`、`turn_page` 和管道回调的返回值流向哪里？ |
| [07 公共工具与数据库适配](<07 公共工具与数据库适配.md>) | 回调参数如何匹配？时间批次、存储适配器、调度与断点分别由谁负责？ |
| [08 路由与连接生命周期](<08 路由与连接生命周期.md>) | 控制端如何追踪连接、等待响应、处理断线？一次等待超时说明了什么？ |
| [09 Depends 配置与资源队列](<09 Depends 配置与资源队列.md>) | 资源名怎样变成客户端？单队列与队列组如何记录状态？ |
| [10 Depends 业务组件与存储](<10 Depends 业务组件与存储.md>) | 平台取数、补爬、状态上报和 Kafka 写入在哪些边界交接？ |
| [11 Depends 模板与扩展点](<11 Depends 模板与扩展点.md>) | 业务 spider 继承哪一层？v1 至 v5 之间哪些行为来自继承，哪些是当前模板覆盖？ |
| [12 Depends 工具与外部适配](<12 Depends 工具与外部适配.md>) | 缓存、埋点、通知、云资源与设备适配在哪里接入，怎样定位外部服务失败？ |

## 第一个适合动手验证的优化点

**从项目脚手架开始。** `Scripter.start_project` 读取 `settings.tmp`，对整个文本调用 `str.format`。模板同时包含待替换的 `SECRET_KEY` 和 Python 字典的字面花括号。使用本机安装的模板原文在内存中执行同样的格式化，会先触发 `KeyError`。此外，模板第 19 行引用 `datetime.timedelta`，顶部只导入了 `os` 和 `sys`。改动后的验收可以分成两个独立断言：模板能生成配置文本，以及生成的设置模块能够加载。这项改进可以离线验证，且无需测量业务流量。[生成入口](<D:/envs/lego_312/Lib/site-packages/lego/script.py:18>) · [配置模板](<D:/envs/lego_312/Lib/site-packages/lego/templates/settings.tmp:19>)

如果更关心吞吐，建议从第 2、3、4 章选定一个真实等待点，分别记录种子出队、开始 `fetch`、下载完成和管道完成的时间。只知道总耗时，很难判断应该改调度、连接复用还是写入批次。各章中的性能判断均需结合实际队列、并发设置和负载测量。

## 版本与证据

2026-11-19 核对本地 `lego_312` 安装包。Lego 有 99 个 Python 文件、37,929 行；Depends 有 80 个 Python 文件、14,468 行。合计 **179 个 Python 文件、52,397 行**，另有 9 个版本文件、脚本和模板。行数计入末尾无换行的最后一行，因此比 `wc -l` 多 3 行。按安装包和章节查找具体文件，可用[源文件导航](源文件导航.md)。

十二章由 `magpie/workbuddy/deepseek-v4.1-flash` 分模块走读后撰写。已核对各章文件清单与安装目录，并抽查模板继承、请求分派、管道选择等关键入口。章节内的离线推演和优化候选主要来自静态阅读。第 4 章额外核对了部分第三方下载库的符号；上述脚手架格式化失败经独立内存验证。业务任务、真实队列、生产服务和性能基准均未运行。源码链接指向本机环境；升级安装包后，应按类名和方法名重新核对行号。
