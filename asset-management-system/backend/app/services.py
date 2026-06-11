from __future__ import annotations

from collections import Counter
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from .db import fetch_all, fetch_one, transaction
from .rbac import ROLE_POLICIES, SCREEN_LABELS


DEFAULT_CATEGORIES = [
    "IT Equipment",
    "Electrical",
    "Furniture",
    "Vehicles",
    "Tools",
    "Transformer",
    "Breaker",
    "Panel",
    "Capacitor",
]

DEFAULT_SUBCATEGORIES = {
    "IT Equipment": ["Laptop", "Desktop", "Printer", "Server", "UPS"],
    "Electrical": ["UPS", "Panel", "Battery Bank", "Switchgear"],
    "Furniture": ["Chair", "Desk", "Cabinet", "Rack"],
    "Vehicles": ["Jeep", "Bolero", "Motorcycle", "Utility Van"],
    "Tools": ["Testing Kit", "Clamp Meter", "Safety Kit", "Inspection Tool"],
}

DEFAULT_DEPARTMENTS = [
    "Administration",
    "Audit",
    "Engineering",
    "Field Team",
    "Finance",
    "IT Cell",
    "Maintenance Cell",
    "Operations",
]

ASSET_STATUSES = [
    "Active",
    "Allocated",
    "Maintenance",
    "In Transit",
    "Under Disposal",
    "Disposed",
    "Retired",
]


def get_lookups() -> dict[str, Any]:
    offices = fetch_all(
        """
        SELECT id, office_code, office_name, office_type
        FROM offices
        WHERE status = 'ACTIVE'
        ORDER BY office_type, office_name
        """
    )
    employees = fetch_all(
        """
        SELECT
            e.employee_id,
            e.employee_code,
            e.employee_name,
            e.designation,
            e.office_id,
            o.office_name
        FROM employees e
        LEFT JOIN offices o ON o.id = e.office_id
        ORDER BY e.employee_name, e.employee_id
        """
    )
    vendors = fetch_all(
        """
        SELECT id, vendor_name, contact_person, phone, email
        FROM ams_vendors
        WHERE status = 'ACTIVE'
        ORDER BY vendor_name
        """
    )
    categories = sorted(
        {
            *DEFAULT_CATEGORIES,
            *{
                row["category"]
                for row in fetch_all("SELECT DISTINCT category FROM ams_assets WHERE category IS NOT NULL AND category <> ''")
            },
        }
    )

    return {
        "roles": [
            {"code": role_code, "label": config["label"]}
            for role_code, config in ROLE_POLICIES.items()
        ],
        "offices": offices,
        "employees": employees,
        "vendors": vendors,
        "categories": categories,
        "sub_categories": DEFAULT_SUBCATEGORIES,
        "departments": DEFAULT_DEPARTMENTS,
        "asset_statuses": ASSET_STATUSES,
        "screen_labels": SCREEN_LABELS,
    }


def _current_allocations(cursor: Any) -> dict[int, dict[str, Any]]:
    cursor.execute(
        """
        SELECT aa.*
        FROM ams_asset_allocations aa
        JOIN (
            SELECT asset_id, MAX(id) AS max_id
            FROM ams_asset_allocations
            GROUP BY asset_id
        ) latest ON latest.max_id = aa.id
        """
    )
    return {row["asset_id"]: row for row in cursor.fetchall()}


