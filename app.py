import glob
import pandas as pd, plotly.express as px, streamlit as st
st.set_page_config(page_title="Zippto Night Owl", layout="wide")

@st.cache_data
def load(path):
    o = pd.read_parquet(path)
    o['week'] = o.ts.dt.to_period('W').dt.start_time.dt.date
    o['margin'] = o.net_rev - o.rider - o.packaging - o.store_alloc
    o['on_time'] = (o.delivered_minutes <= o.promised_minutes) * 100
    return o

files = glob.glob('**/*orders_clean*', recursive=True)
if not files:
    st.error(f"Data file not found. App can see: {glob.glob('**/*', recursive=True)}")
    st.stop()

o = load(files[0])
st.title("Zippto: is night delivery worth it?")
f = o
for col, label in [('city','City'), ('band','Hour band'), ('week','Week'), ('experiment_group','Experiment group')]:
    sel = st.sidebar.multiselect(label, sorted(o[col].dropna().unique()))
    if sel:
        f = f[f[col].isin(sel)]
if f.empty:
    st.warning("No orders match these filters.")
    st.stop()

rep = (f.groupby('customer_id').size() >= 2).mean() * 100
metrics = [("Orders", f"{len(f):,}"), ("GMV", f"₹{f.gmv.sum()/1e7:.2f} Cr"), ("AOV", f"₹{f.gmv.mean():.0f}"),
           ("Margin/order", f"₹{f.margin.mean():.2f}"), ("Repeat rate", f"{rep:.1f}%"), ("On time", f"{f.on_time.mean():.1f}%")]
for c, (k, v) in zip(st.columns(6), metrics):
    c.metric(k, v)
st.caption("Repeat rate = customers with 2+ orders in the current selection. Night store cost is spread over that store-night's orders.")

def agg(by):
    g = f.groupby(by).agg(orders=('gmv','size'), gmv=('gmv','sum'), aov=('gmv','mean'),
                          margin_per_order=('margin','mean'), on_time_pct=('on_time','mean'))
    n = f.groupby(by + ['customer_id']).size()
    g['repeat_pct'] = (n >= 2).groupby(level=list(range(len(by)))).mean() * 100
    return g.reset_index()

m = st.selectbox("Trend metric", ['orders','gmv','aov','margin_per_order','repeat_pct','on_time_pct'], index=3)
st.plotly_chart(px.line(agg(['week','experiment_group']), x='week', y=m, color='experiment_group'))
st.subheader("Drill down: city → store → hour")
st.dataframe(agg(['city']))
city = st.selectbox("City", sorted(f.city.unique()))
f = f[f.city == city]
st.dataframe(agg(['store_id']))
store = st.selectbox("Store", sorted(f.store_id.unique()))
f = f[f.store_id == store]
st.dataframe(agg(['hr']))

import chat
chat.render()
