# Asset Management System

Fresh implementation based on the attached single-file HTML mockup.

## Stack

- Frontend: React + Tailwind + Vite
- Backend: FastAPI + PyMySQL
- Database: MySQL `power_billing_db`

## Structure

- [frontend](E:/new screerns/asset-management-system/frontend)
- [backend](E:/new screerns/asset-management-system/backend)

## What this project does

- Builds a brand-new asset frontend without reusing existing workspace apps.
- Uses a dedicated `ams_*` schema slice inside `power_billing_db`.
- Reuses real shared master tables such as `offices` and `employees`.
- Seeds role users for login, but does not seed fake asset transactions into the UI layer.
- Syncs compatible source data from existing tables like `pm_assets` and `asset_registry_manual_entries` when available.

## Default seeded logins

- `asset_admin`
- `asset_manager`
- `dept_user`
- `asset_auditor`

Password:

- `Password@123`

## Run order

1. Start the backend from [backend](E:/new screerns/asset-management-system/backend)
   - `pip install -r requirements.txt`
   - `python main.py`
2. Start the frontend from [frontend](E:/new screerns/asset-management-system/frontend)
   - `npm install`
   - `npm run dev`

## Ports

- Backend: `4310`
- Frontend: `5176`
