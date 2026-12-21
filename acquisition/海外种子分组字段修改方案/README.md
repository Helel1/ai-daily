# 海外采集平台名下种子分组字段修改方案汇总

最后核验：2026-12-16

## 范围

- 查询依据：海外 `sandalwood` MySQL 的 `acq_user_permission`（`business_type='SCHEDULE'`，`real_ower` 精确匹配本人海外账号）；通过 `acq_schedule_seed_r` 关联种子分组。
- 仅保留：本人负责、`status <> '已下线'`、实际绑定种子分组的调度。
- 排除：
  - `huawei`：非本人项目
  - `PDD`：非本人项目
  - `APIServer`：服务调度，非 `seeds_group` 爬虫
  - JD 中 5 个未绑定种子分组的调度

共 4 个项目、44 个种子分组：

- fenqile：5
- JingDong：30
- xiaomi：5
- zssh：4

## 最终执行规则

1. 当前 `acq_seed_field` 非空的分组一律不修改，保持现状。
2. `standby_seed=1` 的待命种子池不配置 `batch_id`，统一放到代码中处理。
3. **`ct` 非特殊情况必须配置**：新增字段方案默认包含 `ct`；仅当种子表无 `ct` 列或平台/代码有明确特殊说明时才省略。
3. 只分析绑定种子分组的未下线调度对应 spider。
4. 2026-12-16 已通过海外平台 `getSeedFields` → `batchEditSeedField` → `getSeedFields` 回读，补齐 27 个空配置分组；不写数据库、不修改爬虫代码。

- [提示词模板](提示词模板.md)：可复用的种子分组字段检查与修改提示词。

## 文件入口

| 项目 | 方案文件 | 分组数 | 结论摘要 |
|---|---|---:|---|
| fenqile | [fenqile.md](fenqile.md) | 5 | 全部已配置，不修改 |
| JingDong | [JingDong.md](JingDong.md) | 30 | 原有 4 个已配置；本次补齐 24 个；2 个待确认/暂不修改 |
| xiaomi | [xiaomi.md](xiaomi.md) | 5 | 全部已配置，不修改 |
| zssh | [zssh.md](zssh.md) | 4 | 原有 1 个已配置；本次补齐 3 个 |

## 统计

- 原有已配置、不修改：15 个
- 本次已补齐并回读验证：27 个（JD 24 个、zssh 3 个）
- 仍为空配置、待确认：1 个（JD `SpuInfo` 当前 init 为 doris）
- 已下线、不纳入：1 个（JD `online_status=0` 的月度闲时 sku_detail 信息）
- 待命种子池空配置：1 个（JD 商智品类列表），本次补齐字段不含 `batch_id`

## 代码目录

- `D:\project_clean\fenqile`
- `D:\project_clean\JD`（仅 master 主工作树）
- `D:\project_clean\xiaomi`
- `D:\project_overseas\zssh`

## 主要发现

- **fenqile / xiaomi**：所有绑定种子分组均已配置，本次无需修改。
- **zssh**：`sku拓展`、`sku详情页`、`店铺撞库` 三个分组为空配置，分别依赖 `spu_id`/`sku_id`/`shop_id` 与 `seed_group_code`。
- **JingDong**：原有 4 个已配置；本次补齐 24 个空配置分组并回读验证；仍有 2 个待确认/暂不修改：`SpuInfo` 当前 init 为 doris、`online_status=0` 的月度闲时 sku_detail 信息。
- 本次已通过海外平台 `getSeedFields` 回读配置，并核验了 `ecommerce_jd_base_seed_fdc`、`ecommerce_cmb_mall_app_base_seed_fdc` 种子表列。

## 下一步

本次已完成 27 个空配置分组的补齐与回读验证；剩余 2 个 JD 分组待确认后再决定是否配置。已配置分组保持不动。
