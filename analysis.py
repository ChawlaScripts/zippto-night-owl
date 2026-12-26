import pandas as pd, numpy as np, duckdb
from scipy import stats
o=pd.read_parquet('out/orders_clean.parquet'); sn=pd.read_parquet('out/store_nights.parquet')
e=pd.read_csv('data/experiment_assignment.csv').set_index('customer_id'); c=pd.read_csv('data/customers.csv').set_index('customer_id')
o['cm']=o.net_rev-o.rider-o.packaging; post=o[o.post]; night=post[post.night]
def show(t,x): print(f"\n## {t}\n"); print(x.to_markdown(floatfmt='.4g') if hasattr(x,'to_markdown') else x)
def unit(g):
    a=post.groupby(g)[['gmv','discount','delivery_fee','net_rev','rider','packaging','store_alloc']].mean()
    a['cm']=a.net_rev-a.rider-a.packaging-a.store_alloc; a['orders']=post.groupby(g).size(); return a
show('Margin per order by hour band',unit('band'))
u=unit(['city','night']); 
# charge idle store-nights to night orders
idle=sn.cost.groupby(sn.city).sum()-night.groupby('city').store_alloc.sum()
for city,v in idle.items(): u.loc[(city,True),'store_alloc']+=v/u.loc[(city,True),'orders']; u.loc[(city,True),'cm']-=v/u.loc[(city,True),'orders']
show('City x night',u); print('idle cost',idle.sum())
show('Night by hour (before store cost)',night.groupby('hr')[['cm','gmv']].mean().assign(orders=night.groupby('hr').size()))
tot=sn.cost.sum(); C=night.cm.sum()
print('\nnight contrib before store',C,'store cost',tot,'net',C-tot,'per night',(C-tot)/56)
print('refund sensitivity: full refund',(C-tot-night.refund.sum())/len(night),'22% of refund',(C-tot-.22*night.refund.sum())/len(night))
print('day with full refunds',(post[~post.night].cm.sum()-post[~post.night].refund.sum())/(~post.night).sum())
k=night.groupby(['experiment_group'])[['cm','delivery_fee']].mean(); show('Night cm before store by group',k)
ns=night.groupby(['store_id',night.ts.dt.date]).size(); print('orders per store-night',ns.mean(),'breakeven at current mix',2300/night.cm.mean(), 'by group',(2300/k.cm).to_dict())
show('per store: net night margin',(night.groupby('store_id').cm.sum()-sn.groupby('store_id').cost.sum()).sort_values())
# weekly trend
wk=((night.ts.dt.normalize()-pd.Timestamp('2026-09-28')).dt.days//7+1)
w=night.groupby(wk).agg(orders=('cm','size'),cm=('cm','sum')); w['net_per_order']=(w.cm-tot/8)/w.orders; show('Night by week',w)
# ---------- experiment ----------
U=e[['experiment_group']].copy(); U['city']=c.city
def add(name,s): U[name]=s.reindex(U.index).fillna(0)
pre=o[~o.post]
add('pre_orders',pre.groupby('customer_id').size()); add('pre_gmv',pre.groupby('customer_id').gmv.sum())
add('n_orders',night.groupby('customer_id').size()); U['converted']=(U.n_orders>0).astype(float)
add('day_orders',post[~post.night].groupby('customer_id').size()); add('all_orders',post.groupby('customer_id').size())
add('n_gmv',night.groupby('customer_id').gmv.sum()); add('n_cm',night.groupby('customer_id').cm.sum()); add('all_cm',post.groupby('customer_id').cm.sum()); add('n_refund',night.groupby('customer_id').refund.sum())
T=U[U.experiment_group=='free_delivery']; K=U[U.experiment_group=='control']
print('\ngroups',len(T),len(K),'SRM p',stats.chisquare([len(T),len(K)]).pvalue)
print('city balance p',stats.chi2_contingency(pd.crosstab(U.city,U.experiment_group)).pvalue)
def test(col):
    g=U.experiment_group=='free_delivery'; a,b=U.loc[g,col],U.loc[~g,col]; d=a.mean()-b.mean(); se=np.sqrt(a.var()/len(a)+b.var()/len(b))
    return dict(free=a.mean(),control=b.mean(),diff=d,lo=d-1.96*se,hi=d+1.96*se,p=2*stats.norm.sf(abs(d/se)),lift_pct=100*d/b.mean())
def ratio(col,den='n_orders'):
    out=[]; 
    for g in (T,K):
        r=g[col].sum()/g[den].sum(); v=np.var(g[col]-r*g[den],ddof=1)/len(g)/g[den].mean()**2; out.append((r,v))
    d=out[0][0]-out[1][0]; se=np.sqrt(out[0][1]+out[1][1])
    return dict(free=out[0][0],control=out[1][0],diff=d,lo=d-1.96*se,hi=d+1.96*se,p=2*stats.norm.sf(abs(d/se)),lift_pct=100*d/out[1][0])
R={m:test(m) for m in ['pre_orders','pre_gmv','converted','n_orders','day_orders','all_orders','n_cm','all_cm']}
R['night AOV']=ratio('n_gmv'); R['night cm per order']=ratio('n_cm'); R['refund share of GMV']=ratio('n_refund','n_gmv')
R=pd.DataFrame(R).T; show('Experiment (per assigned user unless ratio)',R); R.to_csv('out/experiment.csv')
W=[]
for i in range(1,9):
    s=night[wk==i].groupby('customer_id').size(); add('w',s); r=test('w'); r['week']=i; W.append(r)
W=pd.DataFrame(W).set_index('week'); show('Novelty: night orders per user by week',W); W.to_csv('out/novelty.csv')
# per-user slope of weekly treatment effect
x=np.arange(1,9)-4.5; wt=x/(x**2).sum()
m=night.groupby(['customer_id',wk]).size().unstack(fill_value=0).reindex(U.index,fill_value=0)
U['slope']=m.values@wt; T=U[U.experiment_group=='free_delivery']; K=U[U.experiment_group=='control']; show('Slope of effect per week',pd.Series(test('slope')))
# total money effect of free delivery, scaled to all users
print('all-night net if everyone free / control:',[len(U)*g.n_cm.mean()-tot for g in (T,K)])
# bonus: do night users order more in the day?
U['is_n']=U.converted
show('Day orders per user, night users vs others, pre and post',U.groupby('is_n')[['pre_orders','day_orders']].mean())
# bonus: forecast
d=night.groupby(night.ts.dt.normalize()).size()
def fc(h,n): 
    last=h[-28:]; dow=last.groupby(last.index.dayofweek).mean()
    idx=pd.date_range(h.index[-1]+pd.Timedelta(days=1),periods=n); return pd.Series(dow.reindex(idx.dayofweek).values,index=idx)
bt=fc(d[:-14],14); print('\nbacktest MAPE %',100*(abs(bt-d[-14:])/d[-14:]).mean())
f=fc(d,28); f.round().rename('night_orders').to_csv('out/forecast.csv'); show('Forecast weekly',f.resample('7D').sum()); show('actual weekly',d.resample('7D').sum())
