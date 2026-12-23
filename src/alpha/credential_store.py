from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import keyring

SERVICE_NAME = "ALPHA-MT5"


class CredentialStore:
    """Store profile metadata without secrets; passwords live in OS credential vault."""

    def __init__(self, directory: Path | None = None) -> None:
        self.directory = directory or Path.home() / ".alpha"
        self.directory.mkdir(parents=True, exist_ok=True)
        self.metadata_path = self.directory / "accounts.json"

    def profiles(self) -> list[dict[str, Any]]:
        if not self.metadata_path.exists():
            return []
        return json.loads(self.metadata_path.read_text(encoding="utf-8"))

    def save_profile(self, profile: dict[str, Any], password: str) -> None:
        if not password:
            raise ValueError("Password cannot be empty.")
        profiles = [p for p in self.profiles() if p["profile_id"] != profile["profile_id"]]
        profiles.append(profile)
        self.metadata_path.write_text(json.dumps(profiles, indent=2), encoding="utf-8")
        keyring.set_password(SERVICE_NAME, profile["profile_id"], password)

    def get_password(self, profile_id: str) -> str | None:
        return keyring.get_password(SERVICE_NAME, profile_id)

    def delete_profile(self, profile_id: str) -> None:
        profiles = [p for p in self.profiles() if p["profile_id"] != profile_id]
        self.metadata_path.write_text(json.dumps(profiles, indent=2), encoding="utf-8")
        try:
            keyring.delete_password(SERVICE_NAME, profile_id)
        except keyring.errors.PasswordDeleteError:
            pass
