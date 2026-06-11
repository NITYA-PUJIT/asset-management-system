from __future__ import annotations

from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str
    password: str
    role_code: str = Field(alias="role_code")


class AssetPayload(BaseModel):
    asset_code: str | None = None
    asset_name: str
    category: str
    sub_category: str | None = None
    brand: str | None = None
    model: str | None = None
    serial_number: str | None = None
    purchase_cost: Decimal | None = None
    purchase_date: date | None = None
    vendor_id: int | None = None
    vendor_name: str | None = None
    warranty_till: date | None = None
    asset_condition: str | None = "New"
    office_id: int | None = None
    location_label: str | None = None
    department: str | None = None
    custodian_employee_id: int | None = None
    custodian_name: str | None = None
    barcode: str | None = None
    description: str | None = None
    status: str | None = "Active"
    useful_life_years: int | None = 5
    salvage_value: Decimal | None = Decimal("0")


class AllocationPayload(BaseModel):
    asset_id: int
    employee_id: int | None = None
    employee_name: str | None = None
    department: str | None = None
    issue_date: date
    expected_return_date: date | None = None
    allocation_type: str = "Permanent"
    approval_status: str = "APPROVED"
    status: str = "ASSIGNED"
    notes: str | None = None


class MaintenancePayload(BaseModel):
    asset_id: int
    problem: str
    vendor_id: int | None = None
    vendor_name: str | None = None
    engineer_name: str | None = None
    raised_date: date
    next_service_date: date | None = None
    maintenance_type: str | None = "Breakdown"
    status: str = "OPEN"
    remarks: str | None = None


class TransferPayload(BaseModel):
    asset_id: int
    from_office_id: int | None = None
    from_location: str | None = None
    to_office_id: int | None = None
    to_location: str | None = None
    transfer_date: date
    approved_by: str | None = None
    transport_details: str | None = None
    handover_status: str = "Pending"
    receipt_status: str = "Not Received"
    status: str = "IN_TRANSIT"
    remarks: str | None = None


class DisposalPayload(BaseModel):
    asset_id: int
    reason: str
    committee_review: str | None = "Pending"
    expected_salvage: Decimal | None = Decimal("0")
    status: str = "UNDER_REVIEW"
    approved_date: date | None = None
    disposed_date: date | None = None
    remarks: str | None = None
