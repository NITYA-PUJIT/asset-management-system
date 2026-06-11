from __future__ import annotations

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.encoders import jsonable_encoder
from fastapi.middleware.cors import CORSMiddleware

from .auth import get_current_user, login_user, logout_user, require_roles
from .bootstrap import ensure_schema
from .config import settings
from .db import fetch_one
from .schemas import AllocationPayload, AssetPayload, DisposalPayload, LoginRequest, MaintenancePayload, TransferPayload
from .services import (
    create_allocation,
    create_asset,
    create_disposal,
    create_maintenance_ticket,
    create_transfer,
    get_dashboard_data,
    get_lifecycle_data,
    get_lookups,
    get_reports_data,
    list_allocations,
    list_assets,
    list_disposals,
    list_maintenance,
    list_transfers,
    update_asset,
)


app = FastAPI(title=settings.app_name)
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup() -> None:
    ensure_schema()


@app.get("/api/health")
def health() -> dict[str, str]:
    row = fetch_one("SELECT DATABASE() AS database_name")
    return {"ok": "true", "database": row["database_name"] if row else settings.db_name}


@app.post("/api/auth/login")
def login(payload: LoginRequest) -> dict:
    return jsonable_encoder(login_user(payload.username, payload.password, payload.role_code))


@app.post("/api/auth/logout")
def logout(authorization: str | None = Header(default=None), _: dict = Depends(get_current_user)) -> dict[str, bool]:
    return logout_user(authorization)


@app.get("/api/lookups")
def lookups(_: dict = Depends(get_current_user)) -> dict:
    return jsonable_encoder(get_lookups())


@app.get("/api/dashboard")
def dashboard(_: dict = Depends(get_current_user)) -> dict:
    return jsonable_encoder(get_dashboard_data())


@app.get("/api/assets")
def assets(
    search: str | None = Query(default=None),
    category: str | None = Query(default=None),
    status: str | None = Query(default=None),
    _: dict = Depends(get_current_user),
) -> dict:
    return jsonable_encoder(list_assets(search=search, category=category, status=status))


@app.post("/api/assets")
def add_asset(payload: AssetPayload, user: dict = Depends(get_current_user)) -> dict:
    require_roles(user, {"ADMINISTRATOR", "ASSET_MANAGER"})
    return jsonable_encoder(create_asset(payload.model_dump(), user))


@app.put("/api/assets/{asset_id}")
def edit_asset(asset_id: int, payload: AssetPayload, user: dict = Depends(get_current_user)) -> dict:
    require_roles(user, {"ADMINISTRATOR", "ASSET_MANAGER"})
    try:
        return jsonable_encoder(update_asset(asset_id, payload.model_dump(), user))
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/api/allocations")
def allocations(_: dict = Depends(get_current_user)) -> dict:
    return jsonable_encoder(list_allocations())


@app.post("/api/allocations")
def add_allocation(payload: AllocationPayload, user: dict = Depends(get_current_user)) -> dict:
    require_roles(user, {"ADMINISTRATOR", "ASSET_MANAGER"})
    try:
        return jsonable_encoder(create_allocation(payload.model_dump(), user))
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/api/maintenance")
def maintenance(_: dict = Depends(get_current_user)) -> dict:
    return jsonable_encoder(list_maintenance())


@app.post("/api/maintenance")
def add_maintenance(payload: MaintenancePayload, user: dict = Depends(get_current_user)) -> dict:
    require_roles(user, {"ADMINISTRATOR", "ASSET_MANAGER", "DEPARTMENT_USER"})
    return jsonable_encoder(create_maintenance_ticket(payload.model_dump(), user))


@app.get("/api/transfers")
def transfers(_: dict = Depends(get_current_user)) -> dict:
    return jsonable_encoder(list_transfers())


@app.post("/api/transfers")
def add_transfer(payload: TransferPayload, user: dict = Depends(get_current_user)) -> dict:
    require_roles(user, {"ADMINISTRATOR", "ASSET_MANAGER", "DEPARTMENT_USER"})
    return jsonable_encoder(create_transfer(payload.model_dump(), user))


@app.get("/api/lifecycle")
def lifecycle(_: dict = Depends(get_current_user)) -> dict:
    return jsonable_encoder(get_lifecycle_data())


@app.get("/api/disposals")
def disposals(_: dict = Depends(get_current_user)) -> dict:
    return jsonable_encoder(list_disposals())


@app.post("/api/disposals")
def add_disposal(payload: DisposalPayload, user: dict = Depends(get_current_user)) -> dict:
    require_roles(user, {"ADMINISTRATOR", "ASSET_MANAGER"})
    return jsonable_encoder(create_disposal(payload.model_dump(), user))


@app.get("/api/reports")
def reports(_: dict = Depends(get_current_user)) -> dict:
    return jsonable_encoder(get_reports_data())
