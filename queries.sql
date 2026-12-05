-- name: clean
CREATE OR REPLACE VIEW clean AS
SELECT order_id, line_no, order_date::DATE AS d, strftime(order_date::DATE,'%Y-%m') AS ym, customer_id, segment, region, channel, sku, category,
       qty, list_price, discount_pct, unit_cost, returned,
       qty*list_price*(1-discount_pct) AS net_rev, qty*unit_cost AS cogs,
       CASE WHEN discount_pct<0.05 THEN '0-5%' WHEN discount_pct<0.15 THEN '5-15%' WHEN discount_pct<0.25 THEN '15-25%' ELSE '25%+' END AS disc_band
FROM read_csv_auto('{raw}')
WHERE customer_id IS NOT NULL AND qty>0
QUALIFY row_number() OVER (PARTITION BY order_id, line_no ORDER BY d)=1;
-- name: dq
SELECT (SELECT count(*) FROM read_csv_auto('{raw}')) AS raw_lines,
       (SELECT count(*) FROM read_csv_auto('{raw}') WHERE customer_id IS NULL) AS missing_customer,
       (SELECT count(*) FROM read_csv_auto('{raw}') WHERE qty<=0) AS bad_quantity,
       (SELECT count(*) FROM clean) AS clean_lines;
-- name: monthly
SELECT ym AS month, round(sum(net_rev),0) AS revenue, round(sum(net_rev-cogs),0) AS gross_margin,
       count(DISTINCT order_id) AS orders, count(*) AS lines, round(100*avg(discount_pct),2) AS avg_discount_pct,
       round(100*sum(net_rev-cogs)/sum(net_rev),2) AS gm_pct
FROM clean WHERE returned=0 GROUP BY 1 ORDER BY 1;
-- name: discount_bands
SELECT disc_band, round(sum(net_rev),0) AS revenue, round(sum(net_rev-cogs),0) AS gross_margin,
       round(100*sum(net_rev-cogs)/sum(net_rev),1) AS gm_pct,
       round(100*sum(net_rev)/sum(sum(net_rev)) OVER (),1) AS revenue_share_pct,
       round(100*sum(net_rev-cogs)/sum(sum(net_rev-cogs)) OVER (),1) AS margin_share_pct
FROM clean WHERE returned=0 GROUP BY 1 ORDER BY 1;
-- name: pareto
WITH c AS (SELECT customer_id, any_value(segment) AS segment, sum(net_rev) AS revenue, sum(net_rev-cogs) AS gross_margin FROM clean WHERE returned=0 GROUP BY 1),
r AS (SELECT *, row_number() OVER (ORDER BY revenue DESC) AS customer_rank, count(*) OVER () AS n, sum(revenue) OVER () AS total FROM c)
SELECT customer_rank, customer_id, segment, round(revenue,0) AS revenue, round(gross_margin,0) AS gross_margin,
       round(100.0*customer_rank/n,2) AS pct_of_customers,
       round(100*sum(revenue) OVER (ORDER BY customer_rank)/total,2) AS cum_revenue_pct
FROM r ORDER BY customer_rank;
-- name: channel_trend
SELECT ym AS month, channel, round(sum(net_rev),0) AS revenue, round(100*sum(net_rev-cogs)/sum(net_rev),2) AS gm_pct, round(100*avg(discount_pct),2) AS avg_discount_pct
FROM clean WHERE returned=0 GROUP BY 1,2 ORDER BY 1,2;
-- name: seg_channel
SELECT segment, channel,
  round(sum(CASE WHEN ym BETWEEN '2024-11' AND '2025-10' THEN net_rev END),0) AS rev_prior12,
  round(sum(CASE WHEN ym BETWEEN '2025-11' AND '2026-10' THEN net_rev END),0) AS rev_ltm,
  round(100*sum(CASE WHEN ym BETWEEN '2024-11' AND '2025-10' THEN net_rev-cogs END)/sum(CASE WHEN ym BETWEEN '2024-11' AND '2025-10' THEN net_rev END),1) AS gm_pct_prior12,
  round(100*sum(CASE WHEN ym BETWEEN '2025-11' AND '2026-10' THEN net_rev-cogs END)/sum(CASE WHEN ym BETWEEN '2025-11' AND '2026-10' THEN net_rev END),1) AS gm_pct_ltm
FROM clean WHERE returned=0 GROUP BY 1,2 ORDER BY 1,2;
-- name: region_category
SELECT ym AS month, region, category, segment, round(sum(net_rev),0) AS revenue, round(sum(net_rev-cogs),0) AS gross_margin, count(*) AS lines
FROM clean WHERE returned=0 GROUP BY 1,2,3,4 ORDER BY 1,2,3,4;
-- name: discount_cap
SELECT round(sum(net_rev-cogs) FILTER (WHERE ym>='2025-11'),0) AS ltm_margin,
  round(sum(qty*list_price*(1-least(discount_pct,0.25))-cogs) FILTER (WHERE ym>='2025-11'),0) AS cap_same_volume,
  round(sum(CASE WHEN discount_pct>0.25 THEN 0.7*(qty*list_price*(1-0.25)-cogs) ELSE net_rev-cogs END) FILTER (WHERE ym>='2025-11'),0) AS cap_lose30pct_deep,
  round(sum(net_rev) FILTER (WHERE ym>='2025-11' AND discount_pct>0.25),0) AS deep_rev_ltm,
  round(sum(net_rev-cogs) FILTER (WHERE ym>='2025-11' AND discount_pct>0.25),0) AS deep_margin_ltm
FROM clean WHERE returned=0;
