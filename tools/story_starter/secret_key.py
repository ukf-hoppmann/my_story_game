"""The key that encrypts the image accounts entered in the settings."""

from __future__ import annotations

import base64
from pathlib import Path
import secrets
import tomllib

SECRETS_FILE = Path("Backend") / "configs" / "scene_image.secrets.toml"

_TABLE = """# Encrypts the accounts entered in the settings. Keep it: without it they
# have to be entered again.
[encryption]
key = "{key}"
"""


def ensure_secret_key(repository_root: Path) -> None:
    """Write a new key into the secrets file unless it has an ``[encryption]`` table."""

    path = repository_root / SECRETS_FILE
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    try:
        document = tomllib.loads(text)
    except tomllib.TOMLDecodeError:
        print(f"Kein Schlüssel angelegt: {path} ist kein gültiges TOML.")
        return
    if "encryption" in document:
        return
    # A Fernet key: 32 random bytes, URL-safe Base64.
    key = base64.urlsafe_b64encode(secrets.token_bytes(32)).decode()
    with path.open("a", encoding="utf-8") as file:
        file.write(("\n\n" if text else "") + _TABLE.format(key=key))
    print(f"Schlüssel für Modal-Konten angelegt in {path}.")
