# JingDong 海外采集平台种子分组字段修改方案

最后核验：2026-12-16（仅基于主工作树 `D:/project_clean/JD` 的本地代码静态分析；未修改爬虫代码、未写数据库、未调用平台保存接口、未提交 git）

## 最终执行规则（2026-12-16）

1. **已经配置了的种子分组不再改动**：`current_fields`（平台 `acq_seed_field`）非空的分组保持现状，不新增、不删除、不改别名。
2. **待命种子池不配置 `batch_id`**：`standby_seed=1` 的分组不在平台字段配置里加 `batch_id`，统一放到代码中处理。
3. **`ct` 非特殊情况必须配置**：新增字段方案默认包含 `ct`；仅当种子表无 `ct` 列或平台/代码有明确特殊说明时才省略。
3. **只分析绑定种子分组的未下线调度对应 spider**：按输入 JSON 中每个 seed 的 `schedules[].version_address` / `connector_tag` 定位代码；不分析无调度绑定的 spider。`schedule_run_flag=0` 按既有口径记为停用（非启用），仍核对代码但在动作中标注。
4. **执行结果**：2026-12-16 已通过海外平台 `getSeedFields` → `batchEditSeedField` → `getSeedFields` 回读，补齐 24 个空配置分组；未修改代码、未写数据库。2 个待确认分组未提交。

| 种子分组 | seedId | standby_seed | 配置前字段数 | 最终动作 |
| --- | --- | ---: | ---: | --- |
| 【JD】spu总销 | `2089621615076130817` | 0 | 0 | **已配置**（本次已补齐，后续不修改） |
| 【JD】常规店铺sku拓展 | `1952205550327894018` | 0 | 0 | **已配置**（本次已补齐，后续不修改） |
| 【JD】sku补爬拓展【有销量spu】 | `1988509268148080641` | 0 | 0 | **已配置**（本次已补齐，后续不修改） |
| 【JD】周度sku补爬拓展 | `1968194508840964097` | 0 | 0 | **已配置**（本次已补齐，后续不修改） |
| 【JD】日度sku拓展 | `1952210140188315650` | 0 | 7 | **不修改**（规则 1） |
| 【JD】日度sku评论详情 | `1952211480868229121` | 0 | 0 | **已配置**（本次已补齐，后续不修改） |
| 【JD】非重点闲时spu评论数 | `1967497500462534658` | 0 | 0 | **待确认/暂不修改**（当前 init 为 doris 硬编码，非 seeds_group） |
| 【JD】月度闲时sku_detail信息 | `2011714908194459651` | 0 | 0 | **已下线，不纳入**（`online_status=0`，调度停用） |
| 【JD】产品关键词种子 | `2089262311005405186` | 0 | 0 | **已配置**（本次已补齐，后续不修改） |
| 【JD】非重点闲时热卖月销销量 | `1971751064358555650` | 0 | 0 | **已配置**（本次已补齐，后续不修改） |
| 【JD】Ai搜索15日销量 | `2121070259405975554` | 0 | 0 | **已配置**（本次已补齐，后续不修改） |
| 【JD】sku价格-spu销量 | `2104863123533582337` | 0 | 0 | **已配置**（本次已补齐，后续不修改） |
| 【JD】sku属性-spu销量 | `2104862848395628546` | 0 | 0 | **已配置**（本次已补齐，后续不修改） |
| 【JD】月度闲时sku属性 | `1971752518329946113` | 0 | 0 | **已配置**（本次已补齐，后续不修改） |
| 【JD】周度优先sku评论数 | `1952206486193688578` | 0 | 0 | **已配置**（本次已补齐，后续不修改） |
| 【JD】sku评论详情产品补爬 | `1974336510070558721` | 0 | 0 | **已配置**（本次已补齐，后续不修改） |
| 【JD】三方sku15日销量 | `2113470716724244481` | 0 | 0 | **已配置**（本次已补齐，后续不修改） |
| 【JD】三方sku15日销量_补爬 | `2131311848339243010` | 0 | 0 | **已配置**（本次已补齐，后续不修改） |
| 【JD】商智品类列表 | `2109545170701193218` | 1 | 0 | **已配置**（本次已补齐，后续不修改；待命池未加 `batch_id`） |
| 【JD】JD商智商机详情 | `2109547697815490561` | 0 | 0 | **已配置**（本次已补齐，后续不修改） |
| 【JD】店铺信息 | `1952194178177241090` | 0 | 0 | **已配置**（本次已补齐，后续不修改） |
| 【JD】搜索页拓展 | `1952193160717914113` | 1 | 3 | **不修改**（规则 1） |
| 【JD】日度店铺列表遍历 | `1952210005077200897` | 1 | 5 | **不修改**（规则 1） |
| 【JD】spu评论数_补爬 | `2104467663812521985` | 0 | 0 | **已配置**（本次已补齐，后续不修改） |
| 【JD】spu评论数_公司拓展补爬 | `2122622722102456321` | 0 | 8 | **不修改**（规则 1） |
| 【JD】手机排行榜 | `2095341945890627586` | 0 | 0 | **已配置**（本次已补齐，后续不修改） |
| 【JD】sku价格-排行榜sku总评销量 | `1986316162234257410` | 0 | 0 | **已配置**（本次已补齐，后续不修改） |
| 【JD】sku属性-排行榜sku总评销量 | `1986316344761978882` | 0 | 0 | **已配置**（本次已补齐，后续不修改） |
| 【JD】spu评论数_热卖店铺搜索 | `2104464198432419841` | 0 | 0 | **已配置**（本次已补齐，后续不修改） |
| 【JD】周度重点店铺列表遍历 | `1967775630079152129` | 0 | 0 | **已配置**（本次已补齐，后续不修改） |

统计：共 30 个分组；原有 4 个已配置不修改；本次通过海外平台接口补齐 24 个空配置分组并回读验证；仍有 2 个空配置分组标注待确认/暂不修改。`standby_seed=1` 3 个（种子 19、22、23），其中种子 19 本次补齐时未加 `batch_id`。

## 仓库核对

| 项目 | 值 |
| --- | --- |
| 输入 JSON 指定仓库 | `D:/project_clean/JD`（主工作树，master） |
| 本地 remote `origin` | `https://192.168.0.11/webscraping/ecommerce/JD.git`（fetch/push 同址） |
| 平台 `git_url` | 输入 JSON 未提供；按主工作树 remote 核对 |
| 当前分支 | `master`，`git status -sb` 为 `## master...origin/master` |
| HEAD | `dece2d4699175afef6aadda3e893237b689d2411` `fix(sku): 修复 sales 分组参数 seed_group_code 与 queue_id 硬编码`（2026-12-14 13:25:14 +0800） |
| 其他 worktree | `D:/project_clean/JD-new_h5st_test`（`new_h5st_test`）、`D:/project_clean/JD-schedule-audit`（`cleanup/jd-schedule-audit`）、`D:/project_clean/JD-schedule-sku-audit`（detached）；**均未读取** |
| 工作区状态 | 有未跟踪文件：`.planning/`、`PROJECT.md`、`_tmp_joyai/`、`docs/`、`fixtures/`、`nul`、`tests/test_custom_h5st.py`、`utils/add_cookie.py`、`verify_implementation.py`；无已跟踪文件改动 |
| 暂存区 | `git diff --cached --stat` 无输出，**无 staged 文件** |
| 代码范围 | `spiders/`、`templates/jd.py`；依赖参考本机 `D:/envs/lego_overseas/Lib/site-packages/`（`PROJECT.md` 记录 lego-swa 2.4a11 / depends 2.4a26） |

### 框架级共同依赖（JD 项目）

| 依赖 | 位置 | 说明 |
| --- | --- | --- |
| `download` 按 `$config` 选模板 | `lego/core/spider/deploy.py:216-220`：`self.load_config(key="download", default={}, index=seeds.get("$config", 0))` | 种子里的 `$config` 决定使用 `download` 列表第几项；缺省为 0 |
| `download` 模板渲染 | `lego/packages/make_request.py:5-25`：`render_template(template={**config}, base=base, errors='fill', null="convert")` | `{field}` 取自种子，缺字段填空字符串，不报错 |
| `parse.mapping` 模板渲染 | `lego/core/spider/deploy.py:408-415`：`render_template(setting['mapping'], __env__['response'].request.seeds, errors="fill", null="convert")` | mapping 里的 `{field}` 同样取自**种子**，不是 parse 结果 |
| `request["x"]` / `request.seeds.get` 直读种子 | `lego/libs/network/request.py:501-510`：`return self.seeds.get(item, default)` | 代码里的 `request["frequency"]`、`response.request.seeds.get("shop_id")` 都是读种子 |
| `init.mapping` 默认值 | `depends/packages/make_seeds.py`（`seeds_group` 引擎）与 `depends/templates/v1.py` | `init.mapping` 的 `default` / `factory` 会给种子补运行时字段（如 `$config`、`page`、`score`、`aggr`、`batch_id`） |
| `batch_id` 注入 | `lego/core/spider/air.py:2336`：`seeds.setdefault('batch_id', getattr(self.ins, 'batch_id', ''))`；`depends/templates/v1.py:436-457` `get_batch_id` / `put_batch_id` | 框架会补 `batch_id`；按规则 2，待命池仍不在平台字段配置里加 `batch_id` |
| `seed_group_code` 与 `AUTO_TOPIC` | `depends/packages/public.py:223-231` `add_seed_group_code_2_items`（读 `items.request['seed_group_code']`）；`depends/packages/storage.py:169-180` `get_topic`（`es_webscraping_sgc_{seed_group_code}_{env}`） | 多数 spider `AUTO_TOPIC = True` 或 QC/Kafka 需要 `seed_group_code`，方案默认保留/新增 |
| `ct` | 平台维护列（现有 4 个已配置分组均包含 `ct`） | spider 代码基本不直接读取，属平台优先级/审计列；空配置建议中一并带上，可按平台最小化要求省略 |

> 说明：输入 JSON 未包含 `tableInfo` 候选字段元数据，本次也未查询平台或数据库。下文“是否种子表列”的判断来自代码模板、注释 SQL 与现有 `current_fields`；无法确认的列（`spu_id`、`category`、`rank_type` 等）只列入待确认，不直接写入建议 JSON。

## 范围汇总表

输入 JSON：`.tmp_overseas_plan/JingDong.json`，`seed_count = 30`，30 个分组全部覆盖。`schedule_run_flag`：1=启用，0=停用（按既有方案口径记录）。

| # | seedId | 分组名 | seed_code | standby | online | 绑定调度（id，flag） | version_address | connector_tag | 当前字段数 | 动作 |
|---:|---|---|---|---:|---:|---|---|---|---:|---|
| 1 | `2089621615076130817` | 【JD】spu总销 | JD_weekly | 0 | 1 | 【JingDong】AI购spu总销-月销-优惠券spu总销（`2127671191994585089`，1） | `spiders.sku.sku_popup_sale.V1` | `spiders.sku.sku_popup_sale.V1` | 0 | 建议新增 4 字段 |
| 2 | `1952205550327894018` | 【JD】常规店铺sku拓展 | JD_weekly | 0 | 1 | 【JingDong】sku 拓展-月销（`1661974324833800193`，0） | `spiders.sku.expand.Weekly` | `sku_expand_Weekly` | 0 | 建议新增 7 字段 |
| 3 | `1988509268148080641` | 【JD】sku补爬拓展【有销量spu】 | JD_weekly | 0 | 1 | 【JingDong】sku 拓展-月销第二轮补爬（`2112092264634986497`，0） | `spiders.sku.expand.Weekly` | `sku_expand_Weekly_Sup` | 0 | 建议新增 7 字段 |
| 4 | `1968194508840964097` | 【JD】周度sku补爬拓展 | JD_weekly | 0 | 1 | 【JingDong】sku 拓展-月销补爬（`1983410865772298242`，0） | `spiders.sku.expand.Weekly` | `sku_expand_Weekly_Sup` | 0 | 建议新增 7 字段 |
| 5 | `1952210140188315650` | 【JD】日度sku拓展 | JD_weekly | 0 | 1 | 【JingDong】sku 拓展（日度）（`1661985895258460162`，0） | `spiders.sku.expand.Daily` | `sku_expand_Daily` | 7 | 不修改 |
| 6 | `1952211480868229121` | 【JD】日度sku评论详情 | JD_weekly | 0 | 1 | 【JingDong】sku评论数-日度-月销（`2113509163689963521`，0） | `spiders.sku.comment.info.ApiInterface` | `spiders.sku.comment.info.ApiInterface` | 0 | 建议新增 6 字段 |
| 7 | `1967497500462534658` | 【JD】非重点闲时spu评论数 | JD_monthly | 0 | 1 | 【JingDong】spu评论数量-月销【闲时】（`1972178729047732225`，0） | `spiders.sku.comment.info.SpuInfo` | `sku_comment_info_SpuInfo` | 0 | 待确认/暂不修改（init 为 doris） |
| 8 | `2011714908194459651` | 【JD】月度闲时sku_detail信息 | JD_weekly | 0 | 0 | 【JingDong】【闲时】sku详细参数补爬-月销（`2014573915903930369`，0） | `spiders.sku.attribute.AttributeDetail` | `sku_attribute_AttributeDetail` | 0 | 待确认/暂不修改（分组已下线） |
| 9 | `2089262311005405186` | 【JD】产品关键词种子 | JD_weekly | 0 | 1 | 【JingDong】产品关键词id列表（spu评论数）-月销（`2089280977808592897`，1） | `spiders.sku.comment.catgory_list.JDChanpinPageSpider` | `category_list_spu_comment_count` | 0 | 建议新增 5 字段 |
| 10 | `1971751064358555650` | 【JD】非重点闲时热卖月销销量 | JD_weekly | 0 | 1 | 【JingDong】京东热卖-月销(抖音)【闲时】（`1972185371713777665`，0） | `spiders.sku.sales.HotSelling` | `spiders.sku.sales.HotSelling.Leisure` | 0 | 建议新增 5 字段 |
| 11 | `2121070259405975554` | 【JD】Ai搜索15日销量 | JD_weekly | 0 | 1 | 【JingDong】代理测试aigo_sales.WareBusinessSpider（`2123644646965166081`，0） | `spiders.sku.aigo_sales.WareBusinessSpider` | `test1111` | 0 | 建议新增 4 字段（测试调度，先确认） |
| 12 | `2104863123533582337` | 【JD】sku价格-spu销量 | JD_weekly | 0 | 1 | 【JingDong】周度sku价格月销商品补爬-月销（`1988875227949563906`，0） | `spiders.sku.price.WeeklyPriority` | `sku_price_WeeklyPriority` | 0 | 建议新增 6 字段 |
| 13 | `2104862848395628546` | 【JD】sku属性-spu销量 | JD_weekly | 0 | 1 | 【JingDong】周度sku属性补爬-月销（`1968247997684191234`，0）；【JingDong】百度测试（`2110283226452525058`，0） | `spiders.sku.attribute.WeeklyPriority`；`spiders.baidu.Baidu` | `sku_attribute_WeeklyPriority`；`spiders.baidu.Baidu` | 0 | 建议新增 6 字段（Baidu 不依赖种子字段） |
| 14 | `1971752518329946113` | 【JD】月度闲时sku属性 | JD_weekly | 0 | 1 | 【JingDong】周度sku属性补爬-月销【闲时】（`1972197341942820866`，0） | `spiders.sku.attribute.WeeklyPriority` | `sku_attribute_WeeklyPriorityLeisure` | 0 | 建议新增 6 字段 |
| 15 | `1952206486193688578` | 【JD】周度优先sku评论数 | JD_weekly | 0 | 1 | 【JingDong】周度优先sku评论数（`2082726907571945473`，0） | `spiders.sku.comment.info.WeeklyPriority` | `spiders.sku.comment.info.WeeklyPriority` | 0 | 建议新增 6 字段 |
| 16 | `1974336510070558721` | 【JD】sku评论详情产品补爬 | JD_weekly | 0 | 1 | 【JingDong】周度优先评论详情-小米补爬（`1974642066062880770`，0） | `spiders.sku.comment.detail.WeeklyPriority` | `sku_comment_detail_WeeklyPriority` | 0 | 建议新增 7 字段（含 `dead_line`） |
| 17 | `2113470716724244481` | 【JD】三方sku15日销量 | JD_weekly | 0 | 1 | 【JingDong】周度第三方15天销量-月销（`2113581304697716737`，0） | `spiders.sku.sales.ApiSalesMon` | `spiders.sku.sales.ApiSalesMon` | 0 | 建议新增 4 字段 |
| 18 | `2131311848339243010` | 【JD】三方sku15日销量_补爬 | JD_weekly | 0 | 1 | 【JingDong】周度第三方15天销量-月销-补爬（`2132293189997191170`，1） | `spiders.sku.sales.ApiSalesMon` | `spiders.sku.sales.ApiSalesMon` | 0 | 建议新增 4 字段 |
| 19 | `2109545170701193218` | 【JD】商智品类列表 | JD_weekly | 1 | 1 | 【JingDong】商智品类列表-月销（`2110708853936660482`，1） | `spiders.sz.catgory_list.SzCategoryList` | `sz.catgory_list.SzCategoryList` | 0 | 建议新增 3 字段（**不加 `batch_id`**） |
| 20 | `2109547697815490561` | 【JD】JD商智商机详情 | JD_weekly | 0 | 1 | 【JingDong】商智商机详情-月销（`2111017788461379586`，0） | `spiders.sz.rank_list.SzHotSkuList` | `sz.rank_list.SzHotSkuList` | 0 | 建议新增 4 字段 |
| 21 | `1952194178177241090` | 【JD】店铺信息 | JD_weekly | 0 | 1 | 【JingDong】店铺信息（`1661970204388167681`，0） | `spiders.shop.info.V1` | `shop_info_V1` | 0 | 建议新增 4 字段 |
| 22 | `1952193160717914113` | 【JD】搜索页拓展 | JD_monthly | 1 | 1 | 【JingDong】店铺搜索（月度）（`1684759740305494018`，1） | `spiders.shop.search.V1` | `shop_search_V1` | 3 | 不修改 |
| 23 | `1952210005077200897` | 【JD】日度店铺列表遍历 | JD_weekly | 1 | 1 | 【JingDong】店铺遍历（日度）（`1717734842126946305`，1） | `spiders.shop.traverse.Daily` | `shop_traverse_Daily` | 5 | 不修改 |
| 24 | `2104467663812521985` | 【JD】spu评论数_补爬 | JD_monthly | 0 | 1 | 【JingDong】总销-月销-AI购spu总评补爬（`2118244919314599937`，0）；【JingDong】总销-月销-京东京造spu总评补爬（`2123730504425082882`，0）；【JingDong】总销-月销-优惠券spu总销补爬（`2123728256728674305`，0） | `spiders.sku.aigo_spu_comment.V1`；`spiders.sku.comment.info.WeeklySpu`；`spiders.sku.sku_popup_sale.V1` | `spiders.sku.aigo_spu_comment.V1`；`spiders.sku.comment.info.WeeklySpu`；`spiders.sku.sku_popup_sale.V1` | 0 | 建议新增 6 字段（多 spider 合并） |
| 25 | `2122622722102456321` | 【JD】spu评论数_公司拓展补爬 | JD_monthly | 0 | 1 | 【JingDong】总销-月销-AI购spu总评补爬-第二波（`2123731044131344386`，1）；【JingDong】总销-月销-京东京造spu总评补爬-第二波（`2123731268838731778`，0）；【JingDong】总销-月销-优惠券spu总销补爬-第二波（`2123731198636920833`，0） | 同种子 24 | 同种子 24 | 8 | 不修改 |
| 26 | `2095341945890627586` | 【JD】手机排行榜 | JD_weekly | 0 | 1 | 【JingDong】手机排行榜列表-月销（`2095351662934994946`，1） | `spiders.rank_list.RankList` | `spiders.rank_list.RankList` | 0 | 建议新增 4 字段 |
| 27 | `1986316162234257410` | 【JD】sku价格-排行榜sku总评销量 | JD_weekly | 0 | 1 | 【JingDong】排行榜sku价格补爬-月销（`2097597652424761346`，0） | `spiders.sku.price.WeeklyPriority` | `sku_price_WeeklyPriority` | 0 | 建议新增 6 字段 |
| 28 | `1986316344761978882` | 【JD】sku属性-排行榜sku总评销量 | JD_weekly | 0 | 1 | 【JingDong】排行榜sku属性补爬-月销（`2097597873314275329`，0） | `spiders.sku.attribute.WeeklyPriority` | `sku_attribute_WeeklyPriority` | 0 | 建议新增 6 字段 |
| 29 | `2104464198432419841` | 【JD】spu评论数_热卖店铺搜索 | JD_monthly | 0 | 1 | 【JingDong】热卖搜索（spu评论数）-月销（`2104857622892285953`，1） | `spiders.shop.pc_search_sales.PcSearchSales` | `category_list_spu_comment_count` | 0 | 建议新增 5 字段 |
| 30 | `1967775630079152129` | 【JD】周度重点店铺列表遍历 | JD_weekly | 0 | 1 | 【JingDong】重点店铺遍历-月销（`1967841873813426178`，1） | `spiders.shop.traverse.WeeklyNormal` | `shop_traverse_WeeklyPriority` | 0 | 建议新增 6 字段 |

