# Release qualification
This is a self-contained GitHub deployable development build, not a certified complete enterprise procurement application.
Implemented: source-by-source Excel import, SQLite on configured storage, approved alias mappings, .msg/.eml plain-text price candidates, duplicate upload protection, manual EUR savings calculation, approval queue, CI tests.
Not implemented: CBD form ingestion in this build, robust HTML and nested forwarded .msg table reconciliation, PostgreSQL connection, approved FX and automatic end-to-end savings from validated baseline, complete sample tracker block extraction, five BI dashboards, enterprise authentication and audit immutability.
Critical: Streamlit Community Cloud local SQLite does not guarantee persistence across server restarts. Do not deploy with confidential company data unless approved by corporate IT.
