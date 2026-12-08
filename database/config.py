"""Settings that a hosting service provides as secrets.

On Streamlit Community Cloud, secrets are entered in the app's Secrets panel. The platform says root-level
secrets are also available as environment variables, but a user report says one went missing, so the app
copies them across itself. A value already set in the environment (or .env) is never overwritten.
"""
import os
from collections.abc import Mapping

SETTING_KEYS = (
    "PIRS_DB_URL", "PIRS_USE_DENSE", "PIRS_EMBED_MODEL", "PIRS_SUCCESS_PCT",
    "PIRS_ADMIN_USER", "PIRS_ADMIN_PASSWORD_HASH",
)


def apply_secrets(secrets: Mapping, environ=None) -> list[str]:
    """Copy known settings from `secrets` into the environment. Returns the names that were set."""
    environ = os.environ if environ is None else environ
    applied = []
    for key in SETTING_KEYS:
        value = secrets.get(key)
        if isinstance(value, (str, int, float, bool)) and str(value).strip() != "" and not environ.get(key):
            environ[key] = str(value)
            applied.append(key)
    return applied
