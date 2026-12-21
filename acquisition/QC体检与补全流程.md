# 采集平台 QC 体检与补全流程

最后核验：2026-12-04（海外 JingDong 项目 31 个分组实跑；国内链路三个数据源连通性已验证，未全量跑）

## 定位

对一批种子分组做三件事：**读**现有 QC 配置和执行记录 → **检**按规则找出有问题的 QC 和缺口 → **写**修复文档（含可直接贴平台的 SQL）。本文只到文档，不含上传（上传见 [采集平台QC配置流程](采集平台QC配置流程.md)）。

**读完本文就按第四节模板出文**，文件名 `<项目或分组名> QC补全方案.md`。产物是两样，不是一样：检查报告 + 新增 QC SQL。只交报告不交 SQL 算未完成。修旧 QC 和补缺口并行，不互斥。

适用场景：按项目批量补齐调度 QC、拿到一批分组要审现有 QC 是否形同虚设、或要给某几个分组补特定类型的 QC。

执行顺序：一（定环境）→ 二（拉数据）→ 三（检）→ **五（实跑，写一条跑一条）** → 四（成文）→ 七（自检）。第五节是第四节的前置，不是后置。

## 一、输入与环境判断

**唯一必需输入：`seed_group_code` 列表**。来源不限，常见的三种：

| 来源 | 怎么拿到 | 注意 |
|---|---|---|
| 按项目拉全量 | 下面的 SQL，按 `project_name` 反查 | 自动带上调度状态和负责人；同一分组可能挂多个调度，按 `seed_group_code` 去重；已下线调度可先剔除 |
| 他人给的清单（表格 / 聊天） | 直接取 code 列 | 清单里附带的「缺口」「QC 模式」等描述只是线索，**必须按 3.1 重新核对**，不要照着写 |
| 单个分组 | 用户直接报 code | — |

按项目拉全量分组（海外 `sgp_mysql` / 国内 `DB2604300003` 同 SQL，国内 `p.project_name` 换成国内项目名）：

```sql
SELECT p.project_name, r.seed_id AS seed_group_code, c.seed_name,
       s.id AS schedule_id, s.schedule_name, s.status, s.batch_rule,
       GROUP_CONCAT(DISTINCT REPLACE(up.real_ower, ' ', '')) AS owners
FROM sandalwood.acq_schedule_seed_r r
JOIN sandalwood.acq_schedule s ON s.id = r.schedule_id AND s.del_flag = 0
JOIN sandalwood.acq_project p ON p.id = s.project_id AND p.del_flag = 0
LEFT JOIN sandalwood.report_seed_config c ON c.id = r.seed_id
LEFT JOIN sandalwood.acq_user_permission up
       ON up.business_type = 'SCHEDULE' AND up.business_id = s.id
WHERE p.project_name = '<项目名>' AND s.status <> '已下线'
GROUP BY p.project_name, r.seed_id, c.seed_name, s.id, s.schedule_name, s.status, s.batch_rule
ORDER BY r.seed_id
```

要按负责人筛，`WHERE` 加 `FIND_IN_SET('<邮箱>', REPLACE(up.real_ower, ' ', '')) > 0`（`real_ower` 可能逗号多人，不要 `LIKE`）。

### 环境判断

| 线索 | 海外 | 国内 |
|---|---|---|
| 项目 Git remote 主机 | `192.168.0.11` | `1.14.197.109` 等 |
| 清单/文档里提到的数据源 | `sgp_mysql` / `sgp_doris` | `DB2604300003` / `DB2606090013` |

**先定环境再查库**。本次踩坑：qc-checker-skill 文档写死了 `DB2604300003`，拿它查海外调度会查到同名已下线的国内调度，得出「全部已下线」的错误结论。

两环境数据源对照：

