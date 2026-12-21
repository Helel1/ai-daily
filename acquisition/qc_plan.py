"""QC-1 ~ QC-10 批量上传配置。SQL 与 docs/qc/qc_补全方案.md 第三节一致（v2，QC-4 阈值 30% 过渡）。
每条：读现有 → 按 tacticsName 合并 → 平台 verify → dry-run → commit → 回读 → 校验旧 QC 一个不少。
"""

QC_1 = """SELECT
    CASE
        WHEN t3.seeds_total = 0 THEN 0
        WHEN t3.no_result / CAST(t3.seeds_total AS DOUBLE) > 0.2 THEN 0
        ELSE 1
    END AS isPass,
    CASE WHEN t3.seeds_total = 0 THEN NULL ELSE t3.no_result / CAST(t3.seeds_total AS DOUBLE) END AS miss_rate,
    t3.seeds_total AS 种子总数,
    t3.no_request AS 未发请求数,
    t3.no_result AS 无结果数,
    t3.data_total AS 有结果数
FROM (
    SELECT
        COUNT(DISTINCT s.sku_id) AS seeds_total,
        COUNT(DISTINCT CASE WHEN q.seed_id IS NULL THEN s.sku_id END) AS no_request,
        COUNT(DISTINCT CASE WHEN r.seed_sku_id IS NULL THEN s.sku_id END) AS no_result,
        COUNT(DISTINCT r.seed_sku_id) AS data_total
    FROM (
        SELECT DISTINCT sku_id FROM webscraping_seed.ecommerce_jd_base_seed_fdc
        WHERE batch_id = '${batch_id}' AND seed_group_code = '${seed_group_code}'
    ) s
    LEFT JOIN (
        SELECT DISTINCT seed_id FROM web_scraping.webscraping_ecommerce_jd_sku_sales_standard_qc
        WHERE p_tech_date = '${batch_id}' AND seed_group_code = '${seed_group_code}'
    ) q ON s.sku_id = q.seed_id
    LEFT JOIN (
        SELECT DISTINCT CAST(seed_sku_id AS VARCHAR) AS seed_sku_id FROM web_scraping.webscraping_ecommerce_jd_sales_weekly
        WHERE p_tech_date = '${batch_id}' AND seed_group_code = '${seed_group_code}'
    ) r ON s.sku_id = r.seed_sku_id
) t3"""

QC_2 = """SELECT
    CASE
        WHEN t3.seeds_total = 0 THEN 0
        WHEN t3.no_result / CAST(t3.seeds_total AS DOUBLE) > 0.2 THEN 0
        ELSE 1
    END AS isPass,
    CASE WHEN t3.seeds_total = 0 THEN NULL ELSE t3.no_result / CAST(t3.seeds_total AS DOUBLE) END AS miss_rate,
    t3.seeds_total AS 种子榜数,
    t3.no_request AS 未发请求数,
    t3.no_result AS 无结果榜数,
    t3.data_total AS 有结果榜数,
    t3.result_rows AS 结果行数
FROM (
    SELECT
        COUNT(DISTINCT s.rank_id) AS seeds_total,
        COUNT(DISTINCT CASE WHEN q.seed_id IS NULL THEN s.rank_id END) AS no_request,
        COUNT(DISTINCT CASE WHEN r.rank_id IS NULL THEN s.rank_id END) AS no_result,
        COUNT(DISTINCT r.rank_id) AS data_total,
        SUM(COALESCE(r.result_rows, 0)) AS result_rows
    FROM (
        SELECT DISTINCT rank_id FROM webscraping_seed.ecommerce_jd_base_seed_fdc
        WHERE batch_id = '${batch_id}' AND seed_group_code = '${seed_group_code}'
    ) s
    LEFT JOIN (
        SELECT DISTINCT seed_id FROM web_scraping.webscraping_ecommerce_jd_sku_sales_standard_qc
        WHERE p_tech_date = '${batch_id}' AND seed_group_code = '${seed_group_code}'
    ) q ON s.rank_id = q.seed_id
    LEFT JOIN (
        SELECT CAST(rank_id AS VARCHAR) AS rank_id, COUNT(*) AS result_rows
        FROM web_scraping.webscraping_ecommerce_jd_rank_weekly
        WHERE p_tech_date = '${batch_id}' AND seed_group_code = '${seed_group_code}'
        GROUP BY rank_id
    ) r ON s.rank_id = r.rank_id
) t3"""