def get_dashboard_data() -> dict[str, Any]:
    with transaction() as (_, cursor):
        cursor.execute("SELECT COUNT(*) AS total_assets FROM ams_assets")
        total_assets = cursor.fetchone()["total_assets"]

        allocations = _current_allocations(cursor)
        assigned_assets = sum(1 for row in allocations.values() if row["status"] in {"ASSIGNED", "IN_USE"})

        cursor.execute(
            """
            SELECT COUNT(*) AS total
            FROM ams_maintenance_tickets
            WHERE status IN ('OPEN', 'IN_PROGRESS', 'OVERDUE')
            """
        )
        under_maintenance = cursor.fetchone()["total"]

        cursor.execute(
            """
            SELECT COUNT(*) AS total
            FROM ams_asset_disposals
            WHERE status IN ('UNDER_REVIEW', 'APPROVED', 'DISPOSED')
            """
        )
        retired_scrap = cursor.fetchone()["total"]

        cursor.execute(
            """
            SELECT category, COUNT(*) AS total
            FROM ams_assets
            GROUP BY category
            ORDER BY total DESC, category
            LIMIT 6
            """
        )
        categories = cursor.fetchall()

        activities = []
        for query, formatter in [
            (
                """
                SELECT asset_code, asset_name, created_at
                FROM ams_assets
                ORDER BY updated_at DESC
                LIMIT 4
                """,
                lambda row: {
                    "title": f"{row['asset_code']} registered",
                    "detail": row["asset_name"],
                    "time": row["created_at"],
                },
            ),
            (
                """
                SELECT t.ticket_no, a.asset_code, t.problem, t.created_at
                FROM ams_maintenance_tickets t
                JOIN ams_assets a ON a.id = t.asset_id
                ORDER BY t.updated_at DESC
                LIMIT 4
                """,
                lambda row: {
                    "title": f"{row['ticket_no']} raised",
                    "detail": f"{row['asset_code']}: {row['problem']}",
                    "time": row["created_at"],
                },
            ),
            (
                """
                SELECT tr.ref_no, a.asset_code, COALESCE(tr.to_location, o.office_name) AS target_location, tr.created_at
                FROM ams_asset_transfers tr
                JOIN ams_assets a ON a.id = tr.asset_id
                LEFT JOIN offices o ON o.id = tr.to_office_id
                ORDER BY tr.updated_at DESC
                LIMIT 4
                """,
                lambda row: {
                    "title": f"{row['asset_code']} moved",
                    "detail": f"{row['ref_no']} to {row['target_location'] or 'destination pending'}",
                    "time": row["created_at"],
                },
            ),
        ]:
            cursor.execute(query)
            activities.extend(formatter(row) for row in cursor.fetchall())

        recent_activities = sorted(activities, key=lambda item: item["time"], reverse=True)[:5]

    return {
        "summary": {
            "total_assets": total_assets,
            "assigned_assets": assigned_assets,
            "under_maintenance": under_maintenance,
            "retired_scrap": retired_scrap,
        },
        "categories": categories,
        "recent_activities": recent_activities,
    }


def list_assets(search: str | None = None, category: str | None = None, status: str | None = None) -> dict[str, Any]:
    with transaction() as (_, cursor):
        sql = """
            SELECT
                a.*,
                o.office_name,
                v.vendor_name AS vendor_name_lookup,
                e.employee_name AS custodian_employee_name
            FROM ams_assets a
            LEFT JOIN offices o ON o.id = a.office_id
            LEFT JOIN ams_vendors v ON v.id = a.vendor_id
            LEFT JOIN employees e ON e.employee_id = a.custodian_employee_id
            WHERE 1 = 1
        """
        params: list[Any] = []

        if search:
            sql += """
                AND (
                    a.asset_code LIKE %s OR
                    a.asset_name LIKE %s OR
                    COALESCE(a.location_label, '') LIKE %s OR
                    COALESCE(a.department, '') LIKE %s OR
                    COALESCE(a.custodian_name, '') LIKE %s
                )
            """
            wildcard = f"%{search.strip()}%"
            params.extend([wildcard] * 5)

        if category and category != "All Categories":
            sql += " AND a.category = %s"
            params.append(category)

        if status and status != "All Status":
            sql += " AND a.status = %s"
            params.append(status)

        sql += " ORDER BY a.updated_at DESC, a.asset_code"
        cursor.execute(sql, params)
        items = cursor.fetchall()

        current_allocations = _current_allocations(cursor)
        for item in items:
            allocation = current_allocations.get(item["id"])
            item["current_allocation"] = allocation
            item["custodian_display"] = (
                item["custodian_employee_name"]
                or item["custodian_name"]
                or (allocation["employee_name"] if allocation else None)
                or "Unassigned"
            )
            item["display_location"] = item["office_name"] or item["location_label"] or "Not mapped"
            item["vendor_display"] = item["vendor_name_lookup"] or item["vendor_name"]

        summary = {
            "total": len(items),
            "assigned": sum(
                1
                for item in items
                if item["current_allocation"] and item["current_allocation"]["status"] in {"ASSIGNED", "IN_USE"}
            ),
            "maintenance_due": sum(
                1
                for item in items
                if item["next_maintenance_date"] and item["next_maintenance_date"] < date.today()
            ),
            "disposed": sum(1 for item in items if item["status"] in {"Disposed", "Retired"}),
        }

    return {"items": items, "summary": summary}