| 用途 | 海外 | 国内 |
|---|---|---|
| QC 策略配置 | `mcp__sgp_mysql__mysql_query` → `sandalwood.acq_auto_platforma_module_tactics` | `mcp__sandalwood__execute_datasource_sql` dbCode=`DB2604300003`，schema 同 |
| QC 执行记录 | 同上 → `acq_seed_qc_status`（常规）/ `report_qc_result_log`（实时） | 同上，表名同 |
| 种子表 / qc 表 / 结果表 | `mcp__sgp_doris__exec_query`，三段命名 `internal.web_scraping.<table>` | `execute_datasource_sql` dbCode=`DB2606090013`，`web_scraping.<table>` / `webscraping_seed.<table>` |
| 表结构 | `mcp__sgp_doris__get_table_schema` | `DESCRIBE` 或 `information_schema.COLUMNS` |
| spider 代码 | 项目仓库 `spiders/`（翻页逻辑、qc 表写入字段的真实来源） | 同 |

国内 `report_qc_result_log.qc_type` 比海外多：`准确性QC` / `完整性QC` / `异常值QC` / `唯一性QC` / `完整性QC-SQL`，海外只有 `时效性QC`。解析时不要写死。

## 二、读：拉齐 5 类数据

全部拉完再开始判断，不要边拉边下结论。

| # | 数据 | 怎么拉 | 用途 |
|---|---|---|---|
| 1 | 策略清单（元数据） | `SELECT module_id, id, tactics_name, tactics_type, del_flag, monitor_type, monitor_frequency, LENGTH(custom_param)` 按 `module_id IN (...)` | 先看每分组实时/常规/补爬条数，**不带 custom_param**，否则结果超长被截断 |
| 2 | 策略 SQL 全文 | 按 tactics_id 分批（每批 ≤32 条）拉 `custom_param` | 写新 QC 的范本；R10/R12 检查对象 |
| 3 | 种子配置 | `report_seed_config WHERE id IN (...)` → 解析 `msg_types` JSON | 拿 serviceTable / flipTable / requestTable 表名；判断"有没有翻页表可查" |
| 4 | 调度挂载 | `acq_schedule_seed_r JOIN acq_schedule` → `schedule_name` / `status` / `batch_rule` | 已下线的直接剔除；`schedule_name` 是查实时 QC 记录的键 |
| 5 | 执行记录 | 常规：`acq_seed_qc_status WHERE qc_type='常规'`；实时：`report_qc_result_log WHERE qc_type='时效性QC'` | R06 / R07 |

**MCP 返回格式坑**：
- `sgp_mysql` 返回 JSON 数组文本末尾拼了 `Query execution time: ...`，`JSON.parse` 前要 `raw.slice(0, raw.lastIndexOf("]") + 1)`
- `execute_datasource_sql` 返回 `{columns, rows:[{...}]}`，rows 是对象数组
- bigint 全部序列化成字符串，比对前统一 `String()`

## 三、检：四步，每步都可能推翻上一步

### 3.1 先核对「缺口线索」是不是真的缺，核完直接进「写」

不管清单怎么描述缺口（「缺翻页 QC」「缺种子覆盖」「未发现缺口」……），都是按关键词匹配出来的，**误报和漏判都常见**。本次 10 个标「有缺口」的：5 个真缺、5 个误报；标「未发现缺口」的里漏判 1 个。每条都要核：

**核对完立刻分三类，三类都有后续动作，不能停在「发现了问题」**：

| 核对结果 | 后续动作 |
|---|---|
| 真缺 | 进产出文档第四节：写 SQL → 本文第五节实跑 → 记结果 |
| 误报 | 进产出文档第一节：写明为什么是误报（查了哪张表哪个字段）。不写 SQL |
| 漏判（清单说没缺但实际有） | 同真缺 |

核对方法：

| 清单说 | 怎么核 | 本次结论 |
|---|---|---|
| 缺翻页 QC 表检查 / 连续性 / 正常结束 | 看 `msg_types` 有没有 flipTable；看 qc 表 schema 有没有 `current_page` / `total_page` / `has_more`；看 spider 有没有 `turn_page` | 5 个误报：都是单页接口，qc 表这三个字段全 null |
| 缺种子覆盖 | 看现有常规 QC 的 FROM/JOIN 有没有 `base_seed_fdc` | 2 个误报：已有「完整性QC」和种子表比 |
| 未发现缺口 | 不能信，照常跑 3.3 | 日度店铺遍历的「翻页QC」查的是 0 行空表，永远 pass |