### 调度 spider 覆盖情况

| version_address | 文件/类 | 是否存在 | 绑定分组 |
| --- | --- | --- | --- |
| `spiders.sku.sku_popup_sale.V1` | `spiders/sku/sku_popup_sale.py:40` `class V1(jd.V1)` | 是 | 1、24、25 |
| `spiders.sku.expand.Weekly` | `spiders/sku/expand.py:1559` `class Weekly(V2)` | 是 | 2、3、4 |
| `spiders.sku.expand.Daily` | `spiders/sku/expand.py:1523` `class Daily(V2)` | 是 | 5 |
| `spiders.sku.comment.info.ApiInterface` | `spiders/sku/comment/info.py:2717` `class ApiInterface(jd.V1)` | 是 | 6 |
| `spiders.sku.comment.info.SpuInfo` | `spiders/sku/comment/info.py:3195` `class SpuInfo(jd.V1)` | 是 | 7 |
| `spiders.sku.attribute.AttributeDetail` | `spiders/sku/attribute.py:1351` `class AttributeDetail(jd.V1)` | 是 | 8 |
| `spiders.sku.comment.catgory_list.JDChanpinPageSpider` | `spiders/sku/comment/catgory_list.py:225` `class JDChanpinPageSpider(JDChanpinSpider)` | 是 | 9 |
| `spiders.sku.sales.HotSelling` | `spiders/sku/sales.py:22` `class HotSelling(jd.V1)` | 是 | 10 |
| `spiders.sku.aigo_sales.WareBusinessSpider` | `spiders/sku/aigo_sales.py:41` `class WareBusinessSpider(jd.V1)` | 是 | 11 |
| `spiders.sku.price.WeeklyPriority` | `spiders/sku/price.py:631` `class WeeklyPriority(price_single.PriceBase)` | 是 | 12、27 |
| `spiders.sku.attribute.WeeklyPriority` | `spiders/sku/attribute.py:1595` `class WeeklyPriority(PC)` | 是 | 13、14、28 |
| `spiders.baidu.Baidu` | `spiders/baidu.py:10` `class Baidu(BasicSpiderTemplates)` | 是 | 13（不依赖种子字段） |
| `spiders.sku.comment.info.WeeklyPriority` | `spiders/sku/comment/info.py:2296` `class WeeklyPriority(V1)` | 是 | 15 |
| `spiders.sku.comment.detail.WeeklyPriority` | `spiders/sku/comment/detail.py:402` `class WeeklyPriority(PC)` | 是 | 16 |
| `spiders.sku.sales.ApiSalesMon` | `spiders/sku/sales.py:549` `class ApiSalesMon(jd.V1)` | 是 | 17、18 |
| `spiders.sz.catgory_list.SzCategoryList` | `spiders/sz/catgory_list.py:28` `class SzCategoryList(jd.V1)` | 是 | 19 |
| `spiders.sz.rank_list.SzHotSkuList` | `spiders/sz/rank_list.py:25` `class SzHotSkuList(jd.V1)` | 是 | 20 |
| `spiders.shop.info.V1` | `spiders/shop/info.py:19` `class V1(jd.V1)` | 是 | 21 |
| `spiders.shop.search.V1` | `spiders/shop/search.py:14` `class V1(jd.V1)` | 是 | 22 |
| `spiders.shop.traverse.Daily` | `spiders/shop/traverse.py:788` `class Daily(PCNew)` | 是 | 23 |
| `spiders.sku.aigo_spu_comment.V1` | `spiders/sku/aigo_spu_comment.py:35` `class V1(jd.V1)` | 是 | 24、25 |
| `spiders.sku.comment.info.WeeklySpu` | `spiders/sku/comment/info.py:2429` `class WeeklySpu(jd.V1)` | 是 | 24、25 |
| `spiders.rank_list.RankList` | `spiders/rank_list.py:18` `class RankList(jd.V1)` | 是 | 26 |
| `spiders.shop.pc_search_sales.PcSearchSales` | `spiders/shop/pc_search_sales.py:71` `class PcSearchSales(jd.V1)` | 是 | 29 |
| `spiders.shop.traverse.WeeklyNormal` | `spiders/shop/traverse.py:827` `class WeeklyNormal(PCNew)` | 是 | 30 |

> `connector_tag` 在仓库代码中未出现（属平台侧调度/连接器标识）；本方案只按 `version_address` 定位 spider，并记录 `connector_tag` 供平台核对。

## 分组详情

### 1. 【JD】spu总销

- seedId：`2089621615076130817`；seed_code：`JD_weekly`；`standby_seed=0`；`online_status=1`
- 调度：`【JingDong】AI购spu总销-月销-优惠券spu总销`（`2127671191994585089`，`schedule_run_flag=1`，`version_address=spiders.sku.sku_popup_sale.V1`，`connector_tag=spiders.sku.sku_popup_sale.V1`）
- 对应代码：`spiders/sku/sku_popup_sale.py:40` `class V1(jd.V1)`
- 输出表：`webscraping_ecommerce_jd_sales_weekly`（`spiders/sku/sku_popup_sale.py:162`）

#### 当前配置

```json
[]
```

#### 建议 fields JSON

```json
{
  "fields": [
    {"fieldName": "sku_id", "fieldAliasName": ""},
    {"fieldName": "ct", "fieldAliasName": ""},
    {"fieldName": "seed_group_code", "fieldAliasName": ""},
    {"fieldName": "batch_id", "fieldAliasName": ""}
  ]
}
```

#### 逐项动作

| 字段 | 代码中的性质 | 动作 | 说明 |
| --- | --- | --- | --- |
| `sku_id` | 种子业务字段 | **新增** | download 参数 `popup_ad_sku` 与 parse mapping `seed_sku_id` 都读 `{sku_id}` |
| `ct` | 平台维护列 | **新增** | 现有已配置分组均带 `ct`，spider 不直接读取；可按平台最小化要求省略 |
| `seed_group_code` | 框架/QC 字段 | **新增** | `qc_record` 上报 `seed_group_code`；`AUTO_TOPIC=True` |
| `batch_id` | 批次字段 | **新增** | parse mapping `batch_id` 读 `{batch_id}`，QC 上报 `batch_id` |
| `$config` | 运行时字段 | **不新增** | 该 spider 无 `$config` 分支；`download` 只有 1 项，默认 index 0 |
| `add_token` | 代码常量 | **不新增** | 模板写死 `{{SECRET_...}}` 占位符，不是种子表字段 |

#### 修改原因

当前空配置会让 download 的 `popup_ad_sku` 和 parse mapping 的 `seed_sku_id` 渲染为空字符串；`batch_id`、`seed_group_code` 在 QC 中取不到。建议补齐上述 4 个字段。

#### 代码依据

- `spiders/sku/sku_popup_sale.py:48-60`：`init` 使用 `seeds_group`，`mapping` 为空。
- `spiders/sku/sku_popup_sale.py:66-68`：`"params": {"popup_ad_sku": "{sku_id}", "addToken": "1&bd_vid=wdv32r3d4ujwe01&ylabtest=5&ad_od=1&uabt=1009_16954_1_0&cu=true&utm_source=tx-mp&utm_medium=cpc&utm_campaign=t_262767352_txmp&utm_term=11644510634_0_c07c22f671da2be840ad0094a5960636&wxMpInfo=%7B%22cpsWxUnionId%22%3A%22oCwKwuKH3fpNnlzoV4MZLpCfbwx8%22%7D&wxAppName=jd&wx_sdk_uid=b0N3S3d1S0gzZnBObmx6b1Y0TVpMcENmYnd4OA%3D%3D-yh8rylav"}`。
- `spiders/sku/sku_popup_sale.py:150-152`：`"seed_sku_id": {"default": "{sku_id}"}`、`"batch_id": {"default": "{batch_id}"}`。
- `spiders/sku/sku_popup_sale.py:170-180`：`qc_record` 读取 `seeds.get("sku_id")`、`seeds.get("batch_id")`、`seeds.get("seed_group_code")`。
- `spiders/sku/sku_popup_sale.py:44`：`AUTO_TOPIC = True`。

#### 待确认事项

- `ct` 是否必须配置：当前无代码读取，仅按现有分组惯例建议。
- 种子表列元数据未核验；`sku_id`、`ct`、`seed_group_code`、`batch_id` 均有现有分组/代码证据，风险低。

### 2. 【JD】常规店铺sku拓展

- seedId：`1952205550327894018`；seed_code：`JD_weekly`；`standby_seed=0`；`online_status=1`
- 调度：`【JingDong】sku 拓展-月销`（`1661974324833800193`，`schedule_run_flag=0` 停用，`version_address=spiders.sku.expand.Weekly`，`connector_tag=sku_expand_Weekly`）
- 对应代码：`spiders/sku/expand.py:1559` `class Weekly(V2)`；基类 `spiders/sku/expand.py:370` `class V2(jd.V1)`
- 输出表：`webscraping_ecommerce_jd_spu_info_weekly_v2`（`spiders/sku/expand.py:1627` `self.Tables.spu_info`）

#### 当前配置

```json
[]
```

#### 建议 fields JSON

```json
{
  "fields": [
    {"fieldName": "sku_id", "fieldAliasName": ""},
    {"fieldName": "ct", "fieldAliasName": ""},
    {"fieldName": "seed_group_code", "fieldAliasName": ""},
    {"fieldName": "frequency", "fieldAliasName": ""},
    {"fieldName": "swa_level", "fieldAliasName": ""},
    {"fieldName": "shop_id", "fieldAliasName": ""},
    {"fieldName": "batch_id", "fieldAliasName": ""}
  ]
}
```

#### 逐项动作

| 字段 | 代码中的性质 | 动作 | 说明 |
| --- | --- | --- | --- |
| `sku_id` | 种子业务字段 | **新增** | `download` 多处 `{sku_id}`；`init.mapping` 转 `int` |
| `ct` | 平台维护列 | **新增** | 与同 spider 已配置的种子 5 保持一致 |
| `seed_group_code` | 种子/框架字段 | **新增** | V2 parse mapping 模板 `{seed_group_code}`；`_parse` 直接读 `response.request["seed_group_code"]` |
| `frequency` | 种子字段 | **新增** | V2 parse mapping `{frequency}`；`_parse` 直接读 `response.request["frequency"]` |
| `swa_level` | 种子字段 | **新增** | V2 多个 parse mapping `{swa_level}`；`reader_kwargs` 指定 `swa_level` 为 str |
| `shop_id` | 种子字段 | **新增** | `_app_parse` 兜底 `seed.get("shop_id")`；同 spider 种子 5 已配置 |
| `batch_id` | 批次字段 | **新增** | pipeline `row_keys` 含 `batch_id`；同 spider 种子 5 已配置 |
| `$config` | 运行时字段 | **不新增** | `init.mapping` 默认 `0` |
| `product_attribute_detail` | 运行时字段 | **不新增** | 代码作为可选前置结果读取；由前序解析 `put_seeds` 注入，不是初始种子必需列 |

#### 修改原因

空配置会导致 V2 各 parse mapping 中的 `{frequency}`、`{swa_level}`、`{seed_group_code}` 全部渲染为空，`_parse` 直接读取这些 key 也会得到 `None`；`shop_id` 在部分解析分支取不到响应店铺时依赖种子兜底。建议与种子 5（已配置 7 字段）保持一致。

#### 代码依据

- `spiders/sku/expand.py:1575-1586`：Weekly `init` 使用 `seeds_group`，`mapping` 为 `$config` 默认 `0`、`sku_id` 转 `int`，`reader_kwargs` 指定 `swa_level`。
- `spiders/sku/expand.py:452-454`、`:470-472`、`:478-480`、`:501-504`、`:510-512`、`:518-520`：parse mapping 反复使用 `{seed_group_code}`、`{swa_level}`、`{frequency}`。
- `spiders/sku/expand.py:203-207`、`:894-898`、`:1013-1018`：解析结果直接读取 `response.request["frequency"]`、`["swa_level"]`、`["seed_group_code"]`。
- `spiders/sku/expand.py:290`：`i["shop_id"] = seed.get("shop_id")`（响应未解析到店铺时的兜底）。
- `spiders/sku/expand.py:525-607`：download 列表 URL/params/Cookie 使用 `{sku_id}`。
- `spiders/sku/expand.py:1624-1633`：pipeline `row_keys` 为 `["batch_id", "frequency", "sku_id"]`。

#### 待确认事项

- `connector_tag=sku_expand_Weekly` 在仓库代码中无对应标识，属平台连接器配置；不影响字段结论。
- 调度 `schedule_run_flag=0`（停用），本方案为启用前预案。

### 3. 【JD】sku补爬拓展【有销量spu】

- seedId：`1988509268148080641`；seed_code：`JD_weekly`；`standby_seed=0`；`online_status=1`
- 调度：`【JingDong】sku 拓展-月销第二轮补爬`（`2112092264634986497`，`schedule_run_flag=0` 停用，`version_address=spiders.sku.expand.Weekly`，`connector_tag=sku_expand_Weekly_Sup`）
- 对应代码：`spiders/sku/expand.py:1559` `class Weekly(V2)`（同种子 2）

#### 当前配置

```json
[]
```

#### 建议 fields JSON

```json
{
  "fields": [
    {"fieldName": "sku_id", "fieldAliasName": ""},
    {"fieldName": "ct", "fieldAliasName": ""},
    {"fieldName": "seed_group_code", "fieldAliasName": ""},
    {"fieldName": "frequency", "fieldAliasName": ""},
    {"fieldName": "swa_level", "fieldAliasName": ""},
    {"fieldName": "shop_id", "fieldAliasName": ""},
    {"fieldName": "batch_id", "fieldAliasName": ""}
  ]
}
```

#### 逐项动作

| 字段 | 动作 | 说明 |
| --- | --- | --- |
| `sku_id` | **新增** | download 模板与 `init.mapping` 必需 |
| `ct` | **新增** | 与种子 5 一致 |
| `seed_group_code` | **新增** | parse mapping 与直接读取 |
| `frequency` | **新增** | parse mapping 与直接读取 |
| `swa_level` | **新增** | parse mapping 与 `reader_kwargs` |
| `shop_id` | **新增** | 解析兜底；与种子 5 一致 |
| `batch_id` | **新增** | pipeline `row_keys` |
| `$config` | **不新增** | init 默认 `0` |
| `product_attribute_detail` | **不新增** | 运行时可选字段 |

