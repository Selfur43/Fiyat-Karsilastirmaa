# Purchasing Quick Quote - controlled development build

Install: `pip install -r requirements.txt`; run: `streamlit run app.py`; test: `pytest -q tests`.

This standalone package includes Excel source import, SHA256 deduplication, approved material/supplier aliases, `.msg` and `.eml` text offer candidates, local SQLite persistence, review queue, and manually confirmed EUR savings calculation. Sources are processed sequentially to avoid concurrent heavy import jobs.

**Persistence limitation:** SQLite persists across app reruns only if the configured `PURCHASING_DB` path is on durable storage. Streamlit Community Cloud local disk is NOT durable across restarts. Deploy on an IT-approved persistent volume or migrate to PostgreSQL for company production. Never put supplier data or DB files in GitHub.

**Not production certified:** Three real Excel layouts, CBD reader, nested HTML quote tables, old-vs-new forwarded message price reconciliation, automatic approved FX, and multi-supplier annual volume allocation are NOT fully implemented. The newest `.msg` timestamp alone cannot establish which copied historical table rows were newly offered. Such records require manual review.