**没有翻页表就不要写翻页 QC**。写出来也是查空表。

### 3.1b 现有 QC 有问题 ≠ 可以不补缺口

合规扫描（3.3）查出旧 QC 有问题（未过滤分组 / 查空表 / 阈值失配）是常态。处理原则：
- 旧 QC 的问题写进产出文档的第三节，逐条给处理方案，**只记不改**（除非用户明确授权改线上）
- 补缺口是独立的工作，不受旧 QC 问题影响。例：现有完整性 QC 查错了表，但「缺翻页 QC」这个缺口仍然要补
- 不要在文档末尾写「先修旧的，暂不新增」——这是把两件事强行二选一

### 3.2 弄清每个分组的种子格式和 join 键

这是最容易出错的地方。**同一种子表，不同分组存的字段完全不同，同一分组不同批次也可能变**：

| 分组 | 种子字段 | 结果表关联键 | 备注 |
|---|---|---|---|
| spu总销 | `sku_id`（单值） | `sales_weekly.seed_sku_id` | |
| 手机排行榜 | `rank_id` | `rank_weekly.rank_id` | qc 表 `seed_id` 也是 rank_id |
| 产品关键词 | `keyword_id` | qc 表 `seed_id` | 结果表没有 keyword_id |
| 热卖店铺搜索 | `shop_id` | `spu_comment_weekly.seed_sku_id`（pc_search_sales.py 把店铺 id 写在这） | 结果表没 shop_id |
| spu评论数_补爬 | `sku_id`：11-14 前是 100 个 sku 逗号拼接串，11-21 起改为每 sku 一行 | `sales_weekly.sku_id` / `spu_comment_weekly.spu_id` | **本次因拿旧批次格式套新 QC，误判现有 QC 是坏的**。写 QC 前先 `SELECT LENGTH(sku_id), COUNT(DISTINCT sku_id)` 看格式，并查最近 3 个批次 |

其他坑：
- 结果表 id 列类型不一（bigint / varchar），join 前统一 `CAST(... AS VARCHAR)`
- `shop_travel_qc.spu_count` 是当页商品数不是排序键，排序索引在 `seed` JSON 的 `$.data_index`
- 日度遍历种子表 2026-02 后不再写入，只能用 qc 表做翻页检查，不能做种子覆盖

### 3.3 按 qc-checker 规则跑合规扫描

规则定义见 qc-checker-skill `references/rule-definitions.md`。SQL 能机械判定的 5 条：

| 规则 | 判定 | 数据源 | 本次命中 |
|---|---|---|---|
| R01 实时+常规各≥1 | `tactics_type=20` 和 `=21` 各至少 1 条（`del_flag=0`） | 策略表 | 0 |
| R06 通过率 <80% | 常规：`acq_seed_qc_status` 45 天按 `(seed_id, tactics_id)` 聚合；实时：`report_qc_result_log` 30 天按 `qc_object` | 执行记录 | 16 |
| R07 连续 fail | 常规连续 ≥3 次（按 `qc_complete_time` 排序）；实时同 `batch_id` 内连续 ≥5 次 | 执行记录 | 14 |
| R10 引用表 ∉ msg_types | 正则抽 SQL 的 `FROM/JOIN <table>`，去掉 `webscraping_seed.*` 种子表，剩余必须 ∈ `msg_types[].tableName` | 策略 SQL + 种子配置 | 1 |
| R12 分组隔离 / 空结果绕过 | ① SQL 不含 `${seed_group_code}` 且不含 `base_seed_fdc` → 未隔离；② `CASE WHEN count(1) THEN 0 ELSE 1` 形式 → 空表 pass | 策略 SQL | 15 |

