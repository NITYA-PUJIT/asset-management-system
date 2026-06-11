from __future__ import annotations

from typing import Any

from .config import settings
from .db import transaction
from .security import hash_password


DDL_STATEMENTS = [
    """
    CREATE TABLE IF NOT EXISTS ams_roles (
        id BIGINT AUTO_INCREMENT PRIMARY KEY,
        role_code VARCHAR(40) NOT NULL UNIQUE,
        role_name VARCHAR(80) NOT NULL,
        description VARCHAR(255) NULL,
        created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """,
    """
    CREATE TABLE IF NOT EXISTS ams_users (
        id BIGINT AUTO_INCREMENT PRIMARY KEY,
        username VARCHAR(80) NOT NULL UNIQUE,
        password_hash VARCHAR(255) NOT NULL,
        full_name VARCHAR(120) NOT NULL,
        email VARCHAR(120) NULL,
        role_id BIGINT NOT NULL,
        office_id BIGINT NULL,
        employee_id BIGINT NULL,
        status ENUM('ACTIVE', 'INACTIVE') NOT NULL DEFAULT 'ACTIVE',
        created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
        CONSTRAINT fk_ams_users_role FOREIGN KEY (role_id) REFERENCES ams_roles(id),
        CONSTRAINT fk_ams_users_office FOREIGN KEY (office_id) REFERENCES offices(id),
        CONSTRAINT fk_ams_users_employee FOREIGN KEY (employee_id) REFERENCES employees(employee_id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """,
    """
    CREATE TABLE IF NOT EXISTS ams_sessions (
        id BIGINT AUTO_INCREMENT PRIMARY KEY,
        user_id BIGINT NOT NULL,
        token_hash CHAR(64) NOT NULL UNIQUE,
        expires_at DATETIME NOT NULL,
        created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
        CONSTRAINT fk_ams_sessions_user FOREIGN KEY (user_id) REFERENCES ams_users(id) ON DELETE CASCADE
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """,
    """
    CREATE TABLE IF NOT EXISTS ams_vendors (
        id BIGINT AUTO_INCREMENT PRIMARY KEY,
        vendor_name VARCHAR(160) NOT NULL UNIQUE,
        contact_person VARCHAR(120) NULL,
        phone VARCHAR(32) NULL,
        email VARCHAR(120) NULL,
        address VARCHAR(255) NULL,
        status ENUM('ACTIVE', 'INACTIVE') NOT NULL DEFAULT 'ACTIVE',
        created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """,
    """
    CREATE TABLE IF NOT EXISTS ams_assets (
        id BIGINT AUTO_INCREMENT PRIMARY KEY,
        asset_code VARCHAR(40) NOT NULL UNIQUE,
        asset_name VARCHAR(160) NOT NULL,
        category VARCHAR(80) NOT NULL,
        sub_category VARCHAR(80) NULL,
        brand VARCHAR(80) NULL,
        model VARCHAR(120) NULL,
        serial_number VARCHAR(120) NULL,
        purchase_cost DECIMAL(14, 2) NULL,
        purchase_date DATE NULL,
        vendor_id BIGINT NULL,
        vendor_name VARCHAR(160) NULL,
        warranty_till DATE NULL,
        asset_condition VARCHAR(40) NOT NULL DEFAULT 'New',
        office_id BIGINT NULL,
        location_label VARCHAR(255) NULL,
        department VARCHAR(120) NULL,
        custodian_employee_id BIGINT NULL,
        custodian_name VARCHAR(120) NULL,
        barcode VARCHAR(120) NULL,
        description TEXT NULL,
        status VARCHAR(40) NOT NULL DEFAULT 'Active',
        circle VARCHAR(120) NULL,
        last_maintenance_date DATE NULL,
        next_maintenance_date DATE NULL,
        useful_life_years INT NOT NULL DEFAULT 5,
        salvage_value DECIMAL(14, 2) NOT NULL DEFAULT 0,
        source_table VARCHAR(80) NULL,
        source_key VARCHAR(80) NULL,
        created_by BIGINT NULL,
        created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
        CONSTRAINT fk_ams_assets_vendor FOREIGN KEY (vendor_id) REFERENCES ams_vendors(id),
        CONSTRAINT fk_ams_assets_office FOREIGN KEY (office_id) REFERENCES offices(id),
        CONSTRAINT fk_ams_assets_custodian FOREIGN KEY (custodian_employee_id) REFERENCES employees(employee_id),
        CONSTRAINT fk_ams_assets_user FOREIGN KEY (created_by) REFERENCES ams_users(id),
        UNIQUE KEY uq_ams_assets_source (source_table, source_key)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """,
    """
    CREATE TABLE IF NOT EXISTS ams_asset_allocations (
        id BIGINT AUTO_INCREMENT PRIMARY KEY,
        asset_id BIGINT NOT NULL,
        employee_id BIGINT NULL,
        employee_name VARCHAR(120) NULL,
        department VARCHAR(120) NULL,
        issue_date DATE NOT NULL,
        expected_return_date DATE NULL,
        actual_return_date DATE NULL,
        allocation_type VARCHAR(40) NOT NULL DEFAULT 'Permanent',
        approval_status VARCHAR(40) NOT NULL DEFAULT 'APPROVED',
        status VARCHAR(40) NOT NULL DEFAULT 'ASSIGNED',
        notes VARCHAR(500) NULL,
        created_by BIGINT NULL,
        created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
        CONSTRAINT fk_ams_alloc_asset FOREIGN KEY (asset_id) REFERENCES ams_assets(id) ON DELETE CASCADE,
        CONSTRAINT fk_ams_alloc_employee FOREIGN KEY (employee_id) REFERENCES employees(employee_id),
        CONSTRAINT fk_ams_alloc_user FOREIGN KEY (created_by) REFERENCES ams_users(id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """,
    """
    CREATE TABLE IF NOT EXISTS ams_maintenance_tickets (
        id BIGINT AUTO_INCREMENT PRIMARY KEY,
        ticket_no VARCHAR(40) NOT NULL UNIQUE,
        asset_id BIGINT NOT NULL,
        problem VARCHAR(255) NOT NULL,
        vendor_id BIGINT NULL,
        vendor_name VARCHAR(160) NULL,
        engineer_name VARCHAR(120) NULL,
        raised_date DATE NOT NULL,
        next_service_date DATE NULL,
        maintenance_type VARCHAR(80) NULL,
        status VARCHAR(40) NOT NULL DEFAULT 'OPEN',
        remarks VARCHAR(1000) NULL,
        source_table VARCHAR(80) NULL,
        source_key VARCHAR(80) NULL,
        created_by BIGINT NULL,
        created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
        CONSTRAINT fk_ams_ticket_asset FOREIGN KEY (asset_id) REFERENCES ams_assets(id) ON DELETE CASCADE,
        CONSTRAINT fk_ams_ticket_vendor FOREIGN KEY (vendor_id) REFERENCES ams_vendors(id),
        CONSTRAINT fk_ams_ticket_user FOREIGN KEY (created_by) REFERENCES ams_users(id),
        UNIQUE KEY uq_ams_tickets_source (source_table, source_key)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """,
    """
    CREATE TABLE IF NOT EXISTS ams_asset_transfers (
        id BIGINT AUTO_INCREMENT PRIMARY KEY,
        ref_no VARCHAR(40) NOT NULL UNIQUE,
        asset_id BIGINT NOT NULL,
        from_office_id BIGINT NULL,
        from_location VARCHAR(255) NULL,
        to_office_id BIGINT NULL,
        to_location VARCHAR(255) NULL,
        transfer_date DATE NOT NULL,
        approved_by VARCHAR(120) NULL,
        transport_details VARCHAR(255) NULL,
        handover_status VARCHAR(40) NOT NULL DEFAULT 'Pending',
        receipt_status VARCHAR(40) NOT NULL DEFAULT 'Not Received',
        status VARCHAR(40) NOT NULL DEFAULT 'IN_TRANSIT',
        remarks VARCHAR(1000) NULL,
        created_by BIGINT NULL,
        created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
        CONSTRAINT fk_ams_transfer_asset FOREIGN KEY (asset_id) REFERENCES ams_assets(id) ON DELETE CASCADE,
        CONSTRAINT fk_ams_transfer_from_office FOREIGN KEY (from_office_id) REFERENCES offices(id),
        CONSTRAINT fk_ams_transfer_to_office FOREIGN KEY (to_office_id) REFERENCES offices(id),
        CONSTRAINT fk_ams_transfer_user FOREIGN KEY (created_by) REFERENCES ams_users(id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """,
    """
    CREATE TABLE IF NOT EXISTS ams_asset_disposals (
        id BIGINT AUTO_INCREMENT PRIMARY KEY,
        proposal_no VARCHAR(40) NOT NULL UNIQUE,
        asset_id BIGINT NOT NULL,
        reason VARCHAR(255) NOT NULL,
        committee_review VARCHAR(120) NULL,
        expected_salvage DECIMAL(14, 2) NOT NULL DEFAULT 0,
        status VARCHAR(40) NOT NULL DEFAULT 'UNDER_REVIEW',
        approved_date DATE NULL,
        disposed_date DATE NULL,
        remarks VARCHAR(1000) NULL,
        created_by BIGINT NULL,
        created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
        CONSTRAINT fk_ams_disposal_asset FOREIGN KEY (asset_id) REFERENCES ams_assets(id) ON DELETE CASCADE,
        CONSTRAINT fk_ams_disposal_user FOREIGN KEY (created_by) REFERENCES ams_users(id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """,
]