#### 修改原因

与种子 2 共用 `expand.Weekly`，字段依赖完全一致；仅 `connector_tag` 不同（`sku_expand_Weekly_Sup`），不影响 spider 侧字段需求。

#### 代码依据

- 同种子 2：`spiders/sku/expand.py:1575-1586`（init）、`:452-520`（parse mapping 模板）、`:203-207`（直接读取）、`:290`（shop_id 兜底）、`:525-607`（download `{sku_id}`）、`:1624-1633`（pipeline）。
- 同 spider 已配置样例：种子 5 `current_fields` 含 `sku_id`、`ct`、`seed_group_code`、`frequency`、`swa_level`、`shop_id`、`batch_id`。

#### 待确认事项

- `connector_tag=sku_expand_Weekly_Sup` 未在仓库出现；补爬连接器是否在平台侧额外注入字段，需平台确认。
- 调度 `schedule_run_flag=0`（停用）。

### 4. 【JD】周度sku补爬拓展

- seedId：`1968194508840964097`；seed_code：`JD_weekly`；`standby_seed=0`；`online_status=1`
- 调度：`【JingDong】sku 拓展-月销补爬`（`1983410865772298242`，`schedule_run_flag=0` 停用，`version_address=spiders.sku.expand.Weekly`，`connector_tag=sku_expand_Weekly_Sup`）
- 对应代码：`spiders/sku/expand.py:1559` `class Weekly(V2)`（同种子 2）

#### 当前配置

```json
[]
```

#### 建议 fields JSON

```json
{
  "fields": [
    {"fieldName": "sku_id", "fieldAliasName": ""},
    {"fieldName": "ct", "fieldAliasName": ""},
    {"fieldName": "seed_group_code", "fieldAliasName": ""},
    {"fieldName": "frequency", "fieldAliasName": ""},
    {"fieldName": "swa_level", "fieldAliasName": ""},
    {"fieldName": "shop_id", "fieldAliasName": ""},
    {"fieldName": "batch_id", "fieldAliasName": ""}
  ]
}
```

#### 逐项动作

| 字段 | 动作 | 说明 |
| --- | --- | --- |
| `sku_id` | **新增** | download 模板与 `init.mapping` 必需 |
| `ct` | **新增** | 与种子 5 一致 |
| `seed_group_code` | **新增** | parse mapping 与直接读取 |
| `frequency` | **新增** | parse mapping 与直接读取 |
| `swa_level` | **新增** | parse mapping 与 `reader_kwargs` |
| `shop_id` | **新增** | 解析兜底；与种子 5 一致 |
| `batch_id` | **新增** | pipeline `row_keys` |
| `$config` | **不新增** | init 默认 `0` |
| `product_attribute_detail` | **不新增** | 运行时可选字段 |

#### 修改原因

与种子 2、3 共用 `expand.Weekly`；当前空配置与代码模板/直接读取不匹配，建议补齐 7 字段。

#### 代码依据

- 同种子 2：`spiders/sku/expand.py:1575-1586`、`:452-520`、`:203-207`、`:290`、`:525-607`、`:1624-1633`。
- `spiders/sku/expand.py:1559-1563`：`class Weekly(V2)`、`AUTO_TOPIC = True`。

#### 待确认事项

- `connector_tag=sku_expand_Weekly_Sup` 平台侧语义待确认。
- 调度 `schedule_run_flag=0`（停用）。

### 5. 【JD】日度sku拓展

- seedId：`1952210140188315650`；seed_code：`JD_weekly`；`standby_seed=0`；`online_status=1`
- 调度：`【JingDong】sku 拓展（日度）`（`1661985895258460162`，`schedule_run_flag=0` 停用，`version_address=spiders.sku.expand.Daily`，`connector_tag=sku_expand_Daily`）
- 对应代码：`spiders/sku/expand.py:1523` `class Daily(V2)`
- 输出表：`webscraping_ecommerce_jd_spu_info_daily`（`spiders/sku/expand.py:1549`）

#### 当前配置

```json
[
  {"fieldName": "sku_id", "fieldAliasName": ""},
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": "seed_group_code"},
  {"fieldName": "frequency", "fieldAliasName": ""},
  {"fieldName": "swa_level", "fieldAliasName": ""},
  {"fieldName": "shop_id", "fieldAliasName": ""},
  {"fieldName": "batch_id", "fieldAliasName": ""}
]
```

#### 建议 fields JSON

**不需要**（`current_fields` 非空，按规则 1 保持现状，不新增、不删除、不改别名）。

#### 逐项动作

| 字段 | 动作 | 说明 |
| --- | --- | --- |
| `sku_id` | **不修改** | download 模板与 `init.mapping` 必需 |
| `ct` | **不修改** | 平台维护列 |
| `seed_group_code` | **不修改** | 已有别名 `seed_group_code`；`parse.mapping` 与 `AUTO_TOPIC` 需要 |
| `frequency` | **不修改** | parse mapping `{frequency}` |
| `swa_level` | **不修改** | parse mapping `{swa_level}` |
| `shop_id` | **不修改** | 解析兜底 |
| `batch_id` | **不修改** | pipeline `row_keys` |
| `$config` | **不新增** | init 默认 `0` |
| `product_attribute_detail` | **不新增** | 运行时可选字段 |

#### 修改原因

该分组是海外采集平台抓包验证过的样例分组，现有 7 字段与 `expand.Daily` 的代码依赖一致；按规则 1 保持原样。

#### 代码依据

- `spiders/sku/expand.py:1533-1545`：Daily `init` 使用 `seeds_group`，`mapping` 为 `$config` 默认 `0`、`sku_id` 转 `int`，`reader_kwargs` 指定 `swa_level`。
- `spiders/sku/expand.py:452-520`、`:203-207`、`:290`：parse mapping 与直接读取依赖 `seed_group_code`、`swa_level`、`frequency`、`shop_id`。
- `spiders/sku/expand.py:1546-1554`：pipeline `row_keys` 含 `batch_id`、`frequency`、`sku_id`。
- 平台样例：`acquisition/海外采集平台种子分组字段配置流程.md` 记录的 `getSeedFields` 返回 7 字段。

#### 待确认事项

- 无需修改；`acquisition/海外采集平台种子分组字段配置流程.md` 已记录该分组别名保存成功，保存后接口回读仍待补抓包。

### 6. 【JD】日度sku评论详情

- seedId：`1952211480868229121`；seed_code：`JD_weekly`；`standby_seed=0`；`online_status=1`
- 调度：`【JingDong】sku评论数-日度-月销`（`2113509163689963521`，`schedule_run_flag=0` 停用，`version_address=spiders.sku.comment.info.ApiInterface`，`connector_tag=spiders.sku.comment.info.ApiInterface`）
- 对应代码：`spiders/sku/comment/info.py:2717` `class ApiInterface(jd.V1)`
- 输出表：`webscraping_ecommerce_jd_sku_comment_detail_info_v2` 等（`spiders/sku/comment/info.py:3067` 等 pipeline）

#### 当前配置

```json
[]
```

#### 建议 fields JSON

```json
{
  "fields": [
    {"fieldName": "sku_id", "fieldAliasName": ""},
    {"fieldName": "ct", "fieldAliasName": ""},
    {"fieldName": "seed_group_code", "fieldAliasName": ""},
    {"fieldName": "frequency", "fieldAliasName": ""},
    {"fieldName": "swa_level", "fieldAliasName": ""},
    {"fieldName": "batch_id", "fieldAliasName": ""}
  ]
}
```

#### 逐项动作

| 字段 | 代码中的性质 | 动作 | 说明 |
| --- | --- | --- | --- |
| `sku_id` | 种子业务字段 | **新增** | download 3 个接口 params/json 都使用 `{sku_id}`；init 转 `int` |
| `ct` | 平台维护列 | **新增** | 现有分组惯例 |
| `seed_group_code` | 框架/QC 字段 | **新增** | `AUTO_TOPIC=True`；`record_qc`/`_record_qc` 上报 `seed_group_code` |
| `frequency` | 种子字段 | **新增** | parse mapping 多个分支 `{frequency}` |
| `swa_level` | 种子字段 | **新增** | parse mapping 多个分支 `{swa_level}` |
| `batch_id` | 批次字段 | **新增** | pipeline `row_keys` 含 `batch_id`；QC 使用 `self.batch_id` |
| `page` | 运行时字段（非表列） | **不新增** | `init.mapping` 默认 `page=1`，模板 `{page}` 可直接渲染 |
| `$config` | 运行时字段 | **不新增** | 缺省 0 时选 `download[0]`，`_is_success` 有 `seeds.get("$config", 0)` 兜底；若平台需切换接口另行确认 |

#### 修改原因

空配置会让三个下载接口的 `itemId`/`skuid`/`sku_id`、`page` 之外的关键字段 `sku_id` 为空，parse mapping 的 `frequency`/`swa_level` 为空；QC 也取不到 `seed_group_code`。

#### 代码依据

- `spiders/sku/comment/info.py:2727-2734`：`init` 使用 `seeds_group`，`mapping` 为 `sku_id` 转 `int`、`page` 默认 `1`。
- `spiders/sku/comment/info.py:2769-2774`、`:2782-2786`、`:2808-2813`：download 3 个接口使用 `{sku_id}`、`{page}`。
- `spiders/sku/comment/info.py:2831-2834`、`:3001-3004`：parse mapping 使用 `{frequency}`、`{swa_level}`、`{sku_id}`。
- `spiders/sku/comment/info.py:3070-3071`：`_is_success` 用 `seeds.get("$config", 0)` 判分支（缺省 0）。
- `spiders/sku/comment/info.py:3153-3154`、`:3164-3177`：QC 读取 `score`、`page`、`seed_group_code`、`batch_id`。
- `spiders/sku/comment/info.py:2718`：`AUTO_TOPIC = True`。

#### 待确认事项

- `page` 为 `init.mapping` 默认的非表列运行时字段，不写入平台字段配置；`$config` 是否由平台 `GLOBAL_CONFIG_ID` 覆盖需按实际调度确认。
- 调度 `schedule_run_flag=0`（停用）。

### 7. 【JD】非重点闲时spu评论数

- seedId：`1967497500462534658`；seed_code：`JD_monthly`；`standby_seed=0`；`online_status=1`
- 调度：`【JingDong】spu评论数量-月销【闲时】`（`1972178729047732225`，`schedule_run_flag=0` 停用，`version_address=spiders.sku.comment.info.SpuInfo`，`connector_tag=sku_comment_info_SpuInfo`）
- 对应代码：`spiders/sku/comment/info.py:3195` `class SpuInfo(jd.V1)`

#### 当前配置

```json
[]
```

#### 建议 fields JSON（仅当代码切回 `seeds_group` 时）

```json
{
  "fields": [
    {"fieldName": "sku_id", "fieldAliasName": ""},
    {"fieldName": "ct", "fieldAliasName": ""},
    {"fieldName": "seed_group_code", "fieldAliasName": ""},
    {"fieldName": "frequency", "fieldAliasName": ""},
    {"fieldName": "swa_level", "fieldAliasName": ""},
    {"fieldName": "batch_id", "fieldAliasName": ""}
  ]
}
```

#### 逐项动作

| 字段 | 代码中的性质 | 动作 | 说明 |
| --- | --- | --- | --- |
| `sku_id` | 种子业务字段 | **待确认/暂不新增** | 当前 `init` 是 `doris` 硬编码查询（固定 seed_group `2104467663812521985`、`batch_id='2026-11-30'`），不消费平台 seeds_group；仅当切回 `seeds_group` 才需要 |
| `ct` | 平台维护列 | **待确认/暂不新增** | 同上 |
| `seed_group_code` | 框架/解析字段 | **待确认/暂不新增** | `make_batch_seeds` 与 parse mapping 使用 `{seed_group_code}`；当前 Doris 查询 select 了 `seed_group_code` |
| `frequency` | 种子字段 | **待确认/暂不新增** | `make_batch_seeds` 与 parse mapping 使用 `{frequency}`；当前 Doris 查询未 select `frequency` |
| `swa_level` | 种子字段 | **待确认/暂不新增** | `make_batch_seeds` 与 parse mapping 使用 `{swa_level}`；当前 Doris 查询未 select `swa_level` |
| `batch_id` | 批次字段 | **待确认/暂不新增** | Doris 查询写死 `'2026-12-02' as batch_id`；pipeline 只有 logger，无 Kafka 写入 |
| `$config` | 运行时字段 | **不新增** | 代码 `seeds.get("$config",0)` 兜底；账号 `current_config` 在 `_bind_cookie` 写入 `request.seeds["$config"]` |

#### 修改原因

**当前代码的 `init` 是 `engine: doris` 的硬编码 SQL（`spiders/sku/comment/info.py:3205-3206`），`seeds_group` 被注释（`:3207`）**。因此该种子分组即使配置字段，当前调度也不会从平台种子池消费；先按规则标注待确认/暂不修改，待代码切回 `seeds_group` 或确认该调度实际运行方式后再配置。

#### 代码依据

- `spiders/sku/comment/info.py:3203-3211`：`"engine": "doris"`，`path` 固定 `where batch_id = '2026-11-30' and seed_group_code = '2104467663812521985'`；下一行 `# "engine": "seeds_group"` 被注释。
- `spiders/sku/comment/info.py:3342-3345`、`:3374-3381`：parse mapping 使用 `{frequency}`、`{swa_level}`、`{seed_group_code}`。
- `spiders/sku/comment/info.py:3629-3637`：`make_batch_seeds` 读取 `first.get("frequency")`、`first.get("swa_level")`、`first.get("seed_group_code")`。
- `spiders/sku/comment/info.py:3612`：`_bind_cookie` 写入 `request.seeds["sku_ids"]`（由批量种子 `sku_id` 拼接）。
- `spiders/sku/comment/info.py:3197`：`AUTO_TOPIC = True`。

#### 待确认事项

- 该调度（`1972178729047732225`）绑定的种子分组是 `1967497500462534658`，但 `SpuInfo.config` 当前 Doris 查询写死另一个分组 `2104467663812521985`；需要确认代码是否已过时/是否另有部署分支。
- 若确认切回 `seeds_group`，再按上表新增字段（并确认 `frequency`/`swa_level` 在种子表有值）。

### 8. 【JD】月度闲时sku_detail信息

- seedId：`2011714908194459651`；seed_code：`JD_weekly`；`standby_seed=0`；**`online_status=0`（种子分组已下线）**
- 调度：`【JingDong】【闲时】sku详细参数补爬-月销`（`2014573915903930369`，`schedule_run_flag=0` 停用，`version_address=spiders.sku.attribute.AttributeDetail`，`connector_tag=sku_attribute_AttributeDetail`）
- 对应代码：`spiders/sku/attribute.py:1351` `class AttributeDetail(jd.V1)`
- 输出表：`webscraping_ecommerce_jd_sku_info_v2`（`spiders/sku/attribute.py:1429`）

#### 当前配置

```json
[]
```

#### 建议 fields JSON

```json
{
  "fields": [
    {"fieldName": "sku_id", "fieldAliasName": ""},
    {"fieldName": "ct", "fieldAliasName": ""},
    {"fieldName": "seed_group_code", "fieldAliasName": ""},
    {"fieldName": "frequency", "fieldAliasName": ""},
    {"fieldName": "swa_level", "fieldAliasName": ""},
    {"fieldName": "batch_id", "fieldAliasName": ""}
  ]
}
```

#### 逐项动作

| 字段 | 代码中的性质 | 动作 | 说明 |
| --- | --- | --- | --- |
| `sku_id` | 种子业务字段 | **待确认/建议新增** | 两个 download 接口都使用 `{sku_id}`；`init.mapping` 转 `int`；种子分组已下线，执行前先确认是否启用 |
| `ct` | 平台维护列 | **待确认/建议新增** | 现有分组惯例 |
| `seed_group_code` | 框架/解析字段 | **待确认/建议新增** | parse mapping `{seed_group_code}`；QC 上报 |
| `frequency` | 种子字段 | **待确认/建议新增** | `_parse_attribute_detail` 返回 `seed.get("frequency")`；QC 上报 |
| `swa_level` | 种子字段 | **待确认/建议新增** | `_parse_attribute_detail` 返回 `seed.get("swa_level")`；`reader_kwargs` 指定 str |
| `batch_id` | 批次字段 | **待确认/建议新增** | QC 使用 `self.batch_id`；按现有分组惯例带上 |
| `$config` | 运行时字段 | **不新增** | `init.mapping` 默认 `$config=1` |
| `product_attribute_detail` | 运行时字段 | **不新增** | 由 `_parse_attribute_detail` 解析后写入返回项，不是初始种子必需列 |

#### 修改原因

代码依赖 `sku_id`、`frequency`、`swa_level`、`seed_group_code`；但该种子分组 `online_status=0` 且调度停用，属于已下线/未启用对象，建议先确认是否还会启用，再决定是否提交字段。

#### 代码依据

- `spiders/sku/attribute.py:1434-1441`：`init` 使用 `seeds_group`，`mapping` 为 `sku_id` 转 `int`、`$config` 默认 `1`，`reader_kwargs` 指定 `swa_level`。
- `spiders/sku/attribute.py:1386-1394`：download 使用 `{sku_id}`（`skuid":"{sku_id}"`）。
- `spiders/sku/attribute.py:1377-1384`：parse mapping `seed_group_code` 读 `{seed_group_code}`。
- `spiders/sku/attribute.py:1480-1494`：`_parse_attribute_detail` 返回 `sku_id`、`frequency`、`swa_level`、`product_attribute_detail`。
- `spiders/sku/attribute.py:1497-1515`：失败 QC 记录 `frequency`、`seed_group_code`、`batch_id`（`self.batch_id`）。