实现要点：
- R10 正则要跳过 CTE 名和子查询别名（`t`/`t1`/`s`/`r`/`seed`/`merged`/`data_count`），否则全是误报
- R07 实时 QC：日度/月度调度启动前几小时必然 fail（实时 QC 24 小时轮询，任务没启动就没写入），**只有启动后持续 fail 才算断流**
- `acq_seed_qc_status.qc_result_info` 格式 `{QC名} -> {SQL} -> {{isPass=1,Count=3021124}}`，能直接看到历史返回值，调阈值时用
- 常规 QC 结果在 `acq_seed_qc_status`，**不在** `report_qc_result_log`（那张只有时效性 QC）。本次因此误报"120 天零执行记录"

### 3.4 翻页类 QC 的判定逻辑要对着 spider 代码定

翻页三种检查不是每个 spider 都能做：

| 检查 | 需要 | 做不了的情况 |
|---|---|---|
| 翻页 QC 表检查 | qc 表有 `current_page` / `total_page` / `has_more` | 字段全 null → 单页接口 |
| 正常结束 | 最后一页满足 `has_more=0` 或 `page >= total_page` | `has_more` 全 0、`total_page` 全 null（`shop_travel_qc`）→ 只能看页码上限 |
| 连续性 | 页码 1..N 无空洞 | 翻页依赖前一页 items 的 spider（`catgory_list.py`）失败即停不会跳页，**成功页码永远连续**，要改成查"成功页之后出现失败页且未到上限" |

翻页上限从代码取（`catgory_list.py` 的 `page < 20`），不要猜。

## 四、写：产物契约

**检查完必须产出两样东西，缺一不可**：

1. **检查报告**：按下面骨架写，每节必填
2. **新增 QC SQL**：针对 3.1 核对为「真缺」的每个缺口，至少 1 条变量化 SQL，且在目标 Doris 实跑过

**不允许**以「先修旧 QC」「现有问题更重要」「继续添加规则会增加负担」为由跳过第 2 项。修旧 QC 和补缺口是两件事，**并行写进同一份文档**：旧 QC 的问题进产出文档第三节，缺口补全进第四节。只有 3.1 核对后**全部是误报**才可以不写新增 SQL，且必须在产出文档第一节逐条写明为什么是误报。

### 4.1 文档模板（节名固定、顺序固定、字段固定）

文件名：`<项目或分组名> QC补全方案.md`，放在项目仓库 `docs/qc/` 或用户指定目录。下面是模板，`←` 后面是填写要求：