def _create_or_resolve_vendor(cursor: Any, vendor_id: int | None, vendor_name: str | None) -> tuple[int | None, str | None]:
    if vendor_id:
        cursor.execute("SELECT id, vendor_name FROM ams_vendors WHERE id = %s LIMIT 1", (vendor_id,))
        row = cursor.fetchone()
        if row:
            return row["id"], row["vendor_name"]

    if not vendor_name:
        return None, None

    cursor.execute(
        """
        INSERT INTO ams_vendors (vendor_name)
        VALUES (%s)
        ON DUPLICATE KEY UPDATE vendor_name = VALUES(vendor_name)
        """,
        (vendor_name.strip(),),
    )
    cursor.execute("SELECT id, vendor_name FROM ams_vendors WHERE vendor_name = %s LIMIT 1", (vendor_name.strip(),))
    row = cursor.fetchone()
    return row["id"], row["vendor_name"]


def _generate_asset_code(cursor: Any, category: str, sub_category: str | None) -> str:
    parts = [segment for segment in [category, sub_category] if segment]
    prefix_seed = "".join(token[0] for token in " ".join(parts).replace("/", " ").split()[:2]).upper() or "AS"
    prefix = f"AS-{prefix_seed}"
    cursor.execute(
        "SELECT COUNT(*) AS total FROM ams_assets WHERE asset_code LIKE %s",
        (f"{prefix}-%",),
    )
    sequence = cursor.fetchone()["total"] + 1
    return f"{prefix}-{sequence:05d}"


