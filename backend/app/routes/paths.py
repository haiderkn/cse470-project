"""The route catalog: every URL path of the API in one place.

Each member's paths are grouped under their name so changes stay in one block.
"""

API_PREFIX = "/api"

# =====================================================================
# Shared / Lead
# =====================================================================
# ---- Authentication (base: /api/auth) ----
AUTH = "/auth"
REGISTER = "/register"  # POST /api/auth/register
LOGIN = "/login"        # POST /api/auth/login

<<<<<<< HEAD
# ---- Notifications (base: /api/notifications) ----
NOTIFICATIONS = "/notifications"
NOTIFICATIONS_UNREAD = "/unread-count"
NOTIFICATIONS_READ_ALL = "/read-all"
NOTIFICATION_READ = "/{notification_id}/read"

# ---- Uploaded files are served at /api/uploads/<folder>/<file> (see main.py) ----
UPLOADS = "/uploads"
=======
# ---- Tasks (base: /api/tasks) ----
TASKS = "/tasks"
TASK_BY_ID = "/{task_id}"  # GET/PUT/DELETE /api/tasks/{task_id}

# ---- Owner Profile (base: /api/owner) ----
OWNER = "/owner"
OWNER_PROFILE = "/profile"  # GET/PUT /api/owner/profile

# ---- Pets (base: /api/pets) ----
PETS = "/pets"
PET_BY_ID = "/{pet_id}"  # GET/PUT/DELETE /api/pets/{pet_id}
>>>>>>> origin/main
