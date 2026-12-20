from typing import Dict, List, Any, Union
from pathlib import Path
from shit.config import ConfigParser, PackageConfig, StackConfig

class Registry:
    def __init__(self, config_dir: Path):
        self.config_dir = config_dir
        self.packages: Dict[str, PackageConfig] = {}
        self.stacks: Dict[str, StackConfig] = {}

    def load(self):
        # Load packages
        packages_dir = self.config_dir / "packages"
        if packages_dir.is_dir():
            for yaml_file in packages_dir.glob("*.yml"):
                for obj in ConfigParser.load_file(str(yaml_file)):
                    if isinstance(obj, PackageConfig):
                        self.packages[obj.name] = obj

        # Load stacks
        stacks_dir = self.config_dir / "stacks"
        if stacks_dir.is_dir():
            for yaml_file in stacks_dir.glob("*.yml"):
                for obj in ConfigParser.load_file(str(yaml_file)):
                    if isinstance(obj, StackConfig):
                        self.stacks[obj.name] = obj
