# 国内采集平台名下种子分组字段修改方案汇总

最后核验：2026-12-16

## 最终执行规则（2026-12-16 修订）

1. **已经配置了的种子分组不再改动**：`acq_seed_field` 非空的分组保持现状，不新增、不删除、不改别名。
2. **待命种子池不配置 `batch_id`**：`standby_seed=1` 的分组不在平台字段配置里加 `batch_id`，统一放到代码中处理。

按这两条规则重新筛选 44 个分组：

- 当前已配置：**44 个（全部）**，其中本次已补齐 10 个空配置分组，随后全部保持不修改。
- 当前为空：0 个。
- 本次补齐的待命种子池分组（Argos 品类列表、Roblox 游戏搜索、Roblox 用户信息）均未配置 `batch_id`。

各项目文件开头已加入“最终执行规则”表，覆盖下文旧建议。

## 范围

- 查询依据：国内 `sandalwood` MySQL 中 `acq_user_permission` 的 `business_type='SCHEDULE'`、`real_ower` 精确匹配本人邮箱/用户名；用 `acq_schedule_seed_r` 关联种子分组。
- 当前数据库筛选口径：名下 `acq_schedule.status='探索中'` 且种子分组 `report_seed_config.online_status=1` 的分组。
- 共 8 个项目、44 个种子分组：
  - Argos 3
  - emag 3
  - fnac 3
  - joybuy 3
  - Mercado 19
  - Rakuten 6
  - Roblox 4
  - Stockx 3

> 说明：数据库中本人名下没有 `acq_schedule.status='已上线'`、同时绑定在线种子分组的调度；实际运行态以 `探索中` 且有近期 `acq_auto_platforma_task` 的调度为准。

## 文件入口

| 项目 | 方案文件 | 分组数 |
|---|---|---:|
| Argos | [Argos.md](Argos.md) | 3 |
| emag | [emag.md](emag.md) | 3 |
| fnac | [fnac.md](fnac.md) | 3 |
| joybuy | [joybuy.md](joybuy.md) | 3 |
| Mercado | [Mercado.md](Mercado.md) | 19 |
| Rakuten | [Rakuten.md](Rakuten.md) | 6 |
| Roblox | [Roblox.md](Roblox.md) | 4 |
| Stockx | [Stockx.md](Stockx.md) | 3 |

## 分析依据

- Lego 模板渲染：`D:/envs/lego_312/Lib/site-packages/lego/core/spider/deploy.py:410-415` 会用 `response.request.seeds` 渲染 `parse.mapping`。
- 请求模板：`lego/packages/make_request.py` 的 `config2request` 使用种子渲染 `download` 配置，`errors='fill'` 缺字段会被填为空字符串。
- 种子表：来自 Doris `webscraping_seed` 下各项目 `*_base_seed_fdc` 表结构。
- 各项目仓库已核对平台 `git_url` 与本地 `D:/projects/...` 的 remote / 分支 / HEAD；主机 `10.0.0.184` 与 `1.14.197.109` 仅是同一国内 Git 服务的别名，仓库路径一致。

## 当前主要发现（已按最终规则收敛）

- **Mercado**：19 个分组全部已配置，**全部不修改**。
- **JoyBuy**：本次已补齐 SKU 详情、评论数分组，现全部已配置；`site_code`、`sku_name` 不属于种子表列，仍需代码或平台能力确认。
- **Rakuten**：6 个分组均已配置，**全部不修改**。
- **Roblox**：本次已补齐会员信息、游戏搜索、用户信息，现全部已配置；游戏搜索、用户信息未配 `batch_id`。
- **emag**：3 个分组均已配置，**全部不修改**。
- **fnac**：本次已补齐评论列表，现 3 个分组全部已配置。
- **Argos**：本次已补齐品类列表、评论详情，现 3 个分组全部已配置；品类列表未配 `batch_id`。
- **Stockx**：本次已补齐历史价格、详情页零售价，现 3 个分组全部已配置。

## 下一步

本次已通过 `getSeedFields` → `batchEditSeedField` → `getSeedFields` 回读，补齐剩余 10 个空配置分组并验证字段一致。当前 44 个分组全部已配置，后续按规则全部保持不修改；涉及非种子表列、别名常量和运行时默认字段的项，另行确认平台注入语义。
