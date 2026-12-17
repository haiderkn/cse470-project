import enum


class Role(str, enum.Enum):
    """User roles. USER is a pet owner (the default account type)."""

    USER = "USER"
    VET = "VET"
    GROOMER = "GROOMER"
    SHOP_OWNER = "SHOP_OWNER"
    SHELTER = "SHELTER"
    ADMIN = "ADMIN"


# Roles a person may pick when registering (ADMIN is created by the system).
SELF_REGISTER_ROLES = {Role.USER, Role.VET, Role.GROOMER, Role.SHOP_OWNER, Role.SHELTER}
PROVIDER_ROLES = {Role.VET, Role.GROOMER}
