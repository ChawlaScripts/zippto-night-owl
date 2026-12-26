-- Q1
SELECT count(*) delivered_orders FROM clean;
-- Q2
SELECT city, round(sum(gmv-refund),2) net_gmv FROM clean WHERE post GROUP BY 1 ORDER BY 2 DESC;
-- Q3
SELECT round(100.0*avg(night::INT),2) night_share_pct FROM clean WHERE post;
-- Q4
SELECT night, round(avg(gmv),2) aov FROM clean WHERE post GROUP BY 1 ORDER BY 1 DESC;
-- Q5
SELECT night, round(100.0*avg((delivered_minutes<=promised_minutes)::INT),2) on_time_pct FROM clean WHERE post GROUP BY 1 ORDER BY 1 DESC;
-- Q6
WITH o AS (SELECT night, count(*) n, sum(net_rev-rider-packaging) c FROM clean WHERE post GROUP BY 1),
s AS (SELECT sum(cost) cost FROM store_nights)
SELECT night, round((c - CASE WHEN night THEN cost ELSE 0 END)/n,2) cm_per_order FROM o, s ORDER BY 1 DESC;
-- Q7
WITH o AS (SELECT city, count(*) n, sum(net_rev-rider-packaging) c FROM clean WHERE post AND night GROUP BY 1),
s AS (SELECT city, sum(cost) cost FROM store_nights GROUP BY 1)
SELECT city, round((c-cost)/n,2) cm_per_night_order FROM o JOIN s USING(city) ORDER BY 2;
-- Q8
WITH u AS (SELECT customer_id, count(*) n FROM clean WHERE post AND night GROUP BY 1)
SELECT round(100.0*avg((n>=2)::INT),2) night_repeat_pct FROM u;
-- Q9
SELECT night, round(100*sum(refund)/sum(gmv),3) refund_rate_pct FROM clean WHERE post GROUP BY 1 ORDER BY 1 DESC;
-- Q10
SELECT (SELECT count(*) FROM typed)-(SELECT count(*) FROM dedup) duplicate_rows_removed;
-- Q11
SELECT count(*) utc_raw_rows FROM raw WHERE created_at LIKE '%Z';
-- Q12
WITH u AS (SELECT e.customer_id, e.experiment_group g, count(c.order_id) n
 FROM exp e LEFT JOIN clean c ON c.customer_id=e.customer_id AND c.post AND c.night GROUP BY ALL),
a AS (SELECT g, avg(n) m FROM u GROUP BY 1)
SELECT round(f.m,4) free_per_user, round(k.m,4) control_per_user, round(100*(f.m/k.m-1),2) lift_pct
FROM a f, a k WHERE f.g='free_delivery' AND k.g='control';