#### 待确认事项

- **种子分组 `online_status=0`，调度 `schedule_run_flag=0`**：是否仍需配置字段待业务确认；本方案只给建议，不建议直接写入。
- 若分组重新上线，再确认 `frequency`/`swa_level` 在种子表有值。

### 9. 【JD】产品关键词种子

- seedId：`2089262311005405186`；seed_code：`JD_weekly`；`standby_seed=0`；`online_status=1`
- 调度：`【JingDong】产品关键词id列表（spu评论数）-月销`（`2089280977808592897`，`schedule_run_flag=1`，`version_address=spiders.sku.comment.catgory_list.JDChanpinPageSpider`，`connector_tag=category_list_spu_comment_count`）
- 对应代码：`spiders/sku/comment/catgory_list.py:225` `class JDChanpinPageSpider(JDChanpinSpider)`；父类 `spiders/sku/comment/catgory_list.py:19` `class JDChanpinSpider(BasicSpiderTemplates)`
- 输出表：`webscraping_ecommerce_jd_chanpin_keywords_search_weekly`（`spiders/sku/comment/catgory_list.py:341`）

#### 当前配置

```json
[]
```

#### 建议 fields JSON

```json
{
  "fields": [
    {"fieldName": "keyword_id", "fieldAliasName": ""},
    {"fieldName": "keyword", "fieldAliasName": ""},
    {"fieldName": "ct", "fieldAliasName": ""},
    {"fieldName": "seed_group_code", "fieldAliasName": ""},
    {"fieldName": "batch_id", "fieldAliasName": ""}
  ]
}
```

#### 逐项动作

| 字段 | 代码中的性质 | 动作 | 说明 |
| --- | --- | --- | --- |
| `keyword_id` | 种子业务字段 | **新增** | download data `"keyId": "{keyword_id}"`；parse mapping `keyword_id` 读 `{keyword_id}` |
| `keyword` | 种子业务字段 | **新增** | download data `"key": "{keyword}"`；parse mapping `keyword` 读 `{keyword}` |
| `ct` | 平台维护列 | **新增** | 现有分组惯例 |
| `seed_group_code` | 框架/解析字段 | **新增** | parse mapping `{seed_group_code}`；QC 读取；`AUTO_TOPIC=True` |
| `batch_id` | 批次字段 | **新增** | parse mapping `{batch_id}`；`row_keys` 含 `batch_id`；QC 读取 |
| `page` | 运行时字段 | **不新增** | `init.mapping` 默认 `page=1`；`turn_page` 翻页写回 |
| `source` | 运行时默认 | **不新增** | `init.mapping` 默认 `source="chanpin_keywords_search_list"`；parse mapping 也写固定 source |
| `keyId` | 代码模板差异 | **待确认** | Referer 使用 `{keyId}`（`:302`），但种子字段是 `keyword_id`；父类 `from_kafka` 路径才把 `keyword_id` 映射为 `keyId`（`:256`），`seeds_group` 路径下 Referer 可能为空 |

#### 修改原因

当前空配置会让翻页接口的 `page`、`key`、`keyId` 表单全部为空（`page` 由 init 默认，`keyword_id`/`keyword` 无默认），请求无法定位关键词；parse mapping 与 Kafka `row_keys` 也取不到 `keyword_id`/`batch_id`。

#### 代码依据

- `spiders/sku/comment/catgory_list.py:267-273`：`init` 使用 `seeds_group`，`mapping` 为 `source` 默认、`page` 默认 `1`。
- `spiders/sku/comment/catgory_list.py:287-291`：download data `"page": "{page}"`、`"key": "{keyword}"`、`"keyId": "{keyword_id}"`。
- `spiders/sku/comment/catgory_list.py:302`：`"Referer": "https://www.jd.com/chanpin/{keyId}.html"`（模板变量为 `keyId`）。
- `spiders/sku/comment/catgory_list.py:324-331`：parse mapping `batch_id`、`keyword_id`、`seed_group_code`、`keyword` 均从种子模板注入。
- `spiders/sku/comment/catgory_list.py:342`：`row_keys` 为 `["batch_id", "keyword_id", "sku_id"]`。
- `spiders/sku/comment/catgory_list.py:256`：`from_kafka` 路径 `mapping={'keyword_id': 'keyId', 'keyword': 'key'}`；当前 `init` 是 `seeds_group`，不走该映射。
- 父类 `spiders/sku/comment/catgory_list.py:107`：父类 parse mapping 也使用 `keyword_id: {default: "{keyId}"}`。

#### 待确认事项

- **`Referer` 的 `{keyId}` 与种子字段 `keyword_id` 不一致**：`seeds_group` 路径下没有 `keyId` 字段，可能渲染为空；需确认是否应在平台字段配置中增加别名/重复字段，或修改代码（本次不改代码）。
- 种子表列元数据未核验；`keyword_id`/`keyword` 在代码注释 SQL 与 `__main__` survey 中有使用。

### 10. 【JD】非重点闲时热卖月销销量

- seedId：`1971751064358555650`；seed_code：`JD_weekly`；`standby_seed=0`；`online_status=1`
- 调度：`【JingDong】京东热卖-月销(抖音)【闲时】`（`1972185371713777665`，`schedule_run_flag=0` 停用，`version_address=spiders.sku.sales.HotSelling`，`connector_tag=spiders.sku.sales.HotSelling.Leisure`）
- 对应代码：`spiders/sku/sales.py:22` `class HotSelling(jd.V1)`
- 输出表：`webscraping_ecommerce_jd_sales_weekly`（`spiders/sku/sales.py:236`）

#### 当前配置

```json
[]
```

#### 建议 fields JSON

```json
{
  "fields": [
    {"fieldName": "sku_id", "fieldAliasName": ""},
    {"fieldName": "ct", "fieldAliasName": ""},
    {"fieldName": "seed_group_code", "fieldAliasName": ""},
    {"fieldName": "swa_level", "fieldAliasName": ""},
    {"fieldName": "batch_id", "fieldAliasName": ""}
  ]
}
```

#### 逐项动作

| 字段 | 代码中的性质 | 动作 | 说明 |
| --- | --- | --- | --- |
| `sku_id` | 种子业务字段 | **新增** | 默认 `download[0]` URL `https://re.m.jd.com/item/{sku_id}.html`；bloom/QC/翻页均使用 |
| `ct` | 平台维护列 | **新增** | 现有分组惯例 |
| `seed_group_code` | 框架/QC 字段 | **新增** | `use_bloom`/QC 读取；`AUTO_TOPIC=True` |
| `swa_level` | 种子字段 | **新增** | 两个 parse mapping 都使用 `{swa_level}` |
| `batch_id` | 批次字段 | **新增** | pipeline `row_keys` 含 `batch_id`；QC 使用 `self.batch_id` |
| `page` | 运行时字段 | **不新增** | `init.mapping` 默认 `page=0`；`turn_page` 维护 |
| `$config` | 运行时字段 | **不新增** | `init.mapping` 默认 `$config=0`，默认走 `download[0]` |
| `spu_id` | 代码读取但列未确认 | **待确认** | parse mapping `seed_spu_id` 读 `{spu_id}`，QC 读 `seed.get("spu_id")`；现有配置/注释 SQL 未见该列，需 `tableInfo` 确认后再决定是否新增 |
| `category` | 非表列/第二接口字段 | **待确认** | 第二 download `https://re.m.jd.com/list/item/{category}-{sku_id}.html` 使用 `{category}`；默认 `$config=0` 不走到；若实际会走 `$config=1`，需确认是否沿用种子 25 的 `category3_id_raw→category` 别名模式 |
| `sku_ids` / `start_index` | 翻页运行时字段 | **不新增** | `turn_page` 在 `sku_ids` 缺失时退化为 `[sku_id]`，`start_index` 运行时计算 |

#### 修改原因

空配置会让默认请求 URL 的 `{sku_id}` 为空，parse mapping 的 `swa_level` 为空；`seed_group_code` 缺失会影响 bloom 过滤记录与 QC。`spu_id`、`category` 需先确认列/别名语义，不盲加。

#### 代码依据

- `spiders/sku/sales.py:40-50`：`init` 使用 `seeds_group`，`mapping` 为 `$config` 默认 `0`、`page` 默认 `0`。
- `spiders/sku/sales.py:135-140`、`:175-180`：parse mapping 使用 `{spu_id}`、`{swa_level}`。
- `spiders/sku/sales.py:183-185`：默认 `download[0]` URL `https://re.m.jd.com/item/{sku_id}.html`。
- `spiders/sku/sales.py:209-210`：`download[1]` URL `https://re.m.jd.com/list/item/{category}-{sku_id}.html`。
- `spiders/sku/sales.py:249-252`、`:261-264`、`:288-294`：`use_bloom` 与 QC 读取 `sku_id`、`spu_id`、`seed_group_code`。
- `spiders/sku/sales.py:70-100`：`turn_page` 前置脚本读取 `sku_id`、`sku_ids`、`page`、`start_index`；`sku_ids` 缺失时使用 `[str(sku_id)]`。

#### 待确认事项

- `spu_id` 是否为种子表列：代码读取但无现有配置/注释 SQL 佐证。
- `category` 是否需要配置/别名：仅在 `$config=1` 使用第二个 download 时才需要；需确认平台 `GLOBAL_CONFIG_ID` 或代码分支是否会让该调度走 index 1。
- 调度 `schedule_run_flag=0`（停用）。

### 11. 【JD】Ai搜索15日销量

- seedId：`2121070259405975554`；seed_code：`JD_weekly`；`standby_seed=0`；`online_status=1`
- 调度：`【JingDong】代理测试aigo_sales.WareBusinessSpider`（`2123644646965166081`，`schedule_run_flag=0` 停用，`version_address=spiders.sku.aigo_sales.WareBusinessSpider`，`connector_tag=test1111`）
- 对应代码：`spiders/sku/aigo_sales.py:41` `class WareBusinessSpider(jd.V1)`
- 输出表：`webscraping_ecommerce_jd_sales_weekly`（`spiders/sku/aigo_sales.py:366`）

#### 当前配置

```json
[]
```

#### 建议 fields JSON

```json
{
  "fields": [
    {"fieldName": "sku_id", "fieldAliasName": ""},
    {"fieldName": "ct", "fieldAliasName": ""},
    {"fieldName": "seed_group_code", "fieldAliasName": ""},
    {"fieldName": "batch_id", "fieldAliasName": ""}
  ]
}
```

#### 逐项动作

| 字段 | 代码中的性质 | 动作 | 说明 |
| --- | --- | --- | --- |
| `sku_id` | 种子业务字段 | **新增** | `inject_sign_and_encrypt` 从种子取 `sku_id` 填 body；`split_seeds` 拆分 `sku_id`；parse mapping `seed_sku_id` 读 `{sku_id}` |
| `ct` | 平台维护列 | **新增** | 现有分组惯例 |
| `seed_group_code` | 框架/QC 字段 | **新增** | `qc_record` 读取 `seed_group_code`；`AUTO_TOPIC=True` |
| `batch_id` | 批次字段 | **新增** | `qc_record` 读取 `seeds.get("batch_id")`；pipeline `row_keys` 含 `batch_id` |
| `$config` | 运行时字段 | **不新增** | 代码未使用 `$config`；`download` 只有 1 项 |

#### 修改原因

空配置会导致签名 body 中 `skuId` 为空、`seed_sku_id` 为空、QC 取不到 `batch_id`/`seed_group_code`。该调度名为“代理测试”、`connector_tag=test1111` 且停用，建议先确认是否仍要使用该种子分组，再执行字段新增。

#### 代码依据

- `spiders/sku/aigo_sales.py:298-300`：`init` 使用 `seeds_group`（无 mapping）。
- `spiders/sku/aigo_sales.py:149-153`：`seeds = request.seeds; sku_id = str(seeds.get('sku_id', ''))`，替换 `BODY_TEMPLATE` 的 `{skuId}`。
- `spiders/sku/aigo_sales.py:180-190`：`qc_record` 读取 `sku_id`、`batch_id`、`seed_group_code`。
- `spiders/sku/aigo_sales.py:200-204`：`split_seeds` 按 `sku_id` 拆分逗号分隔种子。
- `spiders/sku/aigo_sales.py:348-352`、`:365-370`：parse mapping `seed_sku_id: {default: "{sku_id}"}`；pipeline `row_keys=['sku_id','batch_id','seed_sku_id','source']`。

#### 待确认事项

- 调度名“代理测试”、`connector_tag=test1111`、`schedule_run_flag=0`：是否仍用于生产/是否应配置字段，需业务确认。
- 种子表列元数据未核验；上述字段均有代码/现有分组证据。

### 12. 【JD】sku价格-spu销量

- seedId：`2104863123533582337`；seed_code：`JD_weekly`；`standby_seed=0`；`online_status=1`
- 调度：`【JingDong】周度sku价格月销商品补爬-月销`（`1988875227949563906`，`schedule_run_flag=0` 停用，`version_address=spiders.sku.price.WeeklyPriority`，`connector_tag=sku_price_WeeklyPriority`）
- 对应代码：`spiders/sku/price.py:631` `class WeeklyPriority(price_single.PriceBase)`；基类 `spiders/sku/price_single.py:97` `class PriceBase(jd.V1)`
- 输出表：`webscraping_ecommerce_jd_sku_price_weekly_v2`（`spiders/sku/price.py:686` `self.Tables.sku_price`）

#### 当前配置

```json
[]
```

#### 建议 fields JSON

```json
{
  "fields": [
    {"fieldName": "sku_id", "fieldAliasName": ""},
    {"fieldName": "ct", "fieldAliasName": ""},
    {"fieldName": "seed_group_code", "fieldAliasName": ""},
    {"fieldName": "frequency", "fieldAliasName": ""},
    {"fieldName": "swa_level", "fieldAliasName": ""},
    {"fieldName": "batch_id", "fieldAliasName": ""}
  ]
}
```

#### 逐项动作

| 字段 | 代码中的性质 | 动作 | 说明 |
| --- | --- | --- | --- |
| `sku_id` | 种子业务字段 | **新增** | 多个 download 模板使用 `{sku_id}`；parse mapping `sku_id` 读 `int::{sku_id}`；`init.mapping` 转 `int` |
| `ct` | 平台维护列 | **新增** | 现有分组惯例 |
| `seed_group_code` | 框架/解析字段 | **新增** | parse mapping 部分分支 `{seed_group_code}`；QC 读取；`AUTO_TOPIC=True` |
| `frequency` | 种子字段 | **新增** | 多个 parse mapping 使用 `{frequency}` |
| `swa_level` | 种子字段 | **新增** | 多个 parse mapping 使用 `{swa_level}`；`reader_kwargs` 指定 str |
| `batch_id` | 批次字段 | **新增** | pipeline `row_keys` 含 `batch_id`；parse mapping 用 `self.batch_id`；QC 使用 `self.batch_id` |
| `$config` | 运行时字段 | **不新增** | `PriceBase` 的 `after_get_seeds` 调用 `set_config` 写入 `seeds["$config"] = self.GLOBAL_CONFIG_ID` |
| `tag` | 代码模板变量 | **待确认** | parse mapping 多个分支 `"tag": {"default": "{tag}"}`；现有配置/注释 SQL 未见 `tag` 列，需 `tableInfo` 确认 |

#### 修改原因

空配置会让价格接口 URL 中的 `{sku_id}` 为空，parse mapping 的 `frequency`/`swa_level` 为空，Kafka 行的 `batch_id`/`seed_group_code` 缺失。建议补齐 6 字段；`tag` 是否表列待确认。

#### 代码依据

- `spiders/sku/price.py:645-681`：WeeklyPriority `init` 使用 `seeds_group`，`mapping` 为 `sku_id` 转 `int`，`reader_kwargs` 指定 `swa_level`。
- `spiders/sku/price.py:683-691`：pipeline `row_keys = ["sku_id", 'frequency', "batch_id"]`。
- `spiders/sku/price_single.py:281`、`:287`、`:319`、`:326`、`:367`、`:414`、`:424`、`:489`：download URL/params/body 使用 `{sku_id}`。
- `spiders/sku/price_single.py:522-532`、`:543-553`、`:558-567`、`:572-582`、`:587-597`、`:602-613`、`:618-628`、`:643-653`、`:658-668`：parse mapping 使用 `{sku_id}`、`{frequency}`、`{swa_level}`、`{seed_group_code}`、`{tag}`。
- `spiders/sku/price_single.py:145-150`、`:1004-1008`：`after_get_seeds` 执行 `set_config`，`seeds["$config"] = self.GLOBAL_CONFIG_ID`。
- `spiders/sku/price_single.py:717-728`、`:1193-1204`：QC 读取 `sku_id`、`seed_group_code`、`batch_id`。

#### 待确认事项

- `tag` 是否为种子表列未确认；代码仅把它作为 parse mapping 默认值，缺失时渲染为空字符串。
- 调度 `schedule_run_flag=0`（停用）。

### 13. 【JD】sku属性-spu销量

- seedId：`2104862848395628546`；seed_code：`JD_weekly`；`standby_seed=0`；`online_status=1`
- 调度 1：`【JingDong】周度sku属性补爬-月销`（`1968247997684191234`，`schedule_run_flag=0` 停用，`version_address=spiders.sku.attribute.WeeklyPriority`，`connector_tag=sku_attribute_WeeklyPriority`）
- 调度 2：`【JingDong】百度测试`（`2110283226452525058`，`schedule_run_flag=0` 停用，`version_address=spiders.baidu.Baidu`，`connector_tag=spiders.baidu.Baidu`）
- 对应代码：`spiders/sku/attribute.py:1595` `class WeeklyPriority(PC)`；`spiders/baidu.py:10` `class Baidu(BasicSpiderTemplates)`
- 输出表：`webscraping_ecommerce_jd_sku_info_v2`（`spiders/sku/attribute.py:1429` `self.Tables.sku_info`）

