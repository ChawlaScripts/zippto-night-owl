import pandas as pd
o=pd.read_parquet('out/orders_clean.parquet'); e=pd.read_csv('data/experiment_assignment.csv')
share=(e.experiment_group=='control').mean()
n=o[o.post&o.night].copy(); n['cm']=n.net_rev-n.rider-n.packaging
for label,start in [('all 8 weeks','2026-09-28'),('last 4 weeks','2026-10-26')]:
    x=n[(n.ts>=start)&(n.experiment_group=='control')]; nights=(pd.Timestamp('2026-11-23')-pd.Timestamp(start)).days
    g=x.groupby('city').agg(orders=('cm','size'),cm=('cm','sum'))/share/(4*nights)
    g['net_per_store_night']=g.cm-2300; print(label,'(everyone pays Rs 25)\n',g.round(1))