def create_asset(payload: dict[str, Any], user: dict[str, Any]) -> dict[str, Any]:
    with transaction() as (_, cursor):
        vendor_id, vendor_name = _create_or_resolve_vendor(cursor, payload.get("vendor_id"), payload.get("vendor_name"))
        asset_code = payload.get("asset_code") or _generate_asset_code(cursor, payload["category"], payload.get("sub_category"))

        cursor.execute(
            """
            INSERT INTO ams_assets (
                asset_code,
                asset_name,
                category,
                sub_category,
                brand,
                model,
                serial_number,
                purchase_cost,
                purchase_date,
                vendor_id,
                vendor_name,
                warranty_till,
                asset_condition,
                office_id,
                location_label,
                department,
                custodian_employee_id,
                custodian_name,
                barcode,
                description,
                status,
                useful_life_years,
                salvage_value,
                created_by
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                asset_code,
                payload["asset_name"],
                payload["category"],
                payload.get("sub_category"),
                payload.get("brand"),
                payload.get("model"),
                payload.get("serial_number"),
                payload.get("purchase_cost"),
                payload.get("purchase_date"),
                vendor_id,
                vendor_name,
                payload.get("warranty_till"),
                payload.get("asset_condition") or "New",
                payload.get("office_id"),
                payload.get("location_label"),
                payload.get("department"),
                payload.get("custodian_employee_id"),
                payload.get("custodian_name"),
                payload.get("barcode"),
                payload.get("description"),
                payload.get("status") or "Active",
                payload.get("useful_life_years") or 5,
                payload.get("salvage_value") or Decimal("0"),
                user["id"],
            ),
        )
        asset_id = cursor.lastrowid

    return {"asset_id": asset_id, "asset_code": asset_code}


def update_asset(asset_id: int, payload: dict[str, Any], user: dict[str, Any]) -> dict[str, Any]:
    with transaction() as (_, cursor):
        cursor.execute("SELECT id FROM ams_assets WHERE id = %s LIMIT 1", (asset_id,))
        if not cursor.fetchone():
            raise ValueError("Asset not found.")

        vendor_id, vendor_name = _create_or_resolve_vendor(cursor, payload.get("vendor_id"), payload.get("vendor_name"))
        cursor.execute(
            """
            UPDATE ams_assets
            SET
                asset_name = %s,
                category = %s,
                sub_category = %s,
                brand = %s,
                model = %s,
                serial_number = %s,
                purchase_cost = %s,
                purchase_date = %s,
                vendor_id = %s,
                vendor_name = %s,
                warranty_till = %s,
                asset_condition = %s,
                office_id = %s,
                location_label = %s,
                department = %s,
                custodian_employee_id = %s,
                custodian_name = %s,
                barcode = %s,
                description = %s,
                status = %s,
                useful_life_years = %s,
                salvage_value = %s,
                created_by = %s
            WHERE id = %s
            """,
            (
                payload["asset_name"],
                payload["category"],
                payload.get("sub_category"),
                payload.get("brand"),
                payload.get("model"),
                payload.get("serial_number"),
                payload.get("purchase_cost"),
                payload.get("purchase_date"),
                vendor_id,
                vendor_name,
                payload.get("warranty_till"),
                payload.get("asset_condition") or "New",
                payload.get("office_id"),
                payload.get("location_label"),
                payload.get("department"),
                payload.get("custodian_employee_id"),
                payload.get("custodian_name"),
                payload.get("barcode"),
                payload.get("description"),
                payload.get("status") or "Active",
                payload.get("useful_life_years") or 5,
                payload.get("salvage_value") or Decimal("0"),
                user["id"],
                asset_id,
            ),
        )

    return {"asset_id": asset_id}


def _next_document_number(cursor: Any, table_name: str, column_name: str, prefix: str) -> str:
    year = date.today().year
    cursor.execute(f"SELECT COUNT(*) AS total FROM {table_name} WHERE {column_name} LIKE %s", (f"{prefix}-{year}-%",))
    sequence = cursor.fetchone()["total"] + 1
    return f"{prefix}-{year}-{sequence:03d}"


def list_allocations() -> dict[str, Any]:
    items = fetch_all(
        """
        SELECT
            aa.*,
            a.asset_code,
            a.asset_name,
            e.employee_code,
            e.employee_name AS employee_name_lookup
        FROM ams_asset_allocations aa
        JOIN ams_assets a ON a.id = aa.asset_id
        LEFT JOIN employees e ON e.employee_id = aa.employee_id
        ORDER BY aa.issue_date DESC, aa.id DESC
        """
    )
    summary = {
        "available_assets": fetch_one(
            "SELECT COUNT(*) AS total FROM ams_assets WHERE status NOT IN ('Allocated', 'In Use', 'Disposed', 'Retired', 'Under Disposal')"
        )["total"],
        "allocated_today": sum(1 for item in items if item["issue_date"] == date.today()),
        "pending_returns": sum(1 for item in items if item["expected_return_date"] and item["expected_return_date"] < date.today() and item["status"] != "RETURNED"),
    }
    return {"items": items, "summary": summary}


def create_allocation(payload: dict[str, Any], user: dict[str, Any]) -> dict[str, Any]:
    with transaction() as (_, cursor):
        cursor.execute("SELECT id FROM ams_assets WHERE id = %s LIMIT 1", (payload["asset_id"],))
        if not cursor.fetchone():
            raise ValueError("Asset not found.")

        employee_name = payload.get("employee_name")
        if payload.get("employee_id"):
            cursor.execute(
                """
                SELECT employee_name, designation
                FROM employees
                WHERE employee_id = %s
                LIMIT 1
                """,
                (payload["employee_id"],),
            )
            employee = cursor.fetchone()
            if employee:
                employee_name = employee["employee_name"]
                if not payload.get("department"):
                    payload["department"] = employee["designation"]

        cursor.execute(
            """
            INSERT INTO ams_asset_allocations (
                asset_id,
                employee_id,
                employee_name,
                department,
                issue_date,
                expected_return_date,
                allocation_type,
                approval_status,
                status,
                notes,
                created_by
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                payload["asset_id"],
                payload.get("employee_id"),
                employee_name,
                payload.get("department"),
                payload["issue_date"],
                payload.get("expected_return_date"),
                payload.get("allocation_type") or "Permanent",
                payload.get("approval_status") or "APPROVED",
                payload.get("status") or "ASSIGNED",
                payload.get("notes"),
                user["id"],
            ),
        )
        allocation_id = cursor.lastrowid
        cursor.execute(
            "UPDATE ams_assets SET status = 'Allocated', custodian_employee_id = %s, custodian_name = %s, department = %s WHERE id = %s",
            (
                payload.get("employee_id"),
                employee_name,
                payload.get("department"),
                payload["asset_id"],
            ),
        )

    return {"allocation_id": allocation_id}