ROLE_SEEDS = [
    ("ADMINISTRATOR", "Administrator", "Full module administration access"),
    ("ASSET_MANAGER", "Asset Manager", "Day-to-day asset operations"),
    ("DEPARTMENT_USER", "Department User", "Department level user and custodian"),
    ("AUDITOR", "Auditor", "Read-only audit and lifecycle review"),
]


USER_SEEDS = [
    ("asset_admin", "Asset Administrator", "ADMINISTRATOR", "CORPORATE"),
    ("asset_manager", "Asset Manager", "ASSET_MANAGER", "CIRCLE"),
    ("dept_user", "Department User", "DEPARTMENT_USER", "DIVISION"),
    ("asset_auditor", "Asset Auditor", "AUDITOR", "CORPORATE"),
]


def ensure_schema() -> None:
    with transaction() as (_, cursor):
        for statement in DDL_STATEMENTS:
            cursor.execute(statement)

        _seed_roles(cursor)
        _seed_users(cursor)
        _sync_pm_assets(cursor)
        _sync_registry_assets(cursor)
        _sync_work_orders(cursor)


def _seed_roles(cursor: Any) -> None:
    for role_code, role_name, description in ROLE_SEEDS:
        cursor.execute(
            """
            INSERT INTO ams_roles (role_code, role_name, description)
            VALUES (%s, %s, %s)
            ON DUPLICATE KEY UPDATE
                role_name = VALUES(role_name),
                description = VALUES(description)
            """,
            (role_code, role_name, description),
        )