QC_3 = """SELECT
    CASE
        WHEN t3.seeds_total = 0 THEN 0
        WHEN t3.no_qc / CAST(t3.seeds_total AS DOUBLE) > 0.05 THEN 0
        ELSE 1
    END AS isPass,
    CASE WHEN t3.seeds_total = 0 THEN NULL ELSE t3.no_qc / CAST(t3.seeds_total AS DOUBLE) END AS miss_rate,
    t3.seeds_total AS 种子关键词数,
    t3.no_qc AS 无请求记录数,
    t3.qc_total AS 有请求记录数,
    t3.qc_rows AS qc表总行数
FROM (
    SELECT
        COUNT(DISTINCT s.seed_id) AS seeds_total,
        COUNT(DISTINCT CASE WHEN q.seed_id IS NULL THEN s.seed_id END) AS no_qc,
        COUNT(DISTINCT q.seed_id) AS qc_total,
        MAX(t.qc_rows) AS qc_rows
    FROM (
        SELECT DISTINCT keyword_id AS seed_id FROM webscraping_seed.ecommerce_jd_base_seed_fdc
        WHERE batch_id = '${batch_id}' AND seed_group_code = '${seed_group_code}'
    ) s
    LEFT JOIN (
        SELECT seed_id, COUNT(*) AS qc_rows FROM web_scraping.webscraping_ecommerce_jd_sku_comment_standard_qc
        WHERE p_tech_date = '${batch_id}' AND seed_group_code = '${seed_group_code}'
        GROUP BY seed_id
    ) q ON s.seed_id = q.seed_id
    CROSS JOIN (
        SELECT COUNT(*) AS qc_rows FROM web_scraping.webscraping_ecommerce_jd_sku_comment_standard_qc
        WHERE p_tech_date = '${batch_id}' AND seed_group_code = '${seed_group_code}'
    ) t
) t3"""

QC_4 = """SELECT
    CASE
        WHEN t3.seeds_total = 0 THEN 0
        WHEN t3.stopped_early / CAST(t3.seeds_total AS DOUBLE) > 0.3 THEN 0
        ELSE 1
    END AS isPass,
    CASE WHEN t3.seeds_total = 0 THEN NULL ELSE t3.stopped_early / CAST(t3.seeds_total AS DOUBLE) END AS early_stop_rate,
    t3.seeds_total AS 种子关键词数,
    t3.no_qc_record AS 无请求记录数,
    t3.no_ok_page AS 无成功页数,
    t3.early_with_ok AS 翻页中途停止数,
    t3.stopped_early AS 提前中断数,
    t3.hit_cap AS 撞20页上限数,
    t3.finished AS 正常抓完数
FROM (
    SELECT
        COUNT(*) AS seeds_total,
        SUM(CASE WHEN t.seed_id IS NULL THEN 1 ELSE 0 END) AS no_qc_record,
        SUM(CASE WHEN t.seed_id IS NOT NULL AND t.max_ok_pg IS NULL THEN 1 ELSE 0 END) AS no_ok_page,
        SUM(CASE WHEN t.max_ok_pg IS NOT NULL AND t.max_ok_pg < LEAST(t.max_total, 20) - 1 THEN 1 ELSE 0 END) AS early_with_ok,
        SUM(CASE WHEN t.seed_id IS NULL OR t.max_ok_pg IS NULL OR t.max_ok_pg < LEAST(t.max_total, 20) - 1 THEN 1 ELSE 0 END) AS stopped_early,
        SUM(CASE WHEN t.max_ok_pg >= 20 THEN 1 ELSE 0 END) AS hit_cap,
        SUM(CASE WHEN t.max_ok_pg >= LEAST(t.max_total, 20) - 1 AND t.max_ok_pg < 20 THEN 1 ELSE 0 END) AS finished
    FROM (
        SELECT DISTINCT keyword_id AS seed_id FROM webscraping_seed.ecommerce_jd_base_seed_fdc
        WHERE batch_id = '${batch_id}' AND seed_group_code = '${seed_group_code}'
    ) s
    LEFT JOIN (
        SELECT seed_id,
               MAX(CASE WHEN is_success = '1' THEN CAST(current_page AS INT) END) AS max_ok_pg,
               MAX(total_page) AS max_total
        FROM web_scraping.webscraping_ecommerce_jd_sku_comment_standard_qc
        WHERE p_tech_date = '${batch_id}' AND seed_group_code = '${seed_group_code}'
        GROUP BY seed_id
    ) t ON s.seed_id = t.seed_id
) t3"""