def list_maintenance() -> dict[str, Any]:
    items = fetch_all(
        """
        SELECT
            t.*,
            a.asset_code,
            a.asset_name
        FROM ams_maintenance_tickets t
        JOIN ams_assets a ON a.id = t.asset_id
        ORDER BY t.raised_date DESC, t.id DESC
        """
    )
    summary = {
        "open_tickets": sum(1 for item in items if item["status"] in {"OPEN", "IN_PROGRESS", "OVERDUE"}),
        "amc_assets": fetch_one("SELECT COUNT(*) AS total FROM ams_assets WHERE next_maintenance_date IS NOT NULL")["total"],
        "overdue_services": fetch_one("SELECT COUNT(*) AS total FROM ams_assets WHERE next_maintenance_date IS NOT NULL AND next_maintenance_date < CURDATE()")["total"],
    }
    return {"items": items, "summary": summary}


def create_maintenance_ticket(payload: dict[str, Any], user: dict[str, Any]) -> dict[str, Any]:
    with transaction() as (_, cursor):
        vendor_id, vendor_name = _create_or_resolve_vendor(cursor, payload.get("vendor_id"), payload.get("vendor_name"))
        ticket_no = _next_document_number(cursor, "ams_maintenance_tickets", "ticket_no", "MT")
        cursor.execute(
            """
            INSERT INTO ams_maintenance_tickets (
                ticket_no,
                asset_id,
                problem,
                vendor_id,
                vendor_name,
                engineer_name,
                raised_date,
                next_service_date,
                maintenance_type,
                status,
                remarks,
                created_by
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                ticket_no,
                payload["asset_id"],
                payload["problem"],
                vendor_id,
                vendor_name,
                payload.get("engineer_name"),
                payload["raised_date"],
                payload.get("next_service_date"),
                payload.get("maintenance_type"),
                payload.get("status") or "OPEN",
                payload.get("remarks"),
                user["id"],
            ),
        )
        cursor.execute(
            """
            UPDATE ams_assets
            SET
                status = 'Maintenance',
                next_maintenance_date = %s
            WHERE id = %s
            """,
            (payload.get("next_service_date"), payload["asset_id"]),
        )

    return {"ticket_no": ticket_no}


def list_transfers() -> dict[str, Any]:
    items = fetch_all(
        """
        SELECT
            tr.*,
            a.asset_code,
            a.asset_name,
            fo.office_name AS from_office_name,
            toff.office_name AS to_office_name
        FROM ams_asset_transfers tr
        JOIN ams_assets a ON a.id = tr.asset_id
        LEFT JOIN offices fo ON fo.id = tr.from_office_id
        LEFT JOIN offices toff ON toff.id = tr.to_office_id
        ORDER BY tr.transfer_date DESC, tr.id DESC
        """
    )
    return {"items": items}


def create_transfer(payload: dict[str, Any], user: dict[str, Any]) -> dict[str, Any]:
    with transaction() as (_, cursor):
        ref_no = _next_document_number(cursor, "ams_asset_transfers", "ref_no", "TR")
        cursor.execute(
            """
            INSERT INTO ams_asset_transfers (
                ref_no,
                asset_id,
                from_office_id,
                from_location,
                to_office_id,
                to_location,
                transfer_date,
                approved_by,
                transport_details,
                handover_status,
                receipt_status,
                status,
                remarks,
                created_by
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                ref_no,
                payload["asset_id"],
                payload.get("from_office_id"),
                payload.get("from_location"),
                payload.get("to_office_id"),
                payload.get("to_location"),
                payload["transfer_date"],
                payload.get("approved_by"),
                payload.get("transport_details"),
                payload.get("handover_status") or "Pending",
                payload.get("receipt_status") or "Not Received",
                payload.get("status") or "IN_TRANSIT",
                payload.get("remarks"),
                user["id"],
            ),
        )
        asset_status = "In Transit" if payload.get("receipt_status") != "Received" else "Active"
        cursor.execute(
            """
            UPDATE ams_assets
            SET
                office_id = COALESCE(%s, office_id),
                location_label = COALESCE(%s, location_label),
                status = %s
            WHERE id = %s
            """,
            (
                payload.get("to_office_id"),
                payload.get("to_location"),
                asset_status,
                payload["asset_id"],
            ),
        )

    return {"ref_no": ref_no}


