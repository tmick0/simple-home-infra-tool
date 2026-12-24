from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional


@dataclass
class SSHConfig:
    user: str
    key: Optional[str] = None

@dataclass
class TargetConfig:
    host: Optional[str] = None
    ssh: Optional[SSHConfig] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'TargetConfig':
        ssh_data = data.get("ssh")
        ssh_config = None
        if ssh_data:
            ssh_config = SSHConfig(
                user=ssh_data["user"],
                key=ssh_data.get("key")
            )
        return cls(
            host=data.get("host"),
            ssh=ssh_config
        )

@dataclass
class PackageConfig:
    name: str
    sources: Dict[str, str] = field(default_factory=dict)
    files: List[str] = field(default_factory=list)
    commands: Dict[str, str] = field(default_factory=dict)

@dataclass
class StackConfig:
    name: str
    stack_root: Path
    target: TargetConfig = field(default_factory=TargetConfig)
    packages: List[Dict[str, Any]] = field(default_factory=list)
    triggers: List[Dict[str, Any]] = field(default_factory=list)

@dataclass
class ResolvedPackage:
    package: str
    source: str

@dataclass
class ResolvedTarget:
    stack: str
    package: Optional[ResolvedPackage]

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
