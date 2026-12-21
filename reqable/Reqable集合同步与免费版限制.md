# Reqable 集合空间、同步与免费版限制

最后核验：2026-11-12（Reqable 3.x, Windows, 社区版账号）

## 当前信息

### 本地数据布局

| 路径 | 内容 |
| --- | --- |
| `%APPDATA%\Reqable\user\0\rest\collections` | **未登录**空间的集合树（JSON，仅 id/type/revision/树结构，不含名称与请求详情） |
| `%APPDATA%\Reqable\user\<account-hash>\rest\collections` | 登录账号空间的集合树 |
| `%APPDATA%\Reqable\user\<uid>\works\<id>` | 打开过的 Tab / 节点快照（含 name、method、url 等，是缓存不是全量） |
| `%APPDATA%\Reqable\box\data.mdb` | LMDB 主库，**全局按节点 id 存实体数据**，不按账号分区 |
| `%APPDATA%\Reqable\backup\config\<ts>.zip` | 启动时自动备份，内含 `collections`（只存树，不含实体） |

MCP 读到的是**当前生效空间**的集合树；未登录读 user/0，登录读账号空间。实体内容因 data.mdb 全局存储，两份树里出现同一 id 时都能读出内容。

### MCP 配置

`C:\Users\admin\.pi\agent\mcp.json` → `reqable`: `cmd /c "D:\Program Files\Reqable\mcp-server.exe"`（stdio，需 Reqable 桌面端运行）。工具只能在 codemode 里通过 `tools.mcp__reqable__*` 调用。

## 已验证的经验

### 1. 登录会「云端覆盖本地」，没有合并

实测（2026-11-12）：未登录空间 500 节点 / 22 集合，登录后账号空间 483 节点 / 21 集合，两者 id 交集 482 —— 同一套集合的两个版本，不是两批数据。

- 本地被改过的集合 `revision = -1`（dirty），登录后被云端旧版本覆盖
- 未改过的集合 revision 与云端相同，不受影响
- **退出登录后本地数据完整恢复**（483 → 498/500，逐 id 比对一致，0 缺失）

结论：Reqable 3.x 的同步方向是「云端 → 本地」的单向覆盖，UI 无合并选项。本地文件未被动过，退出登录即可回滚。

### 2. 社区版（免费账号）在云端空间是只读的

4 个写接口全部返回 premium 拦截（原文）：

| 工具 | 返回 |
| --- | --- |
| `collection_create` | Creating collections is a premium feature |
| `collection_folder_create` | Creating folders is a premium feature |
| `collection_api_add` | Adding API to collection is a premium feature |
| `collection_api_create` | Creating API is a premium feature |
| `collection_api_delete` | Deleting API is a premium feature |

注意 `collection_create` 在**未登录状态**调用会返回「需要登录」，但本地实际建集合成功并落盘——所以未登录空间可以建集合，账号空间不行。

定价（2026-11-12 查官方站）：社区版免费（100MB 云存储、1 台设备）；订阅版 ¥99/年（6 台设备、全部特性）。

### 3. 客户端「导入」是免费可用的替代路径

MCP 写接口被拦，但客户端 UI 导入不受此限制。

实测：把本地独有节点转成 Postman v2.1 JSON，客户端导入成功，16 条请求全部到位。

- 保真度：`method` / `url` / `body` 完全一致；`query` 会跳过原树里 `disabled` 的项
- `headers` 会被 Reqable 补上默认头（User-Agent、Accept 等），数量变多但不影响使用
- 导入结果是**新建一个集合**，不会并进原有集合
- 导入后新集合仍只读（删除请求同样返回 premium）

### 4. 合并的正确姿势（免费版唯一可行）

1. 未登录状态用 MCP 导出本地独有节点的完整定义（`collection_api_get` / `collection_folder_get`，此时可读）
2. 转成 Postman v2.1 JSON（`info.schema` 必须是 `.../v2.1.0/collection.json`）
3. 登录后客户端导入
4. 账号空间得到新集合，本地未登录空间不受影响

**必须在未登录状态导出**：一旦登录，MCP 只能读账号空间，读不到本地独有节点。

### 5. MCP 读抓包是两段式

`capture_live_filter`（type: keyword/url/host/ip/method/code/application，多条件 AND）只返回 id 数组；取内容要再调 `capture_live_get_by_id`。`capture_live_generate_curl` 直接出 Windows cmd 风格 curl（`^` 续行，cookie 已占位化）。

## 待确认

- 订阅 premium 后，`collection_api_add` 能否保留原节点 id、精确重建到指定父节点（未验证，需付费）
- 客户端手动删除/重命名在免费版是否也被拦（MCP 侧已确认拦截）
- 账号空间的云端 revision 回写策略：文件级改 `collections` 后是否会被再次覆盖（推测会，未实测）

## 来源与相关记录

- 官方定价：https://reqable.com/zh-CN/pricing/
- 官方集合文档：https://reqable.com/zh-CN/docs/rest/collection
- 3.0 云同步说明：https://reqable.com/zh-CN/blog/2025/11/04/post
- 备份快照：`%TEMP%\reqable_restore\`（含 `user0\` / `user6cd1\` 的 collections 与 sync）
- [企业微信日报提交接口](企业微信日报提交.md)
