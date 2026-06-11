from __future__ import annotations


SCREEN_LABELS = {
    "dashboard": "Dashboard",
    "assets": "Asset Register",
    "newasset": "Add / Update Asset",
    "allocation": "Asset Allocation",
    "maintenance": "Maintenance",
    "transfer": "Transfer / Movement",
    "depreciation": "Depreciation & Lifecycle",
    "scrap": "Disposal / Scrap",
    "reports": "Reports",
}


ROLE_POLICIES = {
    "ADMINISTRATOR": {
        "label": "Administrator",
        "screens": list(SCREEN_LABELS),
        "actions": {
            "can_manage_assets": True,
            "can_allocate_assets": True,
            "can_raise_maintenance": True,
            "can_transfer_assets": True,
            "can_manage_disposals": True,
            "can_view_lifecycle": True,
            "can_view_reports": True,
        },
    },
    "ASSET_MANAGER": {
        "label": "Asset Manager",
        "screens": list(SCREEN_LABELS),
        "actions": {
            "can_manage_assets": True,
            "can_allocate_assets": True,
            "can_raise_maintenance": True,
            "can_transfer_assets": True,
            "can_manage_disposals": True,
            "can_view_lifecycle": True,
            "can_view_reports": True,
        },
    },
    "DEPARTMENT_USER": {
        "label": "Department User",
        "screens": ["dashboard", "assets", "allocation", "maintenance", "transfer", "reports"],
        "actions": {
            "can_manage_assets": False,
            "can_allocate_assets": False,
            "can_raise_maintenance": True,
            "can_transfer_assets": True,
            "can_manage_disposals": False,
            "can_view_lifecycle": False,
            "can_view_reports": True,
        },
    },
    "AUDITOR": {
        "label": "Auditor",
        "screens": ["dashboard", "assets", "depreciation", "scrap", "reports"],
        "actions": {
            "can_manage_assets": False,
            "can_allocate_assets": False,
            "can_raise_maintenance": False,
            "can_transfer_assets": False,
            "can_manage_disposals": False,
            "can_view_lifecycle": True,
            "can_view_reports": True,
        },
    },
}


def get_role_policy(role_code: str) -> dict:
    return ROLE_POLICIES.get(role_code, ROLE_POLICIES["DEPARTMENT_USER"])
