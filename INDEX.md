# 日常记录索引

按主题保存可复用的结论；聊天过程保留在 pi 会话中。开始已有话题时，可让 AI 先读本索引和相关文件。

| 分类 | 保存内容 | 入口 |
| --- | --- | --- |
| AI | 供应商、模型、价格与使用经验 | [AI 记录](ai/README.md) |
| VPS | 服务器配置、部署、到期时间与维护 | [VPS 记录](vps/README.md) |
| 网络 | 网络配置与通用排障经验 | [网络记录](network/README.md) |
| Reqable | 抓包 MCP、集合空间、同步与免费版限制 | [Reqable 记录](reqable/README.md) |
| 采集平台 | 种子分组字段配置、QC 配置、调度与接口调用经验 | [采集平台记录](acquisition/README.md) |
| 待整理 | 暂时无法分类的信息 | [收件箱](inbox.md) |

## 具体记录

- [采集平台调度核心对象与关联关系](acquisition/采集平台调度核心对象与关联关系.md)：从调度绑定追到实际种子、执行批次和 ETL 证据。

- [Lego 与 Depends 源码手册](Lego与Depends源码手册/README.md)：12 章维护者导读和逐文件源码导航；按运行现象查阅[跨章节行为专题](Lego与Depends源码手册/跨章节行为专题.md)。

- [tent_vps](vps/tent_vps.md)：服务器信息，以及部署在上面的 Project E 告警自动处理（每天 09:30/13:30/17:30 把未处理告警改成处理中，screen 常驻 + `@reboot` 拉起）。含接口侧与部署侧已验证陷阱：完整邮箱登录、AES-CBC 密码、空数组 500、cron 不读 `.bashrc`、screen 重启失效、官方 PyPI 不通。

- [Tailscale 与 Clash Verge TUN 冲突](network/tailscale-clash-tun冲突.md)：已定位并解决。根因是 tailscaled 的 IPv6 DERP 连接被 TUN 接管（exclude-process 只管 IPv4），关 Clash 后 9ms 直连恢复。含对照实验数据、完整配置与排查命令。
- [Reqable 集合同步与免费版限制](reqable/Reqable集合同步与免费版限制.md)：登录后云端单向覆盖本地（可退出回滚）；免费账号云端空间只读，5 个 MCP 写接口全被 premium 拦；客户端导入 Postman 免费可用。含数据布局与合并的正确顺序。
- [企业微信日报提交接口](reqable/企业微信日报提交.md)：`POST doc.weixin.qq.com/formcol/answer_page`，`type=8` + `form_reply` 才是真提交（`type=11` 是拉页面）。含完整 multipart 字段表与抓包链路。
- [采集平台 QC 配置流程](acquisition/采集平台QC配置流程.md)：查 → 写 → 验证 → 上传四步，`getSeedTactic` / `verify/sql` / `batchEditSeedTactic` 三个接口，上传是全量覆盖。含字段表、SQL 占位符和 `qc_uploader.py` 脚本用法。

- [国内采集平台种子分组字段配置流程](acquisition/国内采集平台种子分组字段配置流程.md)：国内专用；`getSeedFields` → `tableInfo` → `batchEditSeedField` → 回读，已确认单分组保存与页面一致，覆盖及批量语义待验证。

- [国内种子分组字段修改方案](acquisition/国内种子分组字段修改方案/README.md)：本人名下 8 个国内项目、44 个在线种子分组的字段修改方案汇总，按项目列出需新增/保留字段、代码依据和待确认项。

- [海外采集平台种子分组字段配置流程](acquisition/海外采集平台种子分组字段配置流程.md)：海外 `/estuary` 字段配置链路；已抓到别名修改保存成功，用户确认页面保持，尚无保存后接口回读抓包。

- [海外种子分组字段修改方案](acquisition/海外种子分组字段修改方案/README.md)：本人名下 4 个海外项目、44 个种子分组的字段修改方案汇总，含 fenqile、JingDong、xiaomi、zssh。

## 常用指令

- “先读 INDEX.md 和相关记录，再讨论这个问题。”
- “把这次结论记下来，优先更新已有文件。”
- “整理 inbox.md，归入对应主题并更新索引。”
