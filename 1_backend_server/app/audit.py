"""Admin activity record: every admin action that changes money, deliveries or ratings is logged."""
from datetime import datetime, timezone


def log_admin_action(db, admin: dict, action: str, target_type: str, target_id, detail: str | None = None) -> None:
    db.admin_activity.insert_one(
        {
            "admin_id": admin["_id"],
            "admin_name": admin["full_name"],
            "action": action,
            "target_type": target_type,
            "target_id": target_id,
            "detail": detail,
            "created_at": datetime.now(timezone.utc),
        }
    )