#### 当前配置

```json
[]
```

#### 建议 fields JSON

```json
{
  "fields": [
    {"fieldName": "sku_id", "fieldAliasName": ""},
    {"fieldName": "ct", "fieldAliasName": ""},
    {"fieldName": "seed_group_code", "fieldAliasName": ""},
    {"fieldName": "frequency", "fieldAliasName": ""},
    {"fieldName": "swa_level", "fieldAliasName": ""},
    {"fieldName": "batch_id", "fieldAliasName": ""}
  ]
}
```

#### 逐项动作

| 字段 | 代码中的性质 | 动作 | 说明 |
| --- | --- | --- | --- |
| `sku_id` | 种子业务字段 | **新增** | PC 基类 download 多个 `{sku_id}`；parse mapping 与 QC 使用；`init.mapping` 转 `int` |
| `ct` | 平台维护列 | **新增** | 现有分组惯例 |
| `seed_group_code` | 框架/解析字段 | **新增** | PC parse mapping 多处 `{seed_group_code}`；QC 读取；`AUTO_TOPIC=True` |
| `frequency` | 种子字段 | **新增** | PC parse mapping `{frequency}`；`_parse` 返回 `seed.get("frequency")` |
| `swa_level` | 种子字段 | **新增** | PC parse mapping `{swa_level}`；`reader_kwargs` 指定 str |
| `batch_id` | 批次字段 | **新增** | pipeline `row_keys` 含 `sku_id`（不含 batch_id），但 QC/日志使用 `self.batch_id`；按现有分组惯例带上 |
| `$config` | 运行时字段 | **不新增** | `init.mapping` 默认 `$config=1` |
| `product_attribute_detail` | 运行时字段 | **不新增** | 由 `_parse_attribute_detail` 的 `put_seeds` 注入后续请求（`spiders/sku/attribute.py:981-986`），初始种子可缺省 |

#### 修改原因

空配置会让 PC 基类 download 的 `{sku_id}` 为空，parse mapping 的 `frequency`/`swa_level`/`seed_group_code` 为空。第二个调度 `Baidu` 使用 `lambda` 自行生成 10 万条种子（`request_no`、固定 `batch_id`、`seed_group_code="baidu_long_test"`），不读取平台种子字段，故无需为 Baidu 增加字段。

#### 代码依据

- `spiders/sku/attribute.py:1610-1619`：WeeklyPriority `init` 使用 `seeds_group`，`mapping` 为 `sku_id` 转 `int`、`$config` 默认 `1`，`reader_kwargs` 指定 `swa_level`。
- `spiders/sku/attribute.py:284-290`、`:314-317`、`:325`、`:332`、`:354-357`、`:398-399`：PC parse mapping 使用 `{seed_group_code}`、`{frequency}`、`{swa_level}`、`{product_attribute_detail}`。
- `spiders/sku/attribute.py:406`、`:431`、`:466`、`:472`、`:486`、`:506`、`:524`、`:544`、`:576`、`:587`、`:600`：download 使用 `{sku_id}`。
- `spiders/sku/attribute.py:981-986`：`_parse_attribute_detail` 通过 `put_seeds` 写入运行时 `product_attribute_detail`。
- `spiders/sku/attribute.py:967-968`、`:1106-1107`：后续解析读取运行时 `product_attribute_detail`。
- `spiders/baidu.py:40-49`：`init` 使用 `lambda` 生成 `request_no`/固定 `batch_id`/固定 `seed_group_code`，不使用 `seeds_group`。

#### 待确认事项

- `Baidu` 调度为测试性质且不消费平台种子分组，无需配置字段；若未来改为 `seeds_group` 再另行分析。
- 调度 `schedule_run_flag=0`（停用）。

### 14. 【JD】月度闲时sku属性

- seedId：`1971752518329946113`；seed_code：`JD_weekly`；`standby_seed=0`；`online_status=1`
- 调度：`【JingDong】周度sku属性补爬-月销【闲时】`（`1972197341942820866`，`schedule_run_flag=0` 停用，`version_address=spiders.sku.attribute.WeeklyPriority`，`connector_tag=sku_attribute_WeeklyPriorityLeisure`）
- 对应代码：`spiders/sku/attribute.py:1595` `class WeeklyPriority(PC)`（同种子 13 的第一个 spider）

#### 当前配置

```json
[]
```

#### 建议 fields JSON

```json
{
  "fields": [
    {"fieldName": "sku_id", "fieldAliasName": ""},
    {"fieldName": "ct", "fieldAliasName": ""},
    {"fieldName": "seed_group_code", "fieldAliasName": ""},
    {"fieldName": "frequency", "fieldAliasName": ""},
    {"fieldName": "swa_level", "fieldAliasName": ""},
    {"fieldName": "batch_id", "fieldAliasName": ""}
  ]
}
```

#### 逐项动作

| 字段 | 动作 | 说明 |
| --- | --- | --- |
| `sku_id` | **新增** | download 模板、parse mapping、`init.mapping` |
| `ct` | **新增** | 现有分组惯例 |
| `seed_group_code` | **新增** | parse mapping、QC、`AUTO_TOPIC` |
| `frequency` | **新增** | parse mapping、`_parse` |
| `swa_level` | **新增** | parse mapping、`reader_kwargs` |
| `batch_id` | **新增** | QC/日志 `self.batch_id`；按惯例带上 |
| `$config` | **不新增** | init 默认 `1` |
| `product_attribute_detail` | **不新增** | 运行时由前序 `put_seeds` 注入 |

#### 修改原因

与种子 13 共用 `attribute.WeeklyPriority`，字段依赖完全一致；`connector_tag` 的 Leisure 差异属平台侧，仓库无对应代码分支。

#### 代码依据

- 同种子 13：`spiders/sku/attribute.py:1610-1619`（init）、`:284-399`（parse mapping 模板）、`:406-600`（download `{sku_id}`）、`:981-986`（运行时 `product_attribute_detail`）。
- `spiders/sku/attribute.py:1595-1599`：`class WeeklyPriority(PC)`、`AUTO_TOPIC = True`。

#### 待确认事项

- `connector_tag=sku_attribute_WeeklyPriorityLeisure` 的平台侧差异待确认；调度 `schedule_run_flag=0`（停用）。

### 15. 【JD】周度优先sku评论数

- seedId：`1952206486193688578`；seed_code：`JD_weekly`；`standby_seed=0`；`online_status=1`
- 调度：`【JingDong】周度优先sku评论数`（`2082726907571945473`，`schedule_run_flag=0` 停用，`version_address=spiders.sku.comment.info.WeeklyPriority`，`connector_tag=spiders.sku.comment.info.WeeklyPriority`）
- 对应代码：`spiders/sku/comment/info.py:2296` `class WeeklyPriority(V1)`；基类 `spiders/sku/comment/info.py:220` `class V1(jd.V1)`
- 输出表：`webscraping_ecommerce_jd_sku_comment_weekly_v2` 等（`spiders/sku/comment/info.py:2359` 等）

#### 当前配置

```json
[]
```

#### 建议 fields JSON

```json
{
  "fields": [
    {"fieldName": "sku_id", "fieldAliasName": ""},
    {"fieldName": "ct", "fieldAliasName": ""},
    {"fieldName": "seed_group_code", "fieldAliasName": ""},
    {"fieldName": "frequency", "fieldAliasName": ""},
    {"fieldName": "swa_level", "fieldAliasName": ""},
    {"fieldName": "batch_id", "fieldAliasName": ""}
  ]
}
```

#### 逐项动作

| 字段 | 代码中的性质 | 动作 | 说明 |
| --- | --- | --- | --- |
| `sku_id` | 种子业务字段 | **新增** | V1 download 多个模板 `{sku_id}`；parse mapping `{sku_id}`；`init.mapping` 转 `int` |
| `ct` | 平台维护列 | **新增** | 现有分组惯例 |
| `seed_group_code` | 框架/解析字段 | **新增** | V1 `before_pipline` 注入 `items['seed_group_code']=seeds.get('seed_group_code')`；parse mapping 使用 `{seed_group_code}`；QC 读取 |
| `frequency` | 种子字段 | **新增** | V1 parse mapping 多处 `{frequency}` |
| `swa_level` | 种子字段 | **新增** | V1 parse mapping 多处 `{swa_level}`；`reader_kwargs` 指定 str |
| `batch_id` | 批次字段 | **新增** | pipeline `row_keys` 含 `batch_id`；V1 parse mapping 用 `self.batch_id`；QC 使用 `self.batch_id` |
| `page` | 运行时字段（非表列） | **不新增** | `init.mapping` 默认 `page=1` |
| `old_page` | 运行时字段（非表列） | **不新增** | `init.mapping` 默认 `old_page=0` |
| `score` | 运行时字段（非表列） | **不新增** | `init.mapping` 默认 `score=0` |
| `aggr` | 运行时字段（非表列） | **不新增** | `init.mapping` 默认 `aggr=0` |
| `$config` | 运行时字段 | **待确认/不新增** | V1 hooks 用 `request['$config',0]` 兜底；`download` 由 `$config` 选 index（缺省 0）；现有分组未配置，先不盲加 |

#### 修改原因

空配置会让 V1 download 的 `sku_id`/`page`（page 有默认）和 parse mapping 的 `frequency`/`swa_level` 为空，`before_pipline` 注入的 `seed_group_code` 为 None。`page`/`old_page`/`score`/`aggr` 由 `init.mapping` 默认，不需要作为非表列常量别名新增。

#### 代码依据

- `spiders/sku/comment/info.py:2309-2348`：WeeklyPriority `init` 使用 `seeds_group`，`mapping` 为 `sku_id` 转 `int`、`page` 默认 `1`、`old_page` 默认 `0`、`score` 默认 `0`、`aggr` 默认 `0`。
- `spiders/sku/comment/info.py:577`、`:585`、`:633`、`:668`、`:701`、`:757`、`:800`、`:844`、`:888`、`:933`：V1 download 模板使用 `{sku_id}`、`{page}`、`{score}`。
- `spiders/sku/comment/info.py:1002-1004`、`:1037-1040`：V1 parse mapping 使用 `{frequency}`、`{swa_level}`、`{sku_id}`。
- `spiders/sku/comment/info.py:536`：`before_pipline` 注入 `items['seed_group_code'] = items.request.seeds.get('seed_group_code')`。
- `spiders/sku/comment/info.py:1696-1745`：V1 `record_qc` 读取 `sku_id`、`seed_group_code`、`page`、`score`、`batch_id`（`self.batch_id`）。
- `spiders/sku/comment/info.py:2355-2361`：pipeline `row_keys` 含 `batch_id`。

#### 待确认事项

- `$config` 是否需由平台配置：V1 hooks 有默认 0 兜底，但不同 `$config` 对应不同接口，需确认该分组实际运行是否依赖平台注入 `$config` 或 `GLOBAL_CONFIG_ID`。
- 调度 `schedule_run_flag=0`（停用）。

### 16. 【JD】sku评论详情产品补爬

- seedId：`1974336510070558721`；seed_code：`JD_weekly`；`standby_seed=0`；`online_status=1`
- 调度：`【JingDong】周度优先评论详情-小米补爬`（`1974642066062880770`，`schedule_run_flag=0` 停用，`version_address=spiders.sku.comment.detail.WeeklyPriority`，`connector_tag=sku_comment_detail_WeeklyPriority`）
- 对应代码：`spiders/sku/comment/detail.py:402` `class WeeklyPriority(PC)`；`spiders/sku/comment/detail.py:53` `class PC(V1)`；基类 `V1` 来自 `spiders/sku/comment/info.py:220`
- 输出表：`webscraping_ecommerce_jd_sku_comment_detail_info_v2`（`spiders/sku/comment/detail.py:431` `self.Tables.comment_detail`）

#### 当前配置

```json
[]
```

#### 建议 fields JSON

```json
{
  "fields": [
    {"fieldName": "sku_id", "fieldAliasName": ""},
    {"fieldName": "ct", "fieldAliasName": ""},
    {"fieldName": "seed_group_code", "fieldAliasName": ""},
    {"fieldName": "frequency", "fieldAliasName": ""},
    {"fieldName": "swa_level", "fieldAliasName": ""},
    {"fieldName": "batch_id", "fieldAliasName": ""},
    {"fieldName": "dead_line", "fieldAliasName": ""}
  ]
}
```

#### 逐项动作

| 字段 | 代码中的性质 | 动作 | 说明 |
| --- | --- | --- | --- |
| `sku_id` | 种子业务字段 | **新增** | 继承 V1 download/parse 模板使用 `{sku_id}`；`init.mapping` 转 `int` |
| `ct` | 平台维护列 | **新增** | 现有分组惯例 |
| `seed_group_code` | 框架/解析字段 | **新增** | V1 parse mapping 与 `before_pipline` 注入；QC 读取 |
| `frequency` | 种子字段 | **新增** | V1 parse mapping 使用 `{frequency}` |
| `swa_level` | 种子字段 | **新增** | V1 parse mapping 使用 `{swa_level}` |
| `batch_id` | 批次字段 | **新增** | pipeline `row_keys` 含 `batch_id`；V1 parse mapping/QC 使用 `self.batch_id` |
| `dead_line` | 种子字段（翻页截止） | **新增（待确认值）** | 内联 `turn_page` 脚本读取 `seeds.get('dead_line')`，用于判断评论时间截止；缺失时安全退化为 `dead_line_tamp=0`（按 `page<100` 翻页）。种子表存在该列（`spiders/sku/comment/info.py:4141` 注释 SQL select `dead_line`） |
| `page` / `old_page` / `score` | 运行时字段（非表列） | **不新增** | `init.mapping` 默认 `page=1`、`old_page=0`、`score=0` |
| `max_page` | 可选运行时字段 | **待确认/不新增** | 内联脚本读取 `seeds.get('max_page')`，缺失时不限制（仅 `page<100`）；现有配置未见该列 |
| `$config` | 运行时字段 | **不新增** | `init.mapping` 默认 `$config=0` |
| `dead_line_fold` | 未使用字段 | **不新增** | 仅注释 Doris SQL 提到；`detail.WeeklyPriority` 代码未读取 |

#### 修改原因

继承 `comment.info.V1` 的 download/parse 模板，空配置会导致 `sku_id`、`frequency`、`swa_level`、`seed_group_code` 为空；`dead_line` 若配置可由平台传入真实截止时间，缺失时不会报错但会持续翻页到上限。

#### 代码依据

- `spiders/sku/comment/detail.py:411-422`：WeeklyPriority `init` 使用 `seeds_group`，`mapping` 为 `$config` 默认 `0`、`page` 默认 `1`、`old_page` 默认 `0`、`score` 默认 `0`。
- `spiders/sku/comment/detail.py:56-135`：PC 继承 V1 config，`before_pipline` 用 `lego.scripts.turn_page`；内联脚本读取 `old_page`、`page`、`score`、`max_page`、`dead_line`（`:88-94`）。
- `spiders/sku/comment/detail.py:430-433`：pipeline `row_keys` 含 `sku_id`、`comment_id`、`page`、`score`、`frequency`、`batch_id`。
- 继承模板：`spiders/sku/comment/info.py:577`、`:585`、`:633`、`:933`（`{sku_id}`/`{page}`/`{score}`）；`:1002-1004`、`:1037-1040`（`{frequency}`/`{swa_level}`/`{sku_id}`）。
- `spiders/sku/comment/info.py:4141`：注释 SQL 从 `webscraping_seed.ecommerce_jd_base_seed_fdc` 选择 `dead_line`、`dead_line_fold`，说明种子表存在 `dead_line` 列。

#### 待确认事项

- `dead_line` 的实际值：若种子表该列为空/NULL，内联脚本会按 `dead_line_tamp=0` 继续翻页；需确认平台种子行是否维护该值。
- `max_page` 是否种子表列未确认；缺失时不阻塞。
- 调度 `schedule_run_flag=0`（停用）。

### 17. 【JD】三方sku15日销量

- seedId：`2113470716724244481`；seed_code：`JD_weekly`；`standby_seed=0`；`online_status=1`
- 调度：`【JingDong】周度第三方15天销量-月销`（`2113581304697716737`，`schedule_run_flag=0` 停用，`version_address=spiders.sku.sales.ApiSalesMon`，`connector_tag=spiders.sku.sales.ApiSalesMon`）
- 对应代码：`spiders/sku/sales.py:549` `class ApiSalesMon(jd.V1)`
- 输出表：`webscraping_ecommerce_jd_shop_spu_list_weekly`（`spiders/sku/sales.py:742`）

#### 当前配置

```json
[]
```

#### 建议 fields JSON

```json
{
  "fields": [
    {"fieldName": "sku_id", "fieldAliasName": ""},
    {"fieldName": "ct", "fieldAliasName": ""},
    {"fieldName": "seed_group_code", "fieldAliasName": ""},
    {"fieldName": "batch_id", "fieldAliasName": ""}
  ]
}
```

#### 逐项动作

| 字段 | 代码中的性质 | 动作 | 说明 |
| --- | --- | --- | --- |
| `sku_id` | 种子业务字段 | **新增** | `update_seeds` 过滤 `i["sku_id"]` 并拼成 `sku_ids` 批次；无 `sku_id` 会导致空批次 |
| `ct` | 平台维护列 | **新增** | 现有分组惯例 |
| `seed_group_code` | 框架/解析字段 | **新增** | `update_seeds` 复制 `sku_id_list[0].get("seed_group_code")`；`AUTO_TOPIC=True` |
| `batch_id` | 批次字段 | **新增** | pipeline `row_keys` 含 `batch_id`；框架/QC 使用 |
| `$config` | 运行时字段 | **不新增** | 代码 `seeds.get("$config", 0)` 兜底，默认 0 选择第一个 download |
| `sku_ids` / `start` | 运行时字段 | **不新增** | `update_seeds`（`before_put_seeds`）把单条种子按 80 条一组重组成 `sku_ids` 和 `start` |
| `seed_id` | 运行时字段 | **不新增** | parse mapping `seed_id` 读 `{start}`（运行时生成） |

