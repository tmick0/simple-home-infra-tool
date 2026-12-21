import yaml
from dataclasses import dataclass, field
from typing import Dict, List, Any, Optional
from pathlib import Path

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

class ConfigParser:
    @staticmethod
    def parse_package(data: Dict[str, Any]) -> PackageConfig:
        if "shit-package" not in data:
            raise ValueError("Missing 'shit-package' key")

        pkg_data = data["shit-package"]
        return PackageConfig(
            name=pkg_data["name"],
            sources=pkg_data.get("sources", {}),
            files=pkg_data.get("files", []),
            commands=pkg_data.get("commands", {})
        )

    @staticmethod
    def parse_stack(data: Dict[str, Any], location: Path) -> StackConfig:
        if "shit-stack" not in data:
            raise ValueError("Missing 'shit-stack' key")

        stack_data = data["shit-stack"]
        return StackConfig(
            name=stack_data["name"],
            target=TargetConfig.from_dict(stack_data.get("target", {})),
            packages=stack_data.get("packages", []),
            triggers=stack_data.get("triggers", []),
            stack_root=location,
        )

    @classmethod
    def load_file(cls, file_path: Path) -> List[Any]:
        with open(file_path, 'r') as f:
            # Use load_all to handle multiple documents in one file
            docs = list(yaml.safe_load_all(f))

        results = []
        for doc in docs:
            if not doc:
                continue
            if "shit-package" in doc:
                results.append(cls.parse_package(doc))
            elif "shit-stack" in doc:
                results.append(cls.parse_stack(doc, file_path.parent))
        return results