```
# <项目> 种子分组 QC 补全方案

> 来源：<谁/哪个清单给的分组，写清>。数据源：<海外 sgp_mysql + sgp_doris / 国内 DB2604300003 + DB2606090013>。
> 规范参考：qc-checker-skill <版本>。已下线调度不处理。

## 一、核对结论：缺口线索是不是真的缺
  ← 必填。三张表，每行带核对证据（查了哪张表哪个字段、看到了什么）：
  ← 1.1 真缺（要补）：| seed_group_code | 分组 | 线索说缺什么 | 核对证据 | 补什么 |
  ← 1.2 误报（不补）：| seed_group_code | 分组 | 线索说缺什么 | 为什么是误报 |
  ← 1.3 漏判 / 线索说没缺的：核对结果一句话

## 二、QC 编写约定
  ← 必填。从本项目现有策略总结，至少写：isPass 第一列、必带数据量、空分母 NULL 且 isPass=0、
    CAST AS DOUBLE、阈值（完整性 / 翻页）、tactics_type（20 实时 / 21 常规）

## 三、现有 QC 检查结果
  ← 必填。按 3.3 规则扫全部现有策略，只记不改：
  ← 3.1 总览：| 规则 | 严重度 | 命中 | 一句话结论 |
  ← 3.2 CRITICAL：| # | 分组 | 策略 (tactics_id) | 问题 | 处理方案 |
  ← 3.3 WARNING：按 R06 / R07 / R10 分小表，每行带次数/通过数
  ← 3.4 INFO：不强制修的
  ← 3.5 现有 QC 的执行记录：常规 45 天 / 实时 30 天通过率，连续 fail

## 四、新增 QC
  ← 必填。每个真缺的缺口至少 1 条；一条都没有时写「第一节全部误报，无新增」并指向第一节。
  ← 每条固定这 8 个字段，一个不能少：

### QC-<序号>　<分组名>　`<seed_group_code>`
- **QC 名**：<tacticsName，同名会覆盖，追加要换名>
- **类型**：<21 常规 / 20 实时>，monitor_type=<0 / H>，monitor_frequency=<0 / 1>，trigger_type=<其他 / null>
- **对应缺口**：<指向第一节的哪一行>
- **逻辑**：<查哪些表、join 键、什么算异常、阈值多少>
- **SQL**：
```sql
<变量化 SQL，占位符原样保留>
```
- **试跑批次**：<yyyy-MM-dd>　→　**<isPass=0/1 | 数据量列原样>**
- **备注**：<阈值过渡期 / 依赖的前置修复 / 已知限制，没有写「无」>

## 五、试跑结果汇总
  ← 必填。| QC | 分组 | 批次 | isPass | 关键数据 |，行数 = 第四节 SQL 条数

## 六、阈值说明
  ← 必填。每个非默认阈值写为什么是这个数；过渡值写何时收回

## 七、待确认 / 待修
  ← 必填。超出本次范围的问题，每条标「待修 / 你修 / 暂不处理」，带 tactics_id

## 八、Review 意见采纳记录（有 review 时才写）
  ← | # | 意见 | 采纳与否 | 落地位置 | 影响 |
```

节名可以加副标题，**不能省节、不能换顺序**。第一、三、四、五节任何一节为空都需要在节内写明原因。

### 4.2 写 SQL 的硬性要求（从现有策略和 review 意见总结）
1. `isPass` 第一列，`CASE WHEN … THEN 1 ELSE 0 END`
2. 除 isPass 外必须带 `miss_rate` + 分子分母原始数（`种子总数` / `无结果数` / `有结果数`），中文列名平台能正常记录
3. `seeds_total = 0 THEN 0` 开头，比率列 `CASE WHEN … = 0 THEN NULL ELSE … / CAST(… AS DOUBLE) END`
4. 变量只认平台「变量字典」里的 8 个，SQL 里原样保留：

   | 占位符 | 含义 | 用在哪 |
   |---|---|---|
   | `${schedule_id}` | 调度 ID | 少用 |
   | `${batch_id}` | 采集批次（日/周/月度都是 yyyy-MM-dd） | 结果表 / qc 表 `p_tech_date` 或 `batch_id` |
   | `${seed_group_code}` | 种子分组 code，即 seedId | 所有表都要带 |
   | `${seed_batch_id}` | 种子分组批次（和 `batch_id` 不同） | 国内部分项目用在**种子表 `batch_id` 字段**上；海外 JingDong 96 条策略种子表全用 `${batch_id}`。新写 QC **跟随本项目现有策略的写法**，两种都能跑 |
   | `${total_seeds}` | 总种子数 | 数据量 QC 可以拿来做分母 |
   | `${surplus_seeds}` | 剩余种子数 | 仅实时 QC |
   | `${frequency}` | 采集频率 | 按 frequency 分区的表 |
   | `${init_filter}` | 执行级种子分组过滤条件 | 平台注入，不要手写 |

   海外 JingDong 实测只用 `batch_id`（87 条）/ `seed_group_code` / `surplus_seeds`（1 条）；国内 Mercado 有 QC 用 `${seed_batch_id}`，**不是错误**，先查项目里其他 QC 的写法再决定
5. 完整性 miss_rate ≤20%，翻页类 ≤10%；过渡期可放 30%，文档里写明何时收回
6. Doris 聚合层引用 CROSS JOIN 列必须套 `MAX()`；`explode_split` 的列别名是 `<表别名>.<列别名>`；CTE 和 LATERAL VIEW 在平台 `verify/sql` 能过
7. 种子表为基准 LEFT JOIN，不要以 qc 表为基准（qc 表没记录的会被排除出分母）

