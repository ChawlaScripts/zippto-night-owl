CREATE OR REPLACE TABLE raw AS SELECT * FROM read_csv('data/orders.csv', header=true,
  types={'created_at':'VARCHAR'});
CREATE OR REPLACE TABLE stores AS SELECT * FROM 'data/stores.csv';
CREATE OR REPLACE TABLE rider_cost AS SELECT * FROM 'data/cost_rider_by_hour.csv';
CREATE OR REPLACE TABLE exp AS SELECT * FROM 'data/experiment_assignment.csv';
-- UTC rows end in Z (all legacy_pos); add 5h30 to get IST
CREATE OR REPLACE TABLE typed AS SELECT * EXCLUDE (created_at, city, source_system),
  CAST(replace(rtrim(created_at,'Z'),'T',' ') AS TIMESTAMP)
   + CASE WHEN created_at LIKE '%Z' THEN INTERVAL 330 MINUTE ELSE INTERVAL 0 MINUTE END AS ts
  FROM raw;
-- copies of one row match on everything once time is in IST and city is dropped
CREATE OR REPLACE TABLE dedup AS SELECT DISTINCT * FROM typed;
CREATE OR REPLACE TABLE clean AS
WITH ref AS (SELECT regexp_replace(order_id,'-R$','') order_id, -sum(gmv) refund
             FROM dedup WHERE status='REFUNDED' GROUP BY 1)
SELECT d.*, s.city, COALESCE(r.refund,0) refund, e.experiment_group,
  hour(ts) hr, ts >= TIMESTAMP '2026-09-28' post, hour(ts) < 4 night,
  CASE WHEN hour(ts)<4 THEN '00-04 night' WHEN hour(ts)<12 THEN '04-12'
       WHEN hour(ts)<17 THEN '12-17' WHEN hour(ts)<22 THEN '17-22' ELSE '22-24' END band,
  CAST(0.22*(gmv-discount)+delivery_fee AS DOUBLE) net_rev, CAST(c.rider_cost_per_order AS DOUBLE) rider, CAST(7 AS DOUBLE) packaging
FROM dedup d JOIN stores s USING(store_id)
JOIN rider_cost c ON c.hour=hour(d.ts)
LEFT JOIN ref r USING(order_id) LEFT JOIN exp e USING(customer_id)
WHERE d.status='DELIVERED' AND NOT d.is_test;
-- every night store x every night since launch (56 nights), including empty ones
CREATE OR REPLACE TABLE store_nights AS
SELECT store_id, city, CAST(n.d AS DATE) night_date, CAST(2300 AS DOUBLE) cost
FROM stores, range(TIMESTAMP '2026-09-28', TIMESTAMP '2026-11-23', INTERVAL 1 DAY) n(d)
WHERE night_enabled;
CREATE OR REPLACE VIEW econ AS
WITH k AS (SELECT store_id, CAST(ts AS DATE) night_date, count(*) n FROM clean WHERE post AND night GROUP BY ALL)
SELECT c.*, CASE WHEN c.post AND c.night THEN CAST(2300 AS DOUBLE)/k.n ELSE CAST(0 AS DOUBLE) END store_alloc,
  net_rev-rider-packaging contrib_before_store
FROM clean c LEFT JOIN k ON k.store_id=c.store_id AND k.night_date=CAST(c.ts AS DATE);