def get_lifecycle_data() -> dict[str, Any]:
    assets = fetch_all(
        """
        SELECT
            id,
            asset_code,
            asset_name,
            purchase_cost,
            purchase_date,
            useful_life_years,
            salvage_value,
            status,
            asset_condition
        FROM ams_assets
        ORDER BY asset_code
        """
    )

    today = date.today()
    rows = []
    total_book_value = Decimal("0")
    total_depreciated = Decimal("0")
    near_end_of_life = 0
    replacement_due = 0

    for asset in assets:
        purchase_cost = Decimal(asset["purchase_cost"] or 0)
        salvage_value = Decimal(asset["salvage_value"] or 0)
        useful_life = max(int(asset["useful_life_years"] or 5), 1)
        purchase_date = asset["purchase_date"] or today
        age_days = max((today - purchase_date).days, 0)
        age_years = Decimal(age_days) / Decimal(365)
        annual_depreciation = (purchase_cost - salvage_value) / Decimal(useful_life) if purchase_cost else Decimal("0")
        accumulated = min(annual_depreciation * age_years, max(purchase_cost - salvage_value, Decimal("0")))
        net_book_value = max(purchase_cost - accumulated, salvage_value)

        lifecycle_status = "Healthy"
        if age_years >= Decimal(useful_life):
            lifecycle_status = "End of Life"
            replacement_due += 1
        elif age_years >= Decimal(useful_life - 1):
            lifecycle_status = "Replace Soon"
            near_end_of_life += 1

        total_book_value += net_book_value
        total_depreciated += accumulated

        rows.append(
            {
                **asset,
                "accumulated_depreciation": accumulated,
                "net_book_value": net_book_value,
                "lifecycle_status": lifecycle_status,
            }
        )

    return {
        "summary": {
            "book_value": total_book_value,
            "depreciated_this_fy": total_depreciated,
            "near_end_of_life": near_end_of_life,
            "replacement_due": replacement_due,
        },
        "items": rows,
    }


