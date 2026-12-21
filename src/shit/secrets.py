import yaml
from dataclasses import dataclass, field
from typing import Dict, List, Any, Optional
from pathlib import Path

@dataclass
class SecretEntry:
    name: str
    ciphertext: str

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'SecretEntry':
        return cls(
            name=data["name"],
            ciphertext=data["ciphertext"]
        )

@dataclass
class RootKeyConfig:
    host_secret_path: str
    ciphertext: str

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'RootKeyConfig':
        return cls(
            host_secret_path=data["host_secret_path"],
            ciphertext=data["ciphertext"]
        )

@dataclass
class SecretsConfig:
    root: RootKeyConfig
    secrets: List[SecretEntry] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'SecretsConfig':
        shit_secrets = data.get("shit-secrets", {})
        if not shit_secrets:
            raise ValueError("Missing 'shit-secrets' key")

        root_data = shit_secrets.get("root")
        if not root_data:
            raise ValueError("Missing 'root' key in 'shit-secrets'")

        root = RootKeyConfig.from_dict(root_data)

        secrets = []
        for s in shit_secrets.get("secrets", []):
            secrets.append(SecretEntry.from_dict(s))

        return cls(root=root, secrets=secrets)

class SecretsConfigParser:
    @staticmethod
    def load_file(file_path: str) -> SecretsConfig:
        with open(file_path, 'r') as f:
            data = yaml.safe_load(f)
        if not data:
            raise ValueError(f"Secrets file {file_path} is empty")
        return SecretsConfig.from_dict(data)

    @staticmethod
    def save_file(file_path: str, config: SecretsConfig):
        data = {
            "shit-secrets": {
                "root": {
                    "host_secret_path": config.root.host_secret_path,
                    "ciphertext": config.root.ciphertext
                },
                "secrets": [
                    {"name": s.name, "ciphertext": s.ciphertext}
                    for s in config.secrets
                ]
            }
        }
        with open(file_path, 'w') as f:
            yaml.dump(data, f, sort_keys=False)
