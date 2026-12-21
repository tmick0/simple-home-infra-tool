import os
import re
from pathlib import Path
from typing import List
from cryptography.fernet import Fernet

from shit.secrets import SecretsConfig, SecretEntry, RootKeyConfig

class SecretsManager:
    def __init__(self, config_path: Path):
        self.config_path = config_path
        self.config: SecretsConfig = None
        self.root_key: bytes = None

    def load(self, config: SecretsConfig, root_key: bytes):
        self.config = config
        self.root_key = root_key

    def get_secret(self, name: str) -> str:
        if not self.config:
            raise ValueError("Secrets manager not loaded")
        for entry in self.config.secrets:
            if entry.name == name:
                f = Fernet(self.root_key)
                return f.decrypt(entry.ciphertext.encode()).decode()
        raise ValueError(f"Secret '{name}' not found")

    def interpolate(self, text: str) -> str:
        def replace_match(match):
            secret_name = match.group(1)
            return self.get_secret(secret_name)
        return re.sub(r"\{\{secret:([a-zA-Z0-9_-]+)\}\}", replace_match, text)

    def create_secret(self, name: str, value: str):
        if not self.config:
            raise ValueError("Secrets manager not loaded")
        if any(s.name == name for s in self.config.secrets):
            raise ValueError(f"Secret '{name}' already exists. Use 'update' instead.")

        f = Fernet(self.root_key)
        ciphertext = f.encrypt(value.encode()).decode()

        new_entry = SecretEntry(name=name, ciphertext=ciphertext)
        self.config.secrets.append(new_entry)

    def update_secret(self, name: str, value: str):
        if not self.config:
            raise ValueError("Secrets manager not loaded")
        for entry in self.config.secrets:
            if entry.name == name:
                f = Fernet(self.root_key)
                entry.ciphertext = f.encrypt(value.encode()).decode()
                return
        raise ValueError(f"Secret '{name}' not found")

class SecretsVault:
    @staticmethod
    def generate_host_secret() -> bytes:
        return Fernet.generate_key()

    @staticmethod
    def generate_root_key() -> bytes:
        return Fernet.generate_key()

    @staticmethod
    def encrypt_root_key(root_key: bytes, host_secret: bytes) -> str:
        f = Fernet(host_secret)
        return f.encrypt(root_key).decode()

    @staticmethod
    def decrypt_root_key(ciphertext: str, host_secret: bytes) -> bytes:
        f = Fernet(host_secret)
        return f.decrypt(ciphertext.encode())