def list_disposals() -> dict[str, Any]:
    items = fetch_all(
        """
        SELECT
            d.*,
            a.asset_code,
            a.asset_name
        FROM ams_asset_disposals d
        JOIN ams_assets a ON a.id = d.asset_id
        ORDER BY d.created_at DESC, d.id DESC
        """
    )
    return {"items": items}


def create_disposal(payload: dict[str, Any], user: dict[str, Any]) -> dict[str, Any]:
    with transaction() as (_, cursor):
        proposal_no = _next_document_number(cursor, "ams_asset_disposals", "proposal_no", "DP")
        cursor.execute(
            """
            INSERT INTO ams_asset_disposals (
                proposal_no,
                asset_id,
                reason,
                committee_review,
                expected_salvage,
                status,
                approved_date,
                disposed_date,
                remarks,
                created_by
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                proposal_no,
                payload["asset_id"],
                payload["reason"],
                payload.get("committee_review"),
                payload.get("expected_salvage") or Decimal("0"),
                payload.get("status") or "UNDER_REVIEW",
                payload.get("approved_date"),
                payload.get("disposed_date"),
                payload.get("remarks"),
                user["id"],
            ),
        )
        status_value = "Disposed" if payload.get("status") == "DISPOSED" else "Under Disposal"
        cursor.execute(
            "UPDATE ams_assets SET status = %s WHERE id = %s",
            (status_value, payload["asset_id"]),
        )

    return {"proposal_no": proposal_no}


def get_reports_data() -> dict[str, Any]:
    assets = fetch_all(
        """
        SELECT
            asset_code,
            asset_name,
            status,
            barcode,
            serial_number,
            purchase_cost
        FROM ams_assets
        """
    )
    disposals = fetch_all("SELECT status FROM ams_asset_disposals")
    maintenance = fetch_all("SELECT status FROM ams_maintenance_tickets")

    total_assets = len(assets)
    missing_tag_alerts = sum(1 for asset in assets if not asset["barcode"])
    audit_exceptions = sum(1 for asset in assets if not asset["serial_number"] or not asset["purchase_cost"])
    unresolved_exceptions = audit_exceptions + sum(1 for item in disposals if item["status"] == "UNDER_REVIEW")
    reconciliation = round(((total_assets - audit_exceptions) / total_assets) * 100, 1) if total_assets else 100.0

    report_items = [
        {
            "report_name": "Asset Register Report",
            "description": "Complete asset list with location and current operational status.",
            "frequency": "Daily",
            "owner": "Asset Cell",
            "action": "View",
        },
        {
            "report_name": "Depreciation Report",
            "description": "Asset-wise accumulated depreciation and net book value.",
            "frequency": "Monthly",
            "owner": "Finance",
            "action": "View",
        },
        {
            "report_name": "Maintenance Due Report",
            "description": "Assets due or overdue for planned maintenance.",
            "frequency": "Weekly",
            "owner": "Engineering",
            "action": "View",
        },
        {
            "report_name": "Audit Variance Report",
            "description": "Barcode, serial number, and valuation gaps needing audit attention.",
            "frequency": "Quarterly",
            "owner": "Internal Audit",
            "action": "View",
        },
    ]

    return {
        "summary": {
            "audit_exceptions": audit_exceptions,
            "unresolved_exceptions": unresolved_exceptions,
            "missing_tag_alerts": missing_tag_alerts,
            "stock_reconciliation": reconciliation,
            "open_maintenance": sum(1 for item in maintenance if item["status"] in {"OPEN", "IN_PROGRESS", "OVERDUE"}),
        },
        "items": report_items,
    }
