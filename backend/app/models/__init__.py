"""Every model is imported here so init_db() can create all tables."""

# ---- Shared / Lead ----
from app.models.notification import Notification
from app.models.role import Role
from app.models.user import User