QC_5 = """SELECT
    CASE
        WHEN t3.seeds_total = 0 THEN 0
        WHEN t3.broken / CAST(t3.seeds_total AS DOUBLE) > 0.1 THEN 0
        ELSE 1
    END AS isPass,
    CASE WHEN t3.seeds_total = 0 THEN NULL ELSE t3.broken / CAST(t3.seeds_total AS DOUBLE) END AS broken_rate,
    t3.seeds_total AS 有关键词数,
    t3.broken AS 中途断页数,
    t3.hit_cap AS 撞20页上限数,
    t3.finished AS 正常抓完数,
    t3.retried_pairs AS 重试页组合数,
    t3.retry_extra_rows AS 重试额外行数
FROM (
    SELECT
        COUNT(*) AS seeds_total,
        SUM(CASE WHEN fail_after_ok = 1 AND max_ok_pg < 20 AND max_ok_pg < max_total - 1 THEN 1 ELSE 0 END) AS broken,
        SUM(CASE WHEN max_ok_pg >= 20 THEN 1 ELSE 0 END) AS hit_cap,
        SUM(CASE WHEN max_ok_pg >= max_total - 1 AND max_ok_pg < 20 THEN 1 ELSE 0 END) AS finished,
        MAX(rp.retried_pairs) AS retried_pairs,
        MAX(rp.retry_extra_rows) AS retry_extra_rows
    FROM (
        SELECT seed_id,
               MAX(CASE WHEN is_success = '1' THEN CAST(current_page AS INT) END) AS max_ok_pg,
               MAX(total_page) AS max_total,
               MAX(CASE WHEN is_success = '0' AND CAST(current_page AS INT) > max_ok_over THEN 1 ELSE 0 END) AS fail_after_ok
        FROM (
            SELECT seed_id, is_success, current_page, total_page,
                   MAX(CASE WHEN is_success = '1' THEN CAST(current_page AS INT) END) OVER (PARTITION BY seed_id) AS max_ok_over
            FROM web_scraping.webscraping_ecommerce_jd_sku_comment_standard_qc
            WHERE p_tech_date = '${batch_id}' AND seed_group_code = '${seed_group_code}'
        ) x GROUP BY seed_id
    ) t
    CROSS JOIN (
        SELECT SUM(CASE WHEN pg_rows > 1 THEN 1 ELSE 0 END) AS retried_pairs,
               SUM(CASE WHEN pg_rows > 1 THEN pg_rows - 1 ELSE 0 END) AS retry_extra_rows
        FROM (SELECT seed_id, current_page, COUNT(*) AS pg_rows FROM web_scraping.webscraping_ecommerce_jd_sku_comment_standard_qc
              WHERE p_tech_date = '${batch_id}' AND seed_group_code = '${seed_group_code}' GROUP BY 1,2) z
    ) rp
) t3"""

