"""Ask the data: Claude writes one SELECT, DuckDB runs it on the cleaned data."""
import duckdb, re, streamlit as st

SCHEMA = """DuckDB tables. orders: delivered, cleaned orders (3 Aug-22 Nov 2026, IST):
order_id, customer_id, store_id, city (Bengaluru, Mumbai, Gurugram, Hyderabad), ts, hr, band,
night (BOOLEAN, 00-04), post (BOOLEAN, since night launch 28 Sep), experiment_group (free_delivery, control),
gmv, discount, delivery_fee, refund, net_rev, rider, packaging, store_alloc (night store cost share),
promised_minutes, delivered_minutes.
Margin = net_rev - rider - packaging - store_alloc. On time = delivered_minutes <= promised_minutes.
Net GMV = gmv - refund."""

@st.cache_resource
def database():
    con = duckdb.connect()
    con.execute("CREATE TABLE orders AS SELECT * FROM 'out/orders_clean.parquet'")
    con.execute("SET enable_external_access=false")   # generated SQL cannot touch files or network
    con.execute("SET lock_configuration=true")
    return con

def run_sql(sql):
    st_ = duckdb.extract_statements(sql)
    if len(st_) != 1 or st_[0].type != duckdb.StatementType.SELECT:
        raise ValueError("Only a single SELECT query is allowed.")
    return database().cursor().execute(sql).fetchmany(200), database().cursor().execute(sql).description

def write_sql(question, key):
    import anthropic
    r = anthropic.Anthropic(api_key=key).messages.create(
        model="claude-haiku-5-5", max_tokens=1000,
        system=SCHEMA + "\nReply with one DuckDB SELECT query only, no explanation. "
               "If the data cannot answer, reply exactly NO.",
        messages=[{"role": "user", "content": question}])
    text = "".join(b.text for b in r.content if b.type == "text")
    return re.sub(r"```(sql)?", "", text).strip()

def render():
    st.subheader("Ask the data")
    st.caption("Queries all cleaned orders (sidebar filters do not apply). Check the SQL before trusting an answer.")
    try:
        key = st.secrets["ANTHROPIC_API_KEY"]
    except Exception:
        st.info("Add ANTHROPIC_API_KEY in the app's secrets to turn on chat.")
        return
    q = st.chat_input("e.g. Night margin per order by city since launch")
    if not q:
        return
    used = st.session_state.get("asked", 0)
    if used >= 10:
        st.warning("Question limit reached for this session.")
        return
    st.session_state["asked"] = used + 1
    st.chat_message("user").write(q)
    try:
        sql = write_sql(q, key)
        if sql == "NO":
            st.chat_message("assistant").write("This dataset can't answer that.")
            return
        rows, desc = run_sql(sql)
        with st.chat_message("assistant"):
            st.dataframe([dict(zip([d[0] for d in desc], r)) for r in rows])
            st.code(sql, language="sql")
    except Exception as e:
        st.error(f"Could not answer: {e}")