#### 修改原因

空配置会让 `update_seeds` 过滤不到任何 `sku_id`，无法生成 `sku_ids` 批次；`seed_group_code` 缺失会导致重组后的种子丢失分组码，影响 `AUTO_TOPIC` 与后续追踪。

#### 代码依据

- `spiders/sku/sales.py:671-679`：`init` 使用 `seeds_group`（无 mapping）。
- `spiders/sku/sales.py:621-634`：`update_seeds` 用 `i["sku_id"]` 过滤，生成 `sku_ids`/`start`/`seed_group_code`/`$queue_id`。
- `spiders/sku/sales.py:553-574`：`_before_request` 读取 `seeds.get('sku_ids', [])`、`seeds.get("start")`、`seeds.get("$config", 0)`。
- `spiders/sku/sales.py:714-716`、`:731-734`：parse mapping `seed_id` 读 `{start}`。
- `spiders/sku/sales.py:740-744`：pipeline `row_keys = ["sku_id", "batch_id", "seed_id", "source"]`。
- `spiders/sku/sales.py:549-550`：`AUTO_TOPIC = True`。

#### 待确认事项

- `$queue_id` 由平台/框架注入（`update_seeds` 会复制 `sku_id_list[0].get("$queue_id")`），不属于字段配置项。
- 调度 `schedule_run_flag=0`（停用）。

### 18. 【JD】三方sku15日销量_补爬

- seedId：`2131311848339243010`；seed_code：`JD_weekly`；`standby_seed=0`；`online_status=1`
- 调度：`【JingDong】周度第三方15天销量-月销-补爬`（`2132293189997191170`，`schedule_run_flag=1` 启用，`version_address=spiders.sku.sales.ApiSalesMon`，`connector_tag=spiders.sku.sales.ApiSalesMon`）
- 对应代码：`spiders/sku/sales.py:549` `class ApiSalesMon(jd.V1)`（同种子 17）

#### 当前配置

```json
[]
```

#### 建议 fields JSON

```json
{
  "fields": [
    {"fieldName": "sku_id", "fieldAliasName": ""},
    {"fieldName": "ct", "fieldAliasName": ""},
    {"fieldName": "seed_group_code", "fieldAliasName": ""},
    {"fieldName": "batch_id", "fieldAliasName": ""}
  ]
}
```

#### 逐项动作

| 字段 | 动作 | 说明 |
| --- | --- | --- |
| `sku_id` | **新增** | `update_seeds` 需要 `i["sku_id"]` |
| `ct` | **新增** | 现有分组惯例 |
| `seed_group_code` | **新增** | `update_seeds` 复制；`AUTO_TOPIC` |
| `batch_id` | **新增** | pipeline `row_keys` 含 `batch_id` |
| `$config` | **不新增** | 代码默认 0 兜底 |
| `sku_ids` / `start` | **不新增** | `update_seeds` 运行时生成 |

#### 修改原因

与种子 17 共用 `ApiSalesMon`，字段依赖一致；该调度启用（flag 1），空配置风险更高，建议按 4 字段补齐。

#### 代码依据

- 同种子 17：`spiders/sku/sales.py:671-679`（init）、`:621-634`（`update_seeds`）、`:553-574`（`_before_request`）、`:714-716`/`:731-734`（parse mapping `{start}`）、`:740-744`（pipeline）。

#### 待确认事项

- `connector_tag` 与种子 17 相同；补爬调度是否平台侧另有字段注入待确认。

### 19. 【JD】商智品类列表

- seedId：`2109545170701193218`；seed_code：`JD_weekly`；**`standby_seed=1`（待命种子池，按规则 2 不配置 `batch_id`）**；`online_status=1`
- 调度：`【JingDong】商智品类列表-月销`（`2110708853936660482`，`schedule_run_flag=1` 启用，`version_address=spiders.sz.catgory_list.SzCategoryList`，`connector_tag=sz.catgory_list.SzCategoryList`）
- 对应代码：`spiders/sz/catgory_list.py:28` `class SzCategoryList(jd.V1)`
- 输出表：`webscraping_ecommerce_jd_shangzhi_category_list_weekly`（`spiders/sz/catgory_list.py:196` `self.Tables.sz_cat_list`）

#### 当前配置

```json
[]
```

#### 建议 fields JSON

```json
{
  "fields": [
    {"fieldName": "category3_id_raw", "fieldAliasName": ""},
    {"fieldName": "ct", "fieldAliasName": ""},
    {"fieldName": "seed_group_code", "fieldAliasName": ""}
  ]
}
```

#### 逐项动作

| 字段 | 代码中的性质 | 动作 | 说明 |
| --- | --- | --- | --- |
| `category3_id_raw` | 种子业务字段 | **新增** | download JSON `request.data.lastCateIds` 使用 `"{category3_id_raw}"`；`__main__` survey 示例值为 `"655"` |
| `ct` | 平台维护列 | **新增** | 现有分组惯例 |
| `seed_group_code` | 框架字段 | **新增（待确认是否必需）** | spider 不直接读取；`AUTO_TOPIC=True` 与 `before_pipline` 的 `add_seed_group_code_2_items` 会读取种子中的 `seed_group_code`；按现有分组惯例保留 |
| `batch_id` | 批次字段 | **不新增** | **规则 2：待命种子池不配置 `batch_id`**；`init.mapping` 已有 `'batch_id': {'factory': lambda: self.batch_id}` 在代码侧补齐 |
| `page` | 运行时字段 | **不新增** | `init.mapping` 设置 `'page': 1`；`turn_page` 翻页写回 |
| `$config` | 运行时字段 | **不新增** | 代码未使用 `$config` |

#### 修改原因

`category3_id_raw` 是接口请求的必需参数（`lastCateIds`），空配置会导致类目为空；`ct`/`seed_group_code` 按平台分组惯例补齐。按规则 2，待命池不配置 `batch_id`，代码 `init.mapping` 已用 `factory` 生成。

#### 代码依据

- `spiders/sz/catgory_list.py:40-50`：`init` 使用 `seeds_group`，`mapping` 为 `page=1`、`batch_id` 工厂 `self.batch_id`。
- `spiders/sz/catgory_list.py:110-121`：download JSON `"lastCateIds": ["{category3_id_raw}"]`、`"pageNum": 'int::{page}'`。
- `spiders/sz/catgory_list.py:167-197`：parse rules 提取 `category3_id_raw` 等；pipeline `row_keys = ["batch_id", "category1_id_raw", "opportunity_id"]`。
- `spiders/sz/catgory_list.py:206-233`：`before_pipline` 使用 `turn_page`，读取 `request.seeds.get('page')` 并写回 `page`。
- `spiders/sz/catgory_list.py:381-390`：`__main__` survey 示例含 `category3_id_raw`、`page`、`seed_group_code`、`batch_id` 等。

#### 待确认事项

- `seed_group_code` 是否必须由平台字段配置提供：该 spider 的 Kafka topic 是显式 `es_..._sz_cat_list`，但框架 `add_seed_group_code_2_items`/`AUTO_TOPIC` 仍读种子；如平台已自动下发可省略。
- `batch_id` 按规则 2 明确不加；`init.mapping` 的 `batch_id` 工厂会在代码侧提供。

### 20. 【JD】JD商智商机详情

- seedId：`2109547697815490561`；seed_code：`JD_weekly`；`standby_seed=0`；`online_status=1`
- 调度：`【JingDong】商智商机详情-月销`（`2111017788461379586`，`schedule_run_flag=0` 停用，`version_address=spiders.sz.rank_list.SzHotSkuList`，`connector_tag=sz.rank_list.SzHotSkuList`）
- 对应代码：`spiders/sz/rank_list.py:25` `class SzHotSkuList(jd.V1)`
- 输出表：`webscraping_ecommerce_jd_shangzhi_sku_list_weekly`（`spiders/sz/rank_list.py:153`）

#### 当前配置

```json
[]
```

#### 建议 fields JSON

```json
{
  "fields": [
    {"fieldName": "sku_id", "fieldAliasName": ""},
    {"fieldName": "ct", "fieldAliasName": ""},
    {"fieldName": "seed_group_code", "fieldAliasName": ""},
    {"fieldName": "batch_id", "fieldAliasName": ""}
  ]
}
```

#### 逐项动作

| 字段 | 代码中的性质 | 动作 | 说明 |
| --- | --- | --- | --- |
| `sku_id` | 种子业务字段 | **新增** | download JSON `data.opportunityId` 使用 `"{sku_id}"`；parse mapping `opportunity_id` 读 `{sku_id}`；`__main__` survey 示例用 `sku_id` 传机会 ID |
| `ct` | 平台维护列 | **新增** | 现有分组惯例 |
| `seed_group_code` | 框架字段 | **新增（待确认是否必需）** | spider 不直接读取；`AUTO_TOPIC=True`/`before_pipline` 读取种子 `seed_group_code`；按现有分组惯例保留 |
| `batch_id` | 批次字段 | **新增** | pipeline `row_keys` 含 `batch_id`；`init.mapping` 也有 `factory` 但按非待命池惯例保留字段 |
| `page` | 运行时字段 | **不新增** | `init.mapping` 默认 `page=1`；`turn_page` 写回 |
| `$config` | 运行时字段 | **不新增** | 代码未使用 `$config` |
| `seed_sku_id` | parse 字段（代码缺陷） | **待确认** | parse mapping 写 `"seed_sku_id": {"default": {'sku_id'}}`（`spiders/sz/rank_list.py:142` 是 Python set 字面量，不是 `"{sku_id}"` 字符串模板）；可能渲染异常，需代码确认/修复，不属于平台字段配置 |

#### 修改原因

`sku_id`（实际承载 opportunityId）是 download 请求的必需参数，空配置会导致 `opportunityId` 为空；`batch_id`/`seed_group_code` 用于 pipeline/框架追踪。

#### 代码依据

- `spiders/sz/rank_list.py:56-63`：`init` 使用 `seeds_group`，`mapping` 为 `page=1`、`batch_id` 工厂 `self.batch_id`。
- `spiders/sz/rank_list.py:72-81`：download JSON `"pageNum": "int::{page}"`、`"opportunityId": "{sku_id}"`。
- `spiders/sz/rank_list.py:138-143`：parse mapping `opportunity_id` 读 `{sku_id}`、`seed_sku_id` 默认值为 `{'sku_id'}`（set）。
- `spiders/sz/rank_list.py:154`：pipeline `row_keys = ["sku_id", "batch_id", "seed_sku_id"]`。
- `spiders/sz/rank_list.py:164-178`：`before_pipline` `turn_page` 读取 `request.seeds.get('page')` 并写回。
- `spiders/sz/rank_list.py:308-313`：`__main__` survey 示例为 `{"sku_id": "18272785496198271465", "page": 1}`。

#### 待确认事项

- `seed_sku_id` 的 set 字面量是代码缺陷，可能影响 Kafka 行字段；本次不改代码，仅记录。
- 种子表列 `sku_id` 是否承载 opportunityId 需结合平台数据确认（survey 示例支持该用法）。
- 调度 `schedule_run_flag=0`（停用）。

### 21. 【JD】店铺信息

- seedId：`1952194178177241090`；seed_code：`JD_weekly`；`standby_seed=0`；`online_status=1`
- 调度：`【JingDong】店铺信息`（`1661970204388167681`，`schedule_run_flag=0` 停用，`version_address=spiders.shop.info.V1`，`connector_tag=shop_info_V1`）
- 对应代码：`spiders/shop/info.py:19` `class V1(jd.V1)`
- 输出表：`webscraping_ecommerce_jd_shop_info_v2`（`spiders/shop/info.py:252` `self.Tables.shop_info`）

#### 当前配置

```json
[]
```

#### 建议 fields JSON

```json
{
  "fields": [
    {"fieldName": "shop_id", "fieldAliasName": ""},
    {"fieldName": "ct", "fieldAliasName": ""},
    {"fieldName": "seed_group_code", "fieldAliasName": ""},
    {"fieldName": "batch_id", "fieldAliasName": ""}
  ]
}
```

#### 逐项动作

| 字段 | 代码中的性质 | 动作 | 说明 |
| --- | --- | --- | --- |
| `shop_id` | 种子业务字段 | **新增** | 3 个 download 接口均使用 `{shop_id}`；`is_success` 也检查 `request["shop_id"]` |
| `ct` | 平台维护列 | **新增** | 现有分组惯例 |
| `seed_group_code` | 框架/解析字段 | **新增** | parse mapping `{seed_group_code}`；解析函数/QC 读取；`AUTO_TOPIC=True` |
| `batch_id` | 批次字段 | **新增** | parse mapping `{batch_id}`；解析函数/QC 读取 |
| `$config` | 运行时字段 | **不新增** | `init.mapping` 默认 `$config=0`；`before_pipline` 的 `next_step` 会推进接口 |

#### 修改原因

空配置会让 3 个店铺接口的 `shopId`/`venderIds` 为空，parse mapping 的 `batch_id`/`seed_group_code` 为空。

#### 代码依据

- `spiders/shop/info.py:102-110`：`init` 使用 `seeds_group`，`mapping` 为 `$config` 默认 `0`。
- `spiders/shop/info.py:132`、`:146`、`:188`：download data/url 使用 `{shop_id}`。
- `spiders/shop/info.py:223-254`：parse mapping 使用 `{batch_id}`、`{seed_group_code}`，pipeline `row_keys=["shop_id"]`。
- `spiders/shop/info.py:326-351`：QC 读取 `shop_id`、`seed_group_code`、`batch_id`、`$config`。
- `spiders/shop/info.py:360-427`：自定义解析使用 `seed.get("shop_id")`、`seed.get("seed_group_code")`、`self.batch_id`。
- `spiders/shop/info.py:20`：`AUTO_TOPIC = True`。

#### 待确认事项

- 调度 `schedule_run_flag=0`（停用）。

### 22. 【JD】搜索页拓展

- seedId：`1952193160717914113`；seed_code：`JD_monthly`；**`standby_seed=1`（待命种子池）**；`online_status=1`
- 调度：`【JingDong】店铺搜索（月度）`（`1684759740305494018`，`schedule_run_flag=1` 启用，`version_address=spiders.shop.search.V1`，`connector_tag=shop_search_V1`）
- 对应代码：`spiders/shop/search.py:14` `class V1(jd.V1)`
- 输出表：`webscraping_ecommerce_jd_shop_info_v2`（`spiders/shop/search.py:114` `self.Tables.shop_info`）

#### 当前配置

```json
[
  {"fieldName": "source", "fieldAliasName": "keyword"},
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": "seed_group_code"}
]
```

#### 建议 fields JSON

**不需要**（`current_fields` 非空，按规则 1 保持现状，不新增、不删除、不改别名）。

#### 逐项动作

| 字段 | 动作 | 说明 |
| --- | --- | --- |
| `source`（别名 `keyword`） | **不修改** | 现有配置用 `source→keyword` 提供搜索关键词；代码模板使用 `{keyword}`；别名注入语义待确认但不改动 |
| `ct` | **不修改** | 平台维护列 |
| `seed_group_code` | **不修改** | 已有同名别名；QC 与 `AUTO_TOPIC` 需要 |
| `keyword` | **不新增** | 已通过 `source→keyword` 别名覆盖 |
| `page` | **不新增** | `init.mapping` 默认 `1`；`turn_page` 写回 |
| `batch_id` | **不新增** | `init.mapping` 默认 `self.batch_id`；且待命池按规则 2 不配置 |
| `$config` | **不新增** | `init.mapping` 默认 `0` |

#### 修改原因

现有 3 个字段覆盖 `shop.search.V1` 的外部依赖：`keyword` 由 `source` 别名提供，`page`/`batch_id`/`$config` 由 `init.mapping` 提供，`seed_group_code` 用于 QC。按规则 1 保持现状。

#### 代码依据

- `spiders/shop/search.py:54-64`：`init` 使用 `seeds_group`，`mapping` 为 `$config` 默认 `0`、`batch_id` 默认 `self.batch_id`、`page` 默认 `1`。
- `spiders/shop/search.py:75`：download body 使用 `"key": "{keyword}"`、`"page": {page}`。
- `spiders/shop/search.py:104-114`：parse mapping 提取 `shop_id`/`shop_name`/`vender_id`。
- `spiders/shop/search.py:125-155`：`record_qc` 读取 `keyword`、`page`、`seed_group_code`、`batch_id`。
- `spiders/shop/search.py:14`：`AUTO_TOPIC = True`。

#### 待确认事项

- 现有 `source→keyword` 别名实际注入值是否为搜索关键词（`source` 列内容语义）未实测；按规则 1 不改动，仅记录。
- 待命池未配置 `batch_id`，符合规则 2；代码侧 `init.mapping` 提供 `batch_id`。

### 23. 【JD】日度店铺列表遍历

- seedId：`1952210005077200897`；seed_code：`JD_weekly`；**`standby_seed=1`（待命种子池）**；`online_status=1`
- 调度：`【JingDong】店铺遍历（日度）`（`1717734842126946305`，`schedule_run_flag=1` 启用，`version_address=spiders.shop.traverse.Daily`，`connector_tag=shop_traverse_Daily`）
- 对应代码：`spiders/shop/traverse.py:788` `class Daily(PCNew)`；基类 `spiders/shop/traverse.py:80` `class PCNew(jd.V1)`
- 输出表：`webscraping_ecommerce_jd_spu_info_daily`（`spiders/shop/traverse.py:817`）

#### 当前配置

