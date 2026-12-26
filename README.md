# Zippto Night Owl
Put the dataset CSV/JSON files in `data/`, then:

    pip install -r requirements.txt duckdb tabulate scipy reportlab
    python run.py && python analysis.py && python scenario.py && python docs.py
    streamlit run app.py

- SQL: `sql/` | Report: `out/report.pdf` | CFO memo: `out/cfo_memo.pdf` | AI note: `AI_JUDGMENT.md`
- Live dashboard: - Live dashboard: https://zippto-night-owl-pfekvlxpwnsezrkxpqs5qc.streamlit.app/

## Ask the data
Set `ANTHROPIC_API_KEY` in Streamlit secrets. Never commit the key.
