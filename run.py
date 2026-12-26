import duckdb, re
con=duckdb.connect()
con.execute(open('sql/01_clean.sql').read())
q=open('sql/02_questions.sql').read()
rows=[]
for block in re.split(r'^-- (?=Q\d)',q,flags=re.M)[1:]:
    name,sql=block.split('\n',1)
    df=con.execute(sql).df(); print(name); print(df.to_string(index=False))
    rows.append(f"## {name}\n\n{df.to_markdown(index=False,floatfmt='.10g')}\n\n```sql\n{sql.strip()}\n```\n")
open('out/answers.md','w').write("# Answer table\n\n"+"\n".join(rows))
con.execute("COPY (SELECT order_id,customer_id,store_id,city,ts,hr,band,night,post,experiment_group,gmv,discount,delivery_fee,refund,net_rev,rider,packaging,store_alloc,promised_minutes,delivered_minutes FROM econ) TO 'out/orders_clean.parquet'")
con.execute("COPY store_nights TO 'out/store_nights.parquet'")