```json
[
  {"fieldName": "shop_id", "fieldAliasName": ""},
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": ""},
  {"fieldName": "frequency", "fieldAliasName": ""},
  {"fieldName": "swa_level", "fieldAliasName": ""}
]
```

#### 建议 fields JSON

**不需要**（`current_fields` 非空，按规则 1 保持现状，不新增、不删除、不改别名）。

#### 逐项动作

| 字段 | 动作 | 说明 |
| --- | --- | --- |
| `shop_id` | **不修改** | download 与 parse mapping/QC 使用 |
| `ct` | **不修改** | 平台维护列 |
| `seed_group_code` | **不修改** | parse mapping/QC 使用 |
| `frequency` | **不修改** | parse mapping 与 QC 使用 |
| `swa_level` | **不修改** | parse mapping 与 QC 使用 |
| `batch_id` | **不新增** | **规则 2：待命池不配置 `batch_id`**；`Daily.init.mapping` 已有 `batch_id` 工厂 |
| `$config` / `page` | **不新增** | `init.mapping` 默认 `$config=0`、`page=1` |

#### 修改原因

现有 5 字段覆盖 `PCNew`/`Daily` 对种子的外部依赖；`batch_id`/`$config`/`page` 由 `init.mapping` 在代码侧补齐，且待命池按规则 2 不配置 `batch_id`。按规则 1 保持现状。

#### 代码依据

- `spiders/shop/traverse.py:796-820`：Daily `init` 使用 `seeds_group`，`mapping` 为 `$config` 默认 `0`、`batch_id` 工厂 `self.batch_id`、`page` 默认 `1`；pipeline `row_keys=['batch_id','frequency','sku_id']`。
- `spiders/shop/traverse.py:140`、`:180`、`:219`：download 使用 `{shop_id}`、`{page}` 等模板。
- `spiders/shop/traverse.py:260-314`：PCNew parse mapping 使用 `{frequency}`、`{swa_level}`、`{seed_group_code}`、`{shop_id}`、`self.batch_id`。
- `spiders/shop/traverse.py:449-475`：QC 读取 `shop_id`、`frequency`、`swa_level`、`seed_group_code`、`page`。
- `spiders/shop/traverse.py:621-622`：`shop_id = request.seeds.get("shop_id", '')`。

#### 待确认事项

- 待命池不配置 `batch_id` 符合规则 2；代码侧 `init.mapping` 已提供。

### 24. 【JD】spu评论数_补爬

- seedId：`2104467663812521985`；seed_code：`JD_monthly`；`standby_seed=0`；`online_status=1`
- 调度 1：`【JingDong】总销-月销-AI购spu总评补爬`（`2118244919314599937`，`schedule_run_flag=0` 停用，`version_address=spiders.sku.aigo_spu_comment.V1`，`connector_tag=spiders.sku.aigo_spu_comment.V1`）
- 调度 2：`【JingDong】总销-月销-京东京造spu总评补爬`（`2123730504425082882`，`schedule_run_flag=0` 停用，`version_address=spiders.sku.comment.info.WeeklySpu`，`connector_tag=spiders.sku.comment.info.WeeklySpu`）
- 调度 3：`【JingDong】总销-月销-优惠券spu总销补爬`（`2123728256728674305`，`schedule_run_flag=0` 停用，`version_address=spiders.sku.sku_popup_sale.V1`，`connector_tag=spiders.sku.sku_popup_sale.V1`）
- 对应代码：
  - `spiders/sku/aigo_spu_comment.py:35` `class V1(jd.V1)`
  - `spiders/sku/comment/info.py:2429` `class WeeklySpu(jd.V1)`
  - `spiders/sku/sku_popup_sale.py:40` `class V1(jd.V1)`
- 输出表：`webscraping_ecommerce_jd_spu_comment_weekly`、`webscraping_ecommerce_jd_sales_weekly`

#### 当前配置

```json
[]
```

#### 建议 fields JSON（多 spider 合并）

```json
{
  "fields": [
    {"fieldName": "sku_id", "fieldAliasName": ""},
    {"fieldName": "ct", "fieldAliasName": ""},
    {"fieldName": "seed_group_code", "fieldAliasName": ""},
    {"fieldName": "category3_id_raw", "fieldAliasName": "category"},
    {"fieldName": "swa_level", "fieldAliasName": ""},
    {"fieldName": "batch_id", "fieldAliasName": ""}
  ]
}
```

#### 逐项动作

| 字段 | 代码中的性质 | 动作 | 说明 |
| --- | --- | --- | --- |
| `sku_id` | 种子业务字段 | **新增** | 三个 spider 都读：aigo_spu `split_seeds`/`prepare_request`/parse；WeeklySpu body/parse/QC；popup_sale download/parse/QC |
| `ct` | 平台维护列 | **新增** | 现有分组惯例（同 spider 组合的种子 25 已配置 `ct`） |
| `seed_group_code` | 框架/解析字段 | **新增** | aigo_spu QC；WeeklySpu pipeline `row_keys`/QC；popup_sale QC；三个 spider 均 `AUTO_TOPIC=True` |
| `category3_id_raw`（别名 `category`） | 种子列 + 平台别名 | **新增（待确认别名语义）** | `aigo_spu_comment.prepare_request` 读 `request["category"]`（格式要求 `一级;二级;三级`），缺失/非法时回退 `"9987;653;655"`；同 spider 组合的种子 25 已配置 `category3_id_raw→category`（沿用既有模式，不新增非表列常量） |
| `swa_level` | 种子字段 | **新增** | WeeklySpu parse mapping 使用 `{swa_level}`；种子 25 未配置（按规则 1 不改种子 25） |
| `batch_id` | 批次字段 | **新增** | aigo_spu QC 读取；popup_sale parse mapping `{batch_id}`/QC；WeeklySpu pipeline `row_keys`/QC |
| `page` / `score` / `aggr` | 运行时字段（非表列常量） | **不新增** | WeeklySpu `init.mapping` 默认 `page=1`、`score=0`、`aggr=1`；种子 25 现有 `1→page`/`0→score`/`1→aggr` 常量别名不改，但空配置种子不盲加 |
| `$config` | 运行时字段 | **不新增** | 三个 spider 均未依赖种子 `$config` |
| `client_version` / `shop_type` | 可选运行时字段 | **待确认/不新增** | aigo_spu `prepare_request` 有默认值（`CLIENT_VERSION="15.6.30"`、`shop_type="0"`），现有配置未见该列 |

#### 修改原因

三个 spider 共用一个种子分组，取并集后必需字段为 `sku_id`、`seed_group_code`、`batch_id`、`swa_level`，以及 `aigo_spu_comment` 读取的 `category`（通过既有 `category3_id_raw→category` 别名模式）。`page`/`score`/`aggr` 由 `WeeklySpu.init.mapping` 默认，不需要作为非表列字段新增。

#### 代码依据

- `spiders/sku/aigo_spu_comment.py:46`：`init` 使用 `seeds_group`。
- `spiders/sku/aigo_spu_comment.py:88-101`：parse mapping `spu_id`/`sku_id` 读 `{sku_id}`；pipeline `row_keys=["sku_id","batch_id","seed_group_code","source"]`。
- `spiders/sku/aigo_spu_comment.py:124-134`：QC 读取 `sku_id`、`batch_id`、`seed_group_code`。
- `spiders/sku/aigo_spu_comment.py:146-156`：`prepare_request` 读取 `request["sku_id"]`、`request["category", "9987;653;655"]`、`request["client_version", CLIENT_VERSION]`；`:182` 读取 `request["shop_type", "0"]`。
- `spiders/sku/comment/info.py:2503-2515`：WeeklySpu `init` 使用 `seeds_group`，`mapping` 默认 `page=1`、`score=0`、`aggr=1`，`reader_kwargs` 指定 `swa_level`。
- `spiders/sku/comment/info.py:2497`：body 使用 `{sku_id}`；`:2522-2529` parse mapping 使用 `{page}`、`{sku_id}`、`{swa_level}`；`:2536-2540` `row_keys` 含 `batch_id`、`seed_group_code`。
- `spiders/sku/comment/info.py:2551-2559`：WeeklySpu `record_qc` 读取 `sku_id`、`seed_group_code`、`page`、`score`、`batch_id`。
- `spiders/sku/sku_popup_sale.py:66-68`、`:150-152`、`:170-180`：同种子 1（`{sku_id}`、`{batch_id}`、QC `seed_group_code`）。
- 既有配置样例：种子 25 `current_fields` 含 `sku_id`、`ct`、`seed_group_code`、`category3_id_raw→category`、`1→page`、`0→score`、`1→aggr`、`batch_id`。

#### 待确认事项

- `category3_id_raw` 的值格式是否满足 `aigo_spu_comment` 要求的 `一级;二级;三级` 三段分号格式；若不满足会回退默认类目（不报错）。别名注入语义本次未实测，沿用种子 25 既有模式。
- `swa_level`：种子 25 现有配置未包含，但 WeeklySpu 模板读取 `{swa_level}`；种子 24 建议新增，种子 25 按规则 1 不改。
- `page`/`score`/`aggr` 的常量别名模式（`1→page` 等）语义未验证；种子 24 不新增，依赖 `init.mapping` 默认值。
- 三个调度均 `schedule_run_flag=0`（停用）。

### 25. 【JD】spu评论数_公司拓展补爬

- seedId：`2122622722102456321`；seed_code：`JD_monthly`；`standby_seed=0`；`online_status=1`
- 调度 1：`【JingDong】总销-月销-AI购spu总评补爬-第二波`（`2123731044131344386`，`schedule_run_flag=1` 启用，`version_address=spiders.sku.aigo_spu_comment.V1`，`connector_tag=spiders.sku.aigo_spu_comment.V1`）
- 调度 2：`【JingDong】总销-月销-京东京造spu总评补爬-第二波`（`2123731268838731778`，`schedule_run_flag=0` 停用，`version_address=spiders.sku.comment.info.WeeklySpu`，`connector_tag=spiders.sku.comment.info.WeeklySpu`）
- 调度 3：`【JingDong】总销-月销-优惠券spu总销补爬-第二波`（`2123731198636920833`，`schedule_run_flag=0` 停用，`version_address=spiders.sku.sku_popup_sale.V1`，`connector_tag=spiders.sku.sku_popup_sale.V1`）
- 对应代码：同种子 24（`aigo_spu_comment.V1`、`comment.info.WeeklySpu`、`sku_popup_sale.V1`）

#### 当前配置

```json
[
  {"fieldName": "sku_id", "fieldAliasName": ""},
  {"fieldName": "ct", "fieldAliasName": ""},
  {"fieldName": "seed_group_code", "fieldAliasName": "seed_group_code"},
  {"fieldName": "category3_id_raw", "fieldAliasName": "category"},
  {"fieldName": "1", "fieldAliasName": "page"},
  {"fieldName": "0", "fieldAliasName": "score"},
  {"fieldName": "1", "fieldAliasName": "aggr"},
  {"fieldName": "batch_id", "fieldAliasName": ""}
]
```

#### 建议 fields JSON

**不需要**（`current_fields` 非空，按规则 1 保持现状，不新增、不删除、不改别名）。

#### 逐项动作

| 字段 | 动作 | 说明 |
| --- | --- | --- |
| `sku_id` | **不修改** | 三个 spider 都需要 |
| `ct` | **不修改** | 平台维护列 |
| `seed_group_code` | **不修改** | 已有同名别名；pipeline/QC 需要 |
| `category3_id_raw`（别名 `category`） | **不修改** | 既有别名模式；`aigo_spu_comment` 读取 `category` |
| `1`（别名 `page`） | **不修改** | 既有常量别名；`WeeklySpu` 也由 init 默认 page |
| `0`（别名 `score`） | **不修改** | 既有常量别名 |
| `1`（别名 `aggr`） | **不修改** | 既有常量别名 |
| `batch_id` | **不修改** | popup/QC/pipeline 需要 |
| `swa_level` | **不新增** | WeeklySpu 模板读取 `{swa_level}`，当前配置未含；按规则 1 保持现状，仅记录为既有缺口待确认 |
| `$config` | **不新增** | 三个 spider 未依赖种子 `$config` |

#### 修改原因

该分组 `current_fields` 非空，按规则 1 一律不修改。现有配置已覆盖 `sku_id`、`seed_group_code`、`category`、`batch_id` 及 `page`/`score`/`aggr` 常量别名；其中 `swa_level` 未配置是既有状态，是否影响 WeeklySpu 的 `{swa_level}` 输出需业务确认，但不在本次修改范围内。

#### 代码依据

- 同种子 24：`spiders/sku/aigo_spu_comment.py:46`、`:88-101`、`:146-156`；`spiders/sku/comment/info.py:2503-2515`、`:2522-2540`、`:2551-2559`；`spiders/sku/sku_popup_sale.py:150-152`、`:170-180`。
- `spiders/sku/comment/info.py:2526`：WeeklySpu parse mapping `"swa_level": {"default": "{swa_level}"}`。

#### 待确认事项

- `swa_level` 缺失：种子 25 现有配置无该字段，WeeklySpu 模板 `{swa_level}` 会渲染为空字符串；按规则 1 不改，后续如需修复另行审批。
- `1→page`、`0→score`、`1→aggr` 常量别名的实际注入语义未通过本次静态分析验证，保持现状。

### 26. 【JD】手机排行榜

- seedId：`2095341945890627586`；seed_code：`JD_weekly`；`standby_seed=0`；`online_status=1`
- 调度：`【JingDong】手机排行榜列表-月销`（`2095351662934994946`，`schedule_run_flag=1` 启用，`version_address=spiders.rank_list.RankList`，`connector_tag=spiders.rank_list.RankList`）
- 对应代码：`spiders/rank_list.py:18` `class RankList(jd.V1)`
- 输出表：`webscraping_ecommerce_jd_rank_weekly`（`spiders/rank_list.py:399`）

#### 当前配置

```json
[]
```

#### 建议 fields JSON

```json
{
  "fields": [
    {"fieldName": "rank_id", "fieldAliasName": ""},
    {"fieldName": "ct", "fieldAliasName": ""},
    {"fieldName": "seed_group_code", "fieldAliasName": ""},
    {"fieldName": "batch_id", "fieldAliasName": ""}
  ]
}
```

#### 逐项动作

| 字段 | 代码中的性质 | 动作 | 说明 |
| --- | --- | --- | --- |
| `rank_id` | 种子业务字段 | **新增** | download params `rankId`、storage URL `{rank_id}_{rank_type}.json`；parse mapping `rank_id`/`seed_spu_id` 读 `{rank_id}` |
| `ct` | 平台维护列 | **新增** | 现有分组惯例 |
| `seed_group_code` | 框架/QC 字段 | **新增** | QC 读取 `seed_group_code`；`AUTO_TOPIC=True` |
| `batch_id` | 批次字段 | **新增** | parse mapping `self.batch_id`；pipeline `row_keys` 含 `batch_id` |
| `rank_type` | 种子字段/运行时默认 | **待确认** | `init.mapping` 默认 `rank_type=10`；download 使用 `{rank_type}`，`set_rank_type` 用 `seeds.get("rank_type",10)`；若种子表有 `rank_type` 列且值非 10，需新增字段，否则代码固定用 10 |
| `$config` | 运行时字段 | **不新增** | `init.mapping` 默认 `$config=1`（优先 storage 接口，404 回退 pro） |

#### 修改原因

`rank_id` 是排行榜请求的核心参数，空配置会导致 `rankId` 和 storage JSON 文件名都为空；`batch_id`/`seed_group_code` 用于 pipeline/QC。`rank_type` 默认 10 能否覆盖所有种子需确认。

#### 代码依据

- `spiders/rank_list.py:196-202`：`init` 使用 `seeds_group`，`mapping` 为 `$config` 默认 `1`、`rank_type` 默认 `10`。
- `spiders/rank_list.py:212-220`：download params `rankId` 使用 `{rank_id}`、`rankType` 使用 `{rank_type}`。
- `spiders/rank_list.py:240`：storage URL `https://storage.jd.com/rank-core/CommonRanking_prod/{rank_id}_{rank_type}.json`。
- `spiders/rank_list.py:307-312`、`:377-382`：parse mapping 使用 `self.batch_id`、`{rank_id}`、`{rank_type}`、`seed_spu_id`。
- `spiders/rank_list.py:400`：pipeline `row_keys = ["sku_id", "batch_id", "seed_spu_id", "rank_id"]`。
- `spiders/rank_list.py:460-476`：`set_rank_type` 读取 `seeds.get("rank_type",10)`；QC 读取 `rank_id`、`seed_group_code`、`batch_id`。
- `spiders/rank_list.py:790-794`：注释 survey 示例含 `rank_id`、`rank_type`、`seed_group_code`。

#### 待确认事项

- `rank_type` 是否为种子表列、种子行是否带非 10 值：未核验 `tableInfo`；确认后再决定是否加入建议 JSON。
- 调度启用（flag 1），空配置影响当前线上运行，建议优先处理 `rank_id`。

### 27. 【JD】sku价格-排行榜sku总评销量

- seedId：`1986316162234257410`；seed_code：`JD_weekly`；`standby_seed=0`；`online_status=1`
- 调度：`【JingDong】排行榜sku价格补爬-月销`（`2097597652424761346`，`schedule_run_flag=0` 停用，`version_address=spiders.sku.price.WeeklyPriority`，`connector_tag=sku_price_WeeklyPriority`）
- 对应代码：`spiders/sku/price.py:631` `class WeeklyPriority(price_single.PriceBase)`（同种子 12）

#### 当前配置

```json
[]
```

#### 建议 fields JSON

```json
{
  "fields": [
    {"fieldName": "sku_id", "fieldAliasName": ""},
    {"fieldName": "ct", "fieldAliasName": ""},
    {"fieldName": "seed_group_code", "fieldAliasName": ""},
    {"fieldName": "frequency", "fieldAliasName": ""},
    {"fieldName": "swa_level", "fieldAliasName": ""},
    {"fieldName": "batch_id", "fieldAliasName": ""}
  ]
}
```

