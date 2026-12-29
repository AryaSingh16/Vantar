from __future__ import annotations

# Re-export shared dependencies
from app.database import get_db
from app.config import get_settings
from app.security.rbac import get_current_user

__all__ = ["get_db", "get_settings", "get_current_user"]
