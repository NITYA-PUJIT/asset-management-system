# Asset Management System Backend

FastAPI backend for the new asset management module. It connects to `power_billing_db`, creates a fresh `ams_*` table set for this module, and reuses existing `offices`, `employees`, and selected asset source tables where available.

## Run

1. Copy `.env.example` to `.env` if you need to override defaults.
2. Install requirements:
   - `pip install -r requirements.txt`
3. Start the API:
   - `python main.py`

The API starts on `http://127.0.0.1:4310`.

## Bootstrap behavior

- Creates module tables with the `ams_` prefix.
- Seeds four role-based users if they do not exist yet:
  - `asset_admin`
  - `asset_manager`
  - `dept_user`
  - `asset_auditor`
- Default password for seeded users:
  - `Password@123`
- Syncs any existing data from `pm_assets`, `asset_registry_manual_entries`, and `asset_manual_work_orders` into the new module where possible.