QC_6 = """SELECT
    CASE
        WHEN t3.seeds_total = 0 THEN 0
        WHEN t3.no_result / CAST(t3.seeds_total AS DOUBLE) > 0.1 THEN 0
        ELSE 1
    END AS isPass,
    CASE WHEN t3.seeds_total = 0 THEN NULL ELSE t3.no_result / CAST(t3.seeds_total AS DOUBLE) END AS miss_rate,
    t3.seeds_total AS 种子店铺数,
    t3.no_result AS 无结果店铺数,
    t3.data_total AS 有结果店铺数,
    t3.result_rows AS 结果行数,
    t3.result_spus AS 结果spu数
FROM (
    SELECT
        COUNT(DISTINCT s.shop_id) AS seeds_total,
        COUNT(DISTINCT CASE WHEN r.seed_sku_id IS NULL THEN s.shop_id END) AS no_result,
        COUNT(DISTINCT r.seed_sku_id) AS data_total,
        MAX(t.result_rows) AS result_rows,
        MAX(t.result_spus) AS result_spus
    FROM (
        SELECT DISTINCT shop_id FROM webscraping_seed.ecommerce_jd_base_seed_fdc
        WHERE batch_id = '${batch_id}' AND seed_group_code = '${seed_group_code}'
    ) s
    LEFT JOIN (
        SELECT DISTINCT CAST(seed_sku_id AS VARCHAR) AS seed_sku_id
        FROM web_scraping.webscraping_ecommerce_jd_spu_comment_weekly
        WHERE p_tech_date = '${batch_id}' AND seed_group_code = '${seed_group_code}'
    ) r ON s.shop_id = r.seed_sku_id
    CROSS JOIN (
        SELECT COUNT(*) AS result_rows, COUNT(DISTINCT spu_id) AS result_spus
        FROM web_scraping.webscraping_ecommerce_jd_spu_comment_weekly
        WHERE p_tech_date = '${batch_id}' AND seed_group_code = '${seed_group_code}'
    ) t
) t3"""

QC_7 = """SELECT
    CASE
        WHEN t3.shops_total = 0 THEN 0
        WHEN (t3.page_gap + t3.missing_page1) / CAST(t3.shops_total AS DOUBLE) > 0.1 THEN 0
        ELSE 1
    END AS isPass,
    CASE WHEN t3.shops_total = 0 THEN NULL ELSE (t3.page_gap + t3.missing_page1) / CAST(t3.shops_total AS DOUBLE) END AS gap_rate,
    t3.shops_total AS 有数据店铺数,
    t3.page_gap AS 中间缺页店铺数,
    t3.missing_page1 AS 缺首页店铺数,
    t3.result_rows AS 结果行数
FROM (
    SELECT
        COUNT(*) AS shops_total,
        SUM(CASE WHEN pages < max_pg AND min_pg = 1 THEN 1 ELSE 0 END) AS page_gap,
        SUM(CASE WHEN min_pg > 1 THEN 1 ELSE 0 END) AS missing_page1,
        MAX(rr.result_rows) AS result_rows
    FROM (
        SELECT CAST(seed_sku_id AS VARCHAR) AS shop, MIN(page) AS min_pg, MAX(page) AS max_pg, COUNT(DISTINCT page) AS pages
        FROM web_scraping.webscraping_ecommerce_jd_spu_comment_weekly
        WHERE p_tech_date = '${batch_id}' AND seed_group_code = '${seed_group_code}'
        GROUP BY 1
    ) t
    CROSS JOIN (
        SELECT COUNT(*) AS result_rows FROM web_scraping.webscraping_ecommerce_jd_spu_comment_weekly
        WHERE p_tech_date = '${batch_id}' AND seed_group_code = '${seed_group_code}'
    ) rr
) t3"""

