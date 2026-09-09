"""One-shot local Compose secret initialization. No credentials are printed."""

from pathlib import Path
import secrets
from cryptography.fernet import Fernet

folder = Path("data")
folder.mkdir(exist_ok=True)
for name, value, mode in [
    ("jwt_secret", secrets.token_urlsafe(48), 0o600),
    ("encryption_key", Fernet.generate_key().decode(), 0o600),
    ("postgres_password", secrets.token_urlsafe(36), 0o644),
]:
    path = folder / name
    try:
        with path.open("x") as stream:
            stream.write(value)
        path.chmod(mode)
    except FileExistsError:
        pass
print("Development secrets initialized.")