## 五、实跑：写完每条 SQL 必须跑，跑不了要写明卡在哪

**实跑是「写」的一部分，不是验收**。没跑过的 SQL 不能写进文档。

| 环境 | 怎么跑 | 跑不了时
|---|---|---|
| 海外 | `mcp__sgp_doris__exec_query`，表名用三段式 `internal.web_scraping.<table>`，`${batch_id}` / `${seed_group_code}` 替换成上个批次的真实值 | 写明哪条 MCP 不可用 / 哪张表不存在 |
| 国内 | `mcp__sandalwood__execute_datasource_sql` dbCode=`DB2606090013`，**单表只读不支持 JOIN** → 种子表、结果表分两次查，在脚本里 join；或 `execute_datasource_sql_csv` 导出后本地比 | 不能以「不支持 JOIN」为由不跑。写明用了哪种意代方案，或卡在哪一步 |

每条 SQL 跑完把 `isPass` 和返回的数据量列**原样记进文档**（第三节的「试跑批次」行 + 第四节汇总表）。实跑结果和预期差很多（比如 miss_rate 比 20% 阈值高一截）不调阈值掩盖，在第六节写明并给两个选项让用户定。

## 六、试跑与验收

- 每条 SQL 替换变量后在 sgp_doris / DB2606090013 实跑，结果记进文档第四/三节
- 贴平台后等下个批次，`acq_seed_qc_status` 按 `tactics_name` 搜，`qc_result_info` 里要有 isPass 和数据量列
- 平台提交是**全量覆盖**，提交后该分组所有 QC 的 `id` 重建、`create_by` 变成提交人、旧 id 直接消失（不是 del_flag=1）。上传脚本必须先读再合并，详见 [采集平台QC配置流程](采集平台QC配置流程.md)

- 每条 SQL 替换变量后在 sgp_doris / DB2606090013 实跑，结果记进文档第三/四节
- 贴平台后等下个批次，`acq_seed_qc_status` 按 `tactics_name` 搜，`qc_result_info` 里要有 isPass 和数据量列
- 平台提交是**全量覆盖**，提交后该分组所有 QC 的 `id` 重建、`create_by` 变成提交人、旧 id 直接消失（不是 del_flag=1）。上传脚本必须先读再合并，详见 [采集平台QC配置流程](采集平台QC配置流程.md)

## 七、完成标准

交付前逐条自检，任何一条不满足就不算完成：

- [ ] 第一节三张表（真缺 / 误报 / 漏判）都填了，每行有核对证据
- [ ] 第三节现有 QC 检查有 3.1 总览表（按规则列命中数），CRITICAL 逐条带处理方案
- [ ] 每个真缺的缺口在第四节都有对应 SQL；第四节为空时第一节已逐条说明为什么全是误报
- [ ] 第四节每条 QC 的 8 个字段齐全（QC 名 / 类型 / 对应缺口 / 逻辑 / SQL / 试跑批次 / 备注），试跑结果含 isPass 和数据量
- [ ] 第五节汇总表行数 = 第四节 SQL 条数
- [ ] 文档里没有「未实跑」「待验证」「建议后续」字样替代实跑的措辞（除第七节「待确认」里真正无法查到的）

## 八、本次踩的坑（按时间顺序）

