ACTION_NAMES = (
    "view_dashboard",
    "view_measurements",
    "send_led_command",
    "view_audit_log",
    "configure_system",
    "manage_users",
)

ROLES = {
    "teacher": (
        "view_dashboard",
        "view_measurements",
        "send_led_command",
    ),
    "quality": (
        "view_dashboard",
        "view_measurements",
        "send_led_command",
        "view_audit_log",
    ),
    "admin": ACTION_NAMES,
}


def has_permission(role, action):
    return action in ROLES.get(role, ())