def _seed_users(cursor: Any) -> None:
    cursor.execute("SELECT id, role_code FROM ams_roles")
    role_lookup = {row["role_code"]: row["id"] for row in cursor.fetchall()}

    cursor.execute(
        """
        SELECT id, office_type
        FROM offices
        WHERE status = 'ACTIVE'
        ORDER BY FIELD(office_type, 'CORPORATE', 'CIRCLE', 'DIVISION', 'SUB_DIVISION', 'SECTION'), id
        """
    )
    office_rows = cursor.fetchall()
    office_by_type = {row["office_type"]: row["id"] for row in office_rows}
    fallback_office_id = office_rows[0]["id"] if office_rows else None

    password_hash = hash_password(settings.default_seed_password)

    for username, full_name, role_code, office_type in USER_SEEDS:
        office_id = office_by_type.get(office_type, fallback_office_id)
        employee_id = _lookup_employee_id(cursor, office_id)
        cursor.execute(
            """
            INSERT INTO ams_users (
                username,
                password_hash,
                full_name,
                email,
                role_id,
                office_id,
                employee_id,
                status
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, 'ACTIVE')
            ON DUPLICATE KEY UPDATE
                full_name = VALUES(full_name),
                email = VALUES(email),
                role_id = VALUES(role_id),
                office_id = VALUES(office_id),
                employee_id = VALUES(employee_id),
                status = 'ACTIVE'
            """,
            (
                username,
                password_hash,
                full_name,
                f"{username}@asset.local",
                role_lookup[role_code],
                office_id,
                employee_id,
            ),
        )


def _lookup_employee_id(cursor: Any, office_id: int | None) -> int | None:
    if office_id is None:
        return None

    cursor.execute(
        """
        SELECT employee_id
        FROM employees
        WHERE office_id = %s
        ORDER BY employee_id
        LIMIT 1
        """,
        (office_id,),
    )
    row = cursor.fetchone()
    return row["employee_id"] if row else None


