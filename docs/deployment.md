# Local deployment

Run the Streamlit app on loopback for local research. For a persistent SQLite database, create it first and set `BOOKRUNNER_DB` to its full path. Without the variable the app builds an in-memory database from the shipped fixtures.

```powershell
python -m bookrunner init-db bookrunner.sqlite
$env:BOOKRUNNER_DB = (Resolve-Path bookrunner.sqlite).Path
python -m streamlit run app.py --server.address=127.0.0.1
```

```sh
python -m bookrunner import-market bookrunner.sqlite market_private/prices.csv --provider "Licensed provider" --license-ref "Entitlement identifier"
python -m bookrunner import-comparables bookrunner.sqlite market_private/comparables.csv
```

Back up the database before refreshing source files. Initialize a new database for this audit release. Comparable CSV exports now require a financial disclosure date. Re-import retained licensed files into the new database. Streamlit opens existing databases read-only. For a private network deployment, place it behind an authenticated HTTPS reverse proxy and scope access to the data entitlement.

## Container

```sh
docker build -t bookrunner:local .
docker run --rm -p 127.0.0.1:8501:8501 bookrunner:local
```

For entitled data, mount a directory accessible to the container service account and point `BOOKRUNNER_DB` at the imported database. Check `/_stcore/health` for process readiness.

The checked-in CI definition runs the tests, financial reconciliation and artifact builds on Windows and Ubuntu. GitHub CI requires later authorized publication and account verification.