#### 逐项动作

| 字段 | 动作 | 说明 |
| --- | --- | --- |
| `sku_id` | **新增** | download 模板、parse mapping、`init.mapping` |
| `ct` | **新增** | 现有分组惯例 |
| `seed_group_code` | **新增** | parse mapping/QC、`AUTO_TOPIC` |
| `frequency` | **新增** | parse mapping `{frequency}` |
| `swa_level` | **新增** | parse mapping `{swa_level}`、`reader_kwargs` |
| `batch_id` | **新增** | pipeline `row_keys`、parse mapping/QC `self.batch_id` |
| `$config` | **不新增** | `PriceBase.set_config` 运行时写入 `GLOBAL_CONFIG_ID` |
| `tag` | **待确认** | parse mapping `{tag}`；列未确认 |

#### 修改原因

与种子 12 共用 `price.WeeklyPriority`，字段依赖一致；空配置导致价格接口 `{sku_id}`、parse mapping 的 `frequency`/`swa_level` 为空。

#### 代码依据

- 同种子 12：`spiders/sku/price.py:645-691`；`spiders/sku/price_single.py:281-489`（`{sku_id}`）、`:522-668`（parse mapping）、`:1004-1008`（`set_config`）、`:717-728`（QC）。
- `spiders/sku/price.py:631-633`：`class WeeklyPriority(price_single.PriceBase)`、`AUTO_TOPIC = True`。

#### 待确认事项

- `tag` 是否为种子表列待确认；调度 `schedule_run_flag=0`（停用）。

### 28. 【JD】sku属性-排行榜sku总评销量

- seedId：`1986316344761978882`；seed_code：`JD_weekly`；`standby_seed=0`；`online_status=1`
- 调度：`【JingDong】排行榜sku属性补爬-月销`（`2097597873314275329`，`schedule_run_flag=0` 停用，`version_address=spiders.sku.attribute.WeeklyPriority`，`connector_tag=sku_attribute_WeeklyPriority`）
- 对应代码：`spiders/sku/attribute.py:1595` `class WeeklyPriority(PC)`（同种子 13/14）

#### 当前配置

```json
[]
```

#### 建议 fields JSON

```json
{
  "fields": [
    {"fieldName": "sku_id", "fieldAliasName": ""},
    {"fieldName": "ct", "fieldAliasName": ""},
    {"fieldName": "seed_group_code", "fieldAliasName": ""},
    {"fieldName": "frequency", "fieldAliasName": ""},
    {"fieldName": "swa_level", "fieldAliasName": ""},
    {"fieldName": "batch_id", "fieldAliasName": ""}
  ]
}
```

#### 逐项动作

| 字段 | 动作 | 说明 |
| --- | --- | --- |
| `sku_id` | **新增** | PC download/parse/`init.mapping` |
| `ct` | **新增** | 现有分组惯例 |
| `seed_group_code` | **新增** | PC parse mapping/QC、`AUTO_TOPIC` |
| `frequency` | **新增** | PC parse mapping/`_parse` |
| `swa_level` | **新增** | PC parse mapping/`reader_kwargs` |
| `batch_id` | **新增** | QC/日志 `self.batch_id`；按惯例带上 |
| `$config` | **不新增** | init 默认 `1` |
| `product_attribute_detail` | **不新增** | 运行时由 `_parse_attribute_detail` 的 `put_seeds` 注入 |

#### 修改原因

与种子 13/14 共用 `attribute.WeeklyPriority`，字段依赖一致；空配置会导致属性页 `{sku_id}` 与 parse mapping 的 `frequency`/`swa_level`/`seed_group_code` 为空。

#### 代码依据

- 同种子 13：`spiders/sku/attribute.py:1610-1619`（init）、`:284-399`（parse mapping）、`:406-600`（download `{sku_id}`）、`:981-986`（运行时 `product_attribute_detail`）。
- `spiders/sku/attribute.py:1595-1599`：`class WeeklyPriority(PC)`、`AUTO_TOPIC = True`。

#### 待确认事项

- 调度 `schedule_run_flag=0`（停用）。

### 29. 【JD】spu评论数_热卖店铺搜索

- seedId：`2104464198432419841`；seed_code：`JD_monthly`；`standby_seed=0`；`online_status=1`
- 调度：`【JingDong】热卖搜索（spu评论数）-月销`（`2104857622892285953`，`schedule_run_flag=1` 启用，`version_address=spiders.shop.pc_search_sales.PcSearchSales`，`connector_tag=category_list_spu_comment_count`）
- 对应代码：`spiders/shop/pc_search_sales.py:71` `class PcSearchSales(jd.V1)`
- 输出表：`webscraping_ecommerce_jd_spu_comment_weekly`（`spiders/shop/pc_search_sales.py:441`）

#### 当前配置

```json
[]
```

#### 建议 fields JSON

```json
{
  "fields": [
    {"fieldName": "shop_id", "fieldAliasName": ""},
    {"fieldName": "shop_name", "fieldAliasName": ""},
    {"fieldName": "ct", "fieldAliasName": ""},
    {"fieldName": "seed_group_code", "fieldAliasName": ""},
    {"fieldName": "batch_id", "fieldAliasName": ""}
  ]
}
```

#### 逐项动作

| 字段 | 代码中的性质 | 动作 | 说明 |
| --- | --- | --- | --- |
| `shop_id` | 种子业务字段 | **新增** | parse mapping `seed_sku_id` 读 `{shop_id}`；pipeline `row_keys` 含 `seed_sku_id` |
| `shop_name` | 种子业务字段 | **新增** | download `keyword` 模板 `{shop_name}`；parse mapping `keyword` 读 `{shop_name}`；`check_response_success` 读取 |
| `ct` | 平台维护列 | **新增** | 现有分组惯例 |
| `seed_group_code` | 框架字段 | **新增（待确认是否必需）** | spider 不直接读取；`AUTO_TOPIC=True`/`before_pipline` 读取种子 `seed_group_code`；按现有分组惯例保留 |
| `batch_id` | 批次字段 | **新增** | parse mapping `self.batch_id`；pipeline `row_keys` 含 `batch_id` |
| `page` | 运行时字段 | **不新增** | `init.mapping` 默认 `page=1`；`my_next_step`/`turn_page` 写回 |
| `$config` | 运行时字段 | **不新增** | 代码 `seeds.get("$config",0)` 兜底；`my_next_step` 运行时写 `$config=1` |
| `psid` / `ad_info` / `page_uuid` / `page_count` | 运行时字段 | **不新增** | 由第一步响应 `parse_search_params` + `my_next_step` 写入种子，初始种子不存在 |

#### 修改原因

空配置会导致第一页搜索请求 `keyword` 为空、第二页 `keyword` 为空、parse mapping 的 `seed_sku_id` 为空；`shop_id`/`shop_name` 是核心业务字段。

#### 代码依据

- `spiders/shop/pc_search_sales.py:267-273`：`init` 使用 `seeds_group`，`mapping` 为 `page` 默认 `1`。
- `spiders/shop/pc_search_sales.py:281-291`、`:324-332`、`:353`：download 使用 `{shop_name}`、`{page}`、`{psid}`、`{ad_info}`、`{page_uuid}`。
- `spiders/shop/pc_search_sales.py:202-206`：`my_next_step` 写 `page`、`page_uuid`、`psid`、`ad_info`、`page_count`、`$config=1`。
- `spiders/shop/pc_search_sales.py:375-382`、`:407-410`、`:426-429`：parse mapping 使用 `self.batch_id`、`{shop_name}`、`{page}`、`{shop_id}`。
- `spiders/shop/pc_search_sales.py:443`：pipeline `row_keys = ["sku_id", "batch_id", "seed_sku_id", "source"]`。
- `spiders/shop/pc_search_sales.py:454-463`：`__main__` survey 示例含 `shop_id`、`shop_name`、`seed_group_code`、`page`。

#### 待确认事项

- `seed_group_code` 是否必须由平台字段配置提供（spider 不直接读取，但框架 `AUTO_TOPIC` 依赖）。
- 调度启用（flag 1），空配置影响当前线上运行，建议优先处理 `shop_name`/`shop_id`。

### 30. 【JD】周度重点店铺列表遍历

- seedId：`1967775630079152129`；seed_code：`JD_weekly`；`standby_seed=0`；`online_status=1`
- 调度：`【JingDong】重点店铺遍历-月销`（`1967841873813426178`，`schedule_run_flag=1` 启用，`version_address=spiders.shop.traverse.WeeklyNormal`，`connector_tag=shop_traverse_WeeklyPriority`）
- 对应代码：`spiders/shop/traverse.py:827` `class WeeklyNormal(PCNew)`；基类 `spiders/shop/traverse.py:80` `class PCNew(jd.V1)`
- 输出表：`webscraping_ecommerce_jd_spu_info_weekly_v2`（`spiders/shop/traverse.py:860`）

#### 当前配置

```json
[]
```

#### 建议 fields JSON

```json
{
  "fields": [
    {"fieldName": "shop_id", "fieldAliasName": ""},
    {"fieldName": "ct", "fieldAliasName": ""},
    {"fieldName": "seed_group_code", "fieldAliasName": ""},
    {"fieldName": "frequency", "fieldAliasName": ""},
    {"fieldName": "swa_level", "fieldAliasName": ""},
    {"fieldName": "batch_id", "fieldAliasName": ""}
  ]
}
```

#### 逐项动作

| 字段 | 代码中的性质 | 动作 | 说明 |
| --- | --- | --- | --- |
| `shop_id` | 种子业务字段 | **新增** | download 多个 `{shop_id}` 模板；PCNew parse mapping `shop_id` 读 `{shop_id}`；代码 `request.seeds.get("shop_id")` |
| `ct` | 平台维护列 | **新增** | 现有分组惯例（同 spider Daily 已配置） |
| `seed_group_code` | 框架/解析字段 | **新增** | PCNew parse mapping `{seed_group_code}`；QC 读取；`AUTO_TOPIC=True` |
| `frequency` | 种子字段 | **新增** | PCNew parse mapping `{frequency}`；QC/日志读取 |
| `swa_level` | 种子字段 | **新增** | PCNew parse mapping `{swa_level}`；QC/日志读取 |
| `batch_id` | 批次字段 | **新增** | pipeline `row_keys` 含 `batch_id`；QC 读取 `seeds.get("batch_id")`；非待命池按惯例新增 |
| `$config` / `page` | 运行时字段 | **不新增** | `init.mapping` 默认 `$config=0`、`page=1` |
| `page_id` / `instance_id` / `prototype_id` / `template_id` / `appid` / `vender_id` / `url` | 运行时字段 | **不新增** | 由第一步 HTML 解析后 `put_seeds` 写入（`spiders/shop/traverse.py:635-647`、`:693-715`） |

#### 修改原因

空配置会让店铺首页 URL 的 `{shop_id}` 为空，parse mapping 的 `frequency`/`swa_level`/`seed_group_code` 为空；`batch_id` 在非待命池按现有配置惯例补齐。注意 `WeeklyNormal.init` 没有像 `Daily.init` 那样显式配置 `batch_id` 工厂，但框架 `air.py:2336` 会 `setdefault` 注入 `batch_id`；为与规则/既有分组一致仍建议配置 `batch_id` 字段。

#### 代码依据

- `spiders/shop/traverse.py:842-861`：WeeklyNormal `init` 使用 `seeds_group`，`mapping` 为 `$config` 默认 `0`、`page` 默认 `1`；pipeline `row_keys=['batch_id','sku_id']`。
- `spiders/shop/traverse.py:140`、`:161`、`:180`、`:219`：PCNew download 使用 `{shop_id}`、`{url}`、`{page}`、`{page_id}`、`{instance_id}`、`{prototype_id}`、`{template_id}`、`{appid}`、`{vender_id}`。
- `spiders/shop/traverse.py:260-314`：PCNew parse mapping 使用 `{frequency}`、`{swa_level}`、`{seed_group_code}`、`{shop_id}`、`self.batch_id`。
- `spiders/shop/traverse.py:449-475`、`:599-606`、`:728-735`：QC/日志读取 `shop_id`、`frequency`、`swa_level`、`batch_id`、`seed_group_code`。
- `spiders/shop/traverse.py:621-622`、`:635-647`、`:693-715`：运行时读取 `shop_id`，解析后写入 `appid`/`vender_id`/`page_id`/`page`/`$config` 等。
- `spiders/shop/traverse.py:788-820`：同基类 Daily 的 `init.mapping` 显式提供 `batch_id` 工厂，可作为字段集参照。

#### 待确认事项

- `WeeklyNormal.init` 未显式写 `batch_id` 工厂（Daily 有）；框架 `air.py:2336` 的 `setdefault` 会补 `batch_id`，但若平台字段配置不提供 `batch_id`，部分 QC 日志的 `response.request.seeds.get("batch_id")` 仍可能为空；建议按非待命池惯例配置 `batch_id`。
- 调度启用（flag 1），空配置影响当前线上运行，建议优先处理。

## 待确认

1. **种子表候选字段未核验**：输入 JSON 不含海外平台 `tableInfo` 返回，本次未查询平台/数据库。以下字段仅由代码/注释推断，写入前应通过 `getSeedFields` + `tableInfo` 核对列名与类型：
   - `spu_id`（种子 10 `HotSelling` 的 `seed_spu_id`/QC 读取，现有配置/注释 SQL 未见该列）。
   - `category` / `category3_id_raw`（种子 10 第二 download 模板 `{category}`；种子 24/25 使用 `category3_id_raw→category` 别名，别名注入语义未实测）。
   - `tag`（种子 12/27 价格 parse mapping `{tag}`）。
   - `rank_type`（种子 26 `RankList` 默认 10，若种子表有该列且值非 10 则需配置）。
   - `max_page`（种子 16 `comment.detail` 可选；现有配置未见）。
   - `dead_line`（种子 16 已建议；确认种子行是否维护真实值，否则退化为按 `page<100` 翻页）。
2. **复杂 config / 非表列常量别名**：种子 25 现有 `1→page`、`0→score`、`1→aggr` 属于既有常量别名模式，本次按规则 1 不修改；种子 24 空配置不盲加这些常量字段，依赖 `WeeklySpu.init.mapping` 默认值（`page=1`、`score=0`、`aggr=1`）。`$config` 在多个 spider 中由 `init.mapping`、`GLOBAL_CONFIG_ID` 或代码兜底提供，未作为平台字段建议；如平台实际要求由字段配置注入 `$config`，需另行确认。
3. **SpuInfo 代码与调度不匹配（种子 7）**：`spiders/sku/comment/info.py:3205-3207` 当前 `engine` 是 `doris` 且 SQL 写死 `seed_group_code='2104467663812521985'`、`batch_id='2026-11-30'`，`seeds_group` 被注释；调度绑定的是种子分组 `1967497500462534658`。需确认代码是否过时、是否应切回 `seeds_group`，否则字段配置不会生效。
4. **种子分组已下线（种子 8）**：`2011714908194459651` 的 `online_status=0` 且调度 `schedule_run_flag=0`；方案给出的字段仅作为重新启用时参考，不建议直接写入。
5. **测试调度/测试连接器**：种子 11 调度名为“代理测试”、`connector_tag=test1111`、`schedule_run_flag=0`；种子 13 的第二个调度为“百度测试”（`spiders.baidu.Baidu` 自行生成种子，不依赖平台字段）。是否配置/是否启用需业务确认。
6. **待命种子池（种子 19）**：`standby_seed=1`，按规则 2 不配置 `batch_id`；代码 `init.mapping` 已有 `batch_id` 工厂。需确认平台保存接口在缺少 `batch_id` 时不会报错，以及 `seed_group_code` 是否必须配置。
7. **代码侧发现的问题（本次不修改代码）**：
   - `spiders/sku/comment/catgory_list.py:302` Referer 使用 `{keyId}`，但 `seeds_group` 路径种子字段为 `keyword_id`（只有 `from_kafka` 路径把 `keyword_id` 映射为 `keyId`，`:256`）；可能渲染空 Referer。
   - `spiders/sz/rank_list.py:142` `"seed_sku_id": {"default": {'sku_id'}}` 是 Python set 字面量而非字符串模板 `"{sku_id}"`，可能影响 Kafka 行字段。
   - 种子 25 现有配置未包含 `swa_level`，而 `WeeklySpu` parse mapping 读取 `{swa_level}`（`spiders/sku/comment/info.py:2526`）；按规则 1 不改。
   - 种子 10 `HotSelling` 的 `spu_id`、`category` 依赖未确认列；`seed_sku_id` 可能为空。
8. **调度状态语义**：本方案按既有口径将 `schedule_run_flag=1` 记为启用、`0` 记为停用（非下线）；多数空配置分组调度为 0（停用），是否趁停用期预配置字段需平台/业务确认。
9. **海外平台写入链路边界**：`acquisition/海外采集平台种子分组字段配置流程.md` 仅对 JD 种子 5 抓包验证过 `getSeedFields` → `tableInfo` → `batchEditSeedField`，且尚无保存后接口回读；批量保存/覆盖语义、字段顺序、省略审计属性的最小请求体均未验证。本方案只输出建议，不执行任何平台写入；实际执行前应重新读取目标分组 `getSeedFields` 与 `tableInfo`，并确认字段名/别名/类型。
10. **`connector_tag` 平台语义**：`sku_expand_Weekly`、`sku_expand_Weekly_Sup`、`category_list_spu_comment_count`、`sku_price_WeeklyPriority`、`sku_attribute_WeeklyPriority`、`shop_traverse_WeeklyPriority` 等标识在仓库代码中未出现，属平台侧连接器配置；若连接器层会额外注入/过滤种子字段，需平台侧确认。