def _find_office_id(cursor: Any, location_text: str | None) -> int | None:
    if not location_text:
        return None

    cursor.execute(
        """
        SELECT id
        FROM offices
        WHERE LOWER(office_name) = LOWER(%s) OR LOWER(office_code) = LOWER(%s)
        LIMIT 1
        """,
        (location_text, location_text),
    )
    row = cursor.fetchone()
    return row["id"] if row else None


def _sync_pm_assets(cursor: Any) -> None:
    cursor.execute(
        """
        SELECT code, name, category, location, circle, last_pm, next_pm, status
        FROM pm_assets
        """
    )
    for row in cursor.fetchall():
        office_id = _find_office_id(cursor, row["location"])
        cursor.execute(
            """
            INSERT INTO ams_assets (
                asset_code,
                asset_name,
                category,
                asset_condition,
                office_id,
                location_label,
                status,
                circle,
                last_maintenance_date,
                next_maintenance_date,
                source_table,
                source_key,
                description
            )
            VALUES (%s, %s, %s, %s, %s, %s, 'Active', %s, %s, %s, 'pm_assets', %s, %s)
            ON DUPLICATE KEY UPDATE
                asset_name = VALUES(asset_name),
                category = VALUES(category),
                asset_condition = VALUES(asset_condition),
                office_id = VALUES(office_id),
                location_label = VALUES(location_label),
                circle = VALUES(circle),
                last_maintenance_date = VALUES(last_maintenance_date),
                next_maintenance_date = VALUES(next_maintenance_date)
            """,
            (
                row["code"],
                row["name"],
                row["category"],
                row["status"] or "Good",
                office_id,
                row["location"],
                row["circle"],
                row["last_pm"],
                row["next_pm"],
                row["code"],
                "Imported from pm_assets.",
            ),
        )


def _sync_registry_assets(cursor: Any) -> None:
    cursor.execute(
        """
        SELECT
            asset_code,
            asset_name,
            asset_type,
            circle,
            location,
            last_pm,
            next_pm,
            status
        FROM asset_registry_manual_entries
        """
    )
    for row in cursor.fetchall():
        office_id = _find_office_id(cursor, row["location"])
        cursor.execute(
            """
            INSERT INTO ams_assets (
                asset_code,
                asset_name,
                category,
                office_id,
                location_label,
                status,
                circle,
                last_maintenance_date,
                next_maintenance_date,
                source_table,
                source_key,
                description
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, 'asset_registry_manual_entries', %s, %s)
            ON DUPLICATE KEY UPDATE
                asset_name = VALUES(asset_name),
                category = VALUES(category),
                office_id = VALUES(office_id),
                location_label = VALUES(location_label),
                status = VALUES(status),
                circle = VALUES(circle),
                last_maintenance_date = VALUES(last_maintenance_date),
                next_maintenance_date = VALUES(next_maintenance_date)
            """,
            (
                row["asset_code"],
                row["asset_name"],
                row["asset_type"],
                office_id,
                row["location"],
                row["status"] or "Active",
                row["circle"],
                row["last_pm"],
                row["next_pm"],
                row["asset_code"],
                "Imported from asset_registry_manual_entries.",
            ),
        )


def _sync_work_orders(cursor: Any) -> None:
    cursor.execute(
        """
        SELECT
            id,
            asset_code,
            description,
            planned_date,
            status,
            created_by
        FROM asset_manual_work_orders
        """
    )
    for row in cursor.fetchall():
        cursor.execute(
            "SELECT id FROM ams_assets WHERE asset_code = %s LIMIT 1",
            (row["asset_code"],),
        )
        asset_row = cursor.fetchone()
        if not asset_row:
            continue

        ticket_no = f"MT-{str(row['planned_date'])[:4]}-{str(row['id']).zfill(3)}"
        cursor.execute(
            """
            INSERT INTO ams_maintenance_tickets (
                ticket_no,
                asset_id,
                problem,
                engineer_name,
                raised_date,
                maintenance_type,
                status,
                remarks,
                source_table,
                source_key
            )
            VALUES (%s, %s, %s, %s, %s, 'Preventive', %s, %s, 'asset_manual_work_orders', %s)
            ON DUPLICATE KEY UPDATE
                problem = VALUES(problem),
                engineer_name = VALUES(engineer_name),
                raised_date = VALUES(raised_date),
                status = VALUES(status),
                remarks = VALUES(remarks)
            """,
            (
                ticket_no,
                asset_row["id"],
                row["description"],
                row["created_by"],
                row["planned_date"],
                row["status"],
                "Synced from asset_manual_work_orders.",
                str(row["id"]),
            ),
        )
