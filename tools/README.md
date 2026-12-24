# Project tools

- `manual/` contains convenience and integration scripts. Run them from the repository root. `fetch_ndr.py` reads the configured TMS and writes local SQLite data; `test_eval.py` calls the local backend evaluation endpoint. Use sandbox credentials only.
- `legacy/` contains one-off diagnostics and repair scripts from earlier development. They are not part of the app or automated test suite. Repair scripts can modify source files, so inspect them before running.
- `legacy/prototype/` contains the earlier standalone SQLite conversation prototype, retained for the manual conversation script.
- `../artifacts/logs/` holds historical command output and is ignored by Git.