QC_8_TMPL = """SELECT
    CASE
        WHEN t3.shop_sorts = 0 THEN 0
        WHEN (t3.page_gap + t3.missing_page1) / CAST(t3.shop_sorts AS DOUBLE) > 0.1 THEN 0
        ELSE 1
    END AS isPass,
    CASE WHEN t3.shop_sorts = 0 THEN NULL ELSE (t3.page_gap + t3.missing_page1) / CAST(t3.shop_sorts AS DOUBLE) END AS gap_rate,
    t3.shops_total AS 店铺数,
    t3.shop_sorts AS 店铺排序组合数,
    t3.page_gap AS 中间缺页组合数,
    t3.missing_page1 AS 缺首页组合数,
    t3.pages_distinct AS 不同页数,
    t3.zero_page_rows AS 空页记录数,
    t3.zero_pages AS 空页数,
    t3.qc_rows AS qc表行数,
    t3.max_page AS 最大页码
FROM (
    SELECT
        COUNT(DISTINCT shop_id) AS shops_total,
        COUNT(*) AS shop_sorts,
        SUM(CASE WHEN pages < max_pg AND min_pg = 1 THEN 1 ELSE 0 END) AS page_gap,
        SUM(CASE WHEN min_pg > 1 THEN 1 ELSE 0 END) AS missing_page1,
        SUM(pages) AS pages_distinct,
        SUM(zero_page_rows) AS zero_page_rows,
        SUM(zero_pages) AS zero_pages,
        MAX(max_pg) AS max_page,
        MAX(z.qc_rows) AS qc_rows
    FROM (
        SELECT shop_id, get_json_string(seed, '$.data_index') AS data_index,
               MIN(page) AS min_pg, MAX(page) AS max_pg, COUNT(DISTINCT page) AS pages,
               SUM(CASE WHEN spu_count = 0 THEN 1 ELSE 0 END) AS zero_page_rows,
               COUNT(DISTINCT CASE WHEN spu_count = 0 THEN page END) AS zero_pages
        FROM web_scraping.webscraping_ecommerce_jd_shop_travel_qc
        WHERE p_tech_date = '${batch_id}' AND seed_group_code = '${seed_group_code}'
        GROUP BY shop_id, get_json_string(seed, '$.data_index')
    ) t
    CROSS JOIN (
        SELECT COUNT(*) AS qc_rows FROM web_scraping.webscraping_ecommerce_jd_shop_travel_qc
        WHERE p_tech_date = '${batch_id}' AND seed_group_code = '${seed_group_code}'
    ) z
) t3"""

QC_9 = """SELECT
    CASE
        WHEN t3.seeds_total = 0 THEN 0
        WHEN t3.no_result / CAST(t3.seeds_total AS DOUBLE) > 0.2 THEN 0
        ELSE 1
    END AS isPass,
    CASE WHEN t3.seeds_total = 0 THEN NULL ELSE t3.no_result / CAST(t3.seeds_total AS DOUBLE) END AS miss_rate,
    t3.seeds_total AS 种子总数,
    t3.no_request AS 未发请求数,
    t3.no_result AS 无结果数,
    t3.data_total AS 有结果数
FROM (
    SELECT
        COUNT(DISTINCT s.sku_id) AS seeds_total,
        COUNT(DISTINCT CASE WHEN q.seed_id IS NULL THEN s.sku_id END) AS no_request,
        COUNT(DISTINCT CASE WHEN r.sku_id IS NULL THEN s.sku_id END) AS no_result,
        COUNT(DISTINCT r.sku_id) AS data_total
    FROM (
        SELECT DISTINCT sku_id FROM webscraping_seed.ecommerce_jd_base_seed_fdc
        WHERE batch_id = '${batch_id}' AND seed_group_code = '${seed_group_code}'
    ) s
    LEFT JOIN (
        SELECT DISTINCT seed_id FROM web_scraping.webscraping_ecommerce_jd_sku_price_standard_qc
        WHERE p_tech_date = '${batch_id}' AND seed_group_code = '${seed_group_code}'
    ) q ON s.sku_id = q.seed_id
    LEFT JOIN (
        SELECT DISTINCT CAST(sku_id AS VARCHAR) AS sku_id FROM web_scraping.webscraping_ecommerce_jd_sku_price_weekly_v2
        WHERE p_tech_date = '${batch_id}' AND seed_group_code = '${seed_group_code}'
    ) r ON s.sku_id = r.sku_id
) t3"""

