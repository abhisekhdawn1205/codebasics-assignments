from enum import StrEnum


class Role(StrEnum):
    DOCTOR = "doctor"
    NURSE = "nurse"
    BILLING = "billing_executive"
    TECHNICIAN = "technician"
    ADMIN = "admin"


ROLE_COLLECTIONS: dict[Role, list[str]] = {
    Role.DOCTOR: ["clinical", "nursing", "general"],
    Role.NURSE: ["nursing", "general"],
    Role.BILLING: ["billing", "general"],
    Role.TECHNICIAN: ["equipment", "general"],
    Role.ADMIN: ["general", "clinical", "nursing", "billing", "equipment"],
}
ANALYTICS_ROLES = {Role.BILLING, Role.ADMIN}

# Passwords are deliberately demo-only; production authentication belongs in an IdP.
DEMO_USERS = {
    "dr.mehta": ("doctor", Role.DOCTOR),
    "nurse.priya": ("nurse", Role.NURSE),
    "billing.ravi": ("billing", Role.BILLING),
    "tech.anand": ("technician", Role.TECHNICIAN),
    "admin.sys": ("admin", Role.ADMIN),
}


def accessible_collections(role: Role) -> list[str]:
    return ROLE_COLLECTIONS[role]

