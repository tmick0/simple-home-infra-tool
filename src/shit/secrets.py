import yaml
from typing import Dict, List, Any, Optional
from pathlib import Path
from shit.models import SecretEntry, RootKeyConfig, SecretsConfig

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