QC_10 = """SELECT
    CASE
        WHEN t1.seeds_total = 0 THEN 0
        WHEN t1.total_miss / CAST(t1.seeds_total AS DOUBLE) > 0.2 THEN 0
        ELSE 1
    END AS isPass,
    CASE WHEN t1.seeds_total = 0 THEN NULL ELSE t1.total_miss / CAST(t1.seeds_total AS DOUBLE) END AS miss_rate,
    t1.seeds_total AS 种子sku总数,
    t1.total_miss AS 两表都没有的sku数,
    t1.no_comment AS 无评论数,
    t1.no_sales AS 无销量数,
    t1.data_a_total AS 销量表产出sku数,
    t1.data_b_total AS 评论表产出sku数
FROM (
    SELECT
        COUNT(DISTINCT ex.sku) AS seeds_total,
        COUNT(DISTINCT CASE WHEN merged.sku_id IS NULL THEN ex.sku END) AS total_miss,
        COUNT(DISTINCT CASE WHEN b.spu_id IS NULL THEN ex.sku END) AS no_comment,
        COUNT(DISTINCT CASE WHEN a.sku_id IS NULL THEN ex.sku END) AS no_sales,
        COUNT(DISTINCT a.sku_id) AS data_a_total,
        COUNT(DISTINCT b.spu_id) AS data_b_total
    FROM (
        SELECT sku_id FROM webscraping_seed.ecommerce_jd_base_seed_fdc
        WHERE batch_id = '${batch_id}' AND seed_group_code = '${seed_group_code}'
    ) seed
    LATERAL VIEW explode_split(seed.sku_id, ',') ex AS sku
    LEFT JOIN (
        SELECT CAST(sku_id AS VARCHAR) AS sku_id FROM web_scraping.webscraping_ecommerce_jd_sales_weekly
        WHERE p_tech_date = '${batch_id}' AND seed_group_code = '${seed_group_code}'
        UNION
        SELECT CAST(spu_id AS VARCHAR) AS sku_id FROM web_scraping.webscraping_ecommerce_jd_spu_comment_weekly
        WHERE p_tech_date = '${batch_id}' AND seed_group_code = '${seed_group_code}'
    ) merged ON ex.sku = merged.sku_id
    LEFT JOIN (
        SELECT DISTINCT CAST(sku_id AS VARCHAR) AS sku_id FROM web_scraping.webscraping_ecommerce_jd_sales_weekly
        WHERE p_tech_date = '${batch_id}' AND seed_group_code = '${seed_group_code}'
    ) a ON ex.sku = a.sku_id
    LEFT JOIN (
        SELECT DISTINCT CAST(spu_id AS VARCHAR) AS spu_id FROM web_scraping.webscraping_ecommerce_jd_spu_comment_weekly
        WHERE p_tech_date = '${batch_id}' AND seed_group_code = '${seed_group_code}'
    ) b ON ex.sku = b.spu_id
) t1"""

# (标签, seed_group_code, 分组名, tacticsName, SQL)
PLAN = [
    ("QC-2",  "2095341945890627586", "【JD】手机排行榜",            "种子完整性QC-和结果表作对比",            QC_2),
    ("QC-3",  "2089262311005405186", "【JD】产品关键词种子",        "种子覆盖QC-和qc表作对比",                QC_3),
    ("QC-4",  "2089262311005405186", "【JD】产品关键词种子",        "翻页正常结束QC",                         QC_4),
    ("QC-5",  "2089262311005405186", "【JD】产品关键词种子",        "翻页中断QC",                             QC_5),
    ("QC-6",  "2104464198432419841", "【JD】spu评论数_热卖店铺搜索", "店铺覆盖QC-和结果表作对比",             QC_6),
    ("QC-7",  "2104464198432419841", "【JD】spu评论数_热卖店铺搜索", "翻页连续性QC",                          QC_7),
    ("QC-8",  "1952210005077200897", "【JD】店铺遍历（日度）",       "翻页连续性QC-shop_travel_qc",            QC_8_TMPL),
    ("QC-8b", "1967775630079152129", "【JD】周度重点店铺列表遍历",   "翻页连续性QC-shop_travel_qc",            QC_8_TMPL),
    ("QC-9",  "2104863123533582337", "【JD】sku价格-spu销量",        "完整性QC2-和结果表作对比",               QC_9),
    ("QC-10", "2104467663812521985", "【JD】spu评论数_补爬",         "销量与评论表共同对比（修正版）",          QC_10),
]
