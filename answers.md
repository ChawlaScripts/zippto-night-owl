# Answer table

## Q1

|   delivered_orders |
|-------------------:|
|             316981 |

```sql
SELECT count(*) delivered_orders FROM clean;
```

## Q2

| city      |     net_gmv |
|:----------|------------:|
| Bengaluru | 32123771.74 |
| Mumbai    | 29164027.49 |
| Gurugram  | 17017372.66 |
| Hyderabad | 16815852.52 |

```sql
SELECT city, round(sum(gmv-refund),2) net_gmv FROM clean WHERE post GROUP BY 1 ORDER BY 2 DESC;
```

## Q3

|   night_share_pct |
|------------------:|
|             16.89 |

```sql
SELECT round(100.0*avg(night::INT),2) night_share_pct FROM clean WHERE post;
```

## Q4

| night   |    aov |
|:--------|-------:|
| True    | 475.08 |
| False   | 575.3  |

```sql
SELECT night, round(avg(gmv),2) aov FROM clean WHERE post GROUP BY 1 ORDER BY 1 DESC;
```

## Q5

| night   |   on_time_pct |
|:--------|--------------:|
| True    |         80.31 |
| False   |         66.58 |

```sql
SELECT night, round(100.0*avg((delivered_minutes<=promised_minutes)::INT),2) on_time_pct FROM clean WHERE post GROUP BY 1 ORDER BY 1 DESC;
```

## Q6

| night   |   cm_per_order |
|:--------|---------------:|
| True    |         -21.52 |
| False   |          97.17 |

```sql
WITH o AS (SELECT night, count(*) n, sum(net_rev-rider-packaging) c FROM clean WHERE post GROUP BY 1),
s AS (SELECT sum(cost) cost FROM store_nights)
SELECT night, round((c - CASE WHEN night THEN cost ELSE 0 END)/n,2) cm_per_order FROM o, s ORDER BY 1 DESC;
```

## Q7

| city      |   cm_per_night_order |
|:----------|---------------------:|
| Hyderabad |               -52.14 |
| Gurugram  |               -50.65 |
| Mumbai    |                -9.41 |
| Bengaluru |                -1.77 |

```sql
WITH o AS (SELECT city, count(*) n, sum(net_rev-rider-packaging) c FROM clean WHERE post AND night GROUP BY 1),
s AS (SELECT city, sum(cost) cost FROM store_nights GROUP BY 1)
SELECT city, round((c-cost)/n,2) cm_per_night_order FROM o JOIN s USING(city) ORDER BY 2;
```

## Q8

|   night_repeat_pct |
|-------------------:|
|              85.72 |

```sql
WITH u AS (SELECT customer_id, count(*) n FROM clean WHERE post AND night GROUP BY 1)
SELECT round(100.0*avg((n>=2)::INT),2) night_repeat_pct FROM u;
```

## Q9

| night   |   refund_rate_pct |
|:--------|------------------:|
| True    |             2.719 |
| False   |             1.81  |

```sql
SELECT night, round(100*sum(refund)/sum(gmv),3) refund_rate_pct FROM clean WHERE post GROUP BY 1 ORDER BY 1 DESC;
```

## Q10

|   duplicate_rows_removed |
|-------------------------:|
|                     3702 |

```sql
SELECT (SELECT count(*) FROM typed)-(SELECT count(*) FROM dedup) duplicate_rows_removed;
```

## Q11

|   utc_raw_rows |
|---------------:|
|         102224 |

```sql
SELECT count(*) utc_raw_rows FROM raw WHERE created_at LIKE '%Z';
```

## Q12

|   free_per_user |   control_per_user |   lift_pct |
|----------------:|-------------------:|-----------:|
|          0.7467 |             0.6501 |      14.85 |

```sql
WITH u AS (SELECT e.customer_id, e.experiment_group g, count(c.order_id) n
 FROM exp e LEFT JOIN clean c ON c.customer_id=e.customer_id AND c.post AND c.night GROUP BY ALL),
a AS (SELECT g, avg(n) m FROM u GROUP BY 1)
SELECT round(f.m,4) free_per_user, round(k.m,4) control_per_user, round(100*(f.m/k.m-1),2) lift_pct
FROM a f, a k WHERE f.g='free_delivery' AND k.g='control';
```