| 坑 | 现象 | 根因 | 教训 |
|---|---|---|---|
| 查错环境 | 用 `DB2604300003` 查海外调度，30 个全是「已下线」 | skill 文档写死了 dbCode | 先按 Git remote / 清单里的数据源名定环境 |
| 查错表 | `report_qc_result_log` 120 天零常规 QC 记录 | 常规 QC 结果在 `acq_seed_qc_status` | 先 `information_schema.tables LIKE '%qc%'` 看全候选表，找行数对得上的 |
| 判错 QC | 说补爬分组现有「销量与评论表共同对比」是坏的 | 拿 11-14 批次的拼接串种子格式，套到 11-21 已改为每行一个 sku 的批次上 | 写 QC 前查最近 3 个批次的种子格式；下"坏的"结论前看 `acq_seed_qc_status` 历史返回值 |
| 正则误报 | R10 命中 68 条 | `FROM web_scraping.xxx` 把 `web_scraping` 当成表名；CTE 名没过滤 | 正则要带 `schema.` 前缀处理 + 别名黑名单 |
| 翻页空洞假象 | `shop_travel_qc` 按 `spu_count` 分组，47% 组合有空洞 | `spu_count` 是当页商品数 | 分组键从 spider 代码取（`seed.data_index`） |
| QC-4 分母漏 | 无成功页的 47 个关键词没进分子 | 以 qc 表 GROUP BY 为基准 | 种子表 LEFT JOIN，三种异常（无记录 / 无成功页 / 中途停）都计入 |

## 九、国内链路

三个数据源已连通，SQL 同海外，只换工具和库名：

```python
# 策略 + 执行记录（SaaS 库）
tools.mcp__sandalwood__execute_datasource_sql({ dbCode: "DB2604300003",
  sql: "SELECT module_id, id, tactics_name, tactics_type, del_flag, LENGTH(custom_param) AS len FROM sandalwood.acq_auto_platforma_module_tactics WHERE module_id IN (...) AND del_flag = 0" })
tools.mcp__sandalwood__execute_datasource_sql({ dbCode: "DB2604300003",
  sql: "SELECT seed_id, tactics_id, tactics_name, COUNT(*) AS n, SUM(qc_status='已通过') AS pass_n FROM sandalwood.acq_seed_qc_status WHERE qc_type='常规' AND create_time >= DATE_SUB(NOW(), INTERVAL 45 DAY) GROUP BY 1,2,3" })

# 种子表 / qc 表 / 结果表（爬虫库，单表只读、不支持 JOIN）
tools.mcp__sandalwood__execute_datasource_sql({ dbCode: "DB2606090013",
  sql: "DESCRIBE web_scraping.webscraping_ecommerce_jd_xxx_qc" })
tools.mcp__sandalwood__execute_datasource_sql({ dbCode: "DB2606090013",
  sql: "SELECT batch_id, COUNT(*) AS n, COUNT(DISTINCT sku_id) AS dsku, MAX(LENGTH(sku_id)) AS max_len FROM webscraping_seed.ecommerce_jd_base_seed_fdc WHERE seed_group_code='...' GROUP BY batch_id ORDER BY batch_id DESC LIMIT 5" })
```

国内限制：
- `execute_datasource_sql` **单表只读、不支持 JOIN**，跨表比对（种子 vs 结果表）分两次查后在脚本里 join，或用 `execute_datasource_sql_csv` 导出。**这是实跑方式的限制，不是不实跑的理由**
- 不做上传。国内平台登录方式未验证；需要上传时参考 [采集平台QC配置流程](采集平台QC配置流程.md)，token 从浏览器 `X-Access-Token` 复制，`tenant-id` 以抓包为准
- 国内 `report_qc_result_log` 的 `qc_type` 种类比海外多（准确性 / 完整性 / 异常值 / 唯一性），解析时按实际分布取
- 国内平台有 `${seed_batch_id}` 这类海外没见过的占位符（Mercado 项目实测），**不是错误**，跟随项目现有策略写法（见 4.2 占位符表）

## 来源与相关记录

- 海外实跑：`D:\project_clean\JD\docs\qc\qc_补全方案.md`（31 分组、11 条新 QC、7 节合规扫描）
- 规则来源：qc-checker-skill 2.0.5 `references/rule-definitions.md`
- 上传流程：[采集平台QC配置流程](采集平台QC配置流程.md)
- 索引补充：`.pi/agent/docs/sandalwood-mcp-db-index.md` 3.2 节需修正「常规 QC 结果在 `acq_seed_qc_status`」
