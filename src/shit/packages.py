import logging
from pathlib import Path
from typing import Dict, List, Optional

from shit.config import ConfigParser
from shit.models import (
    PackageConfig,
    ResolvedPackage,
    ResolvedTarget,
    StackConfig,
)


class StackNotFoundError(Exception):
    """Raised when no stack is found for a given target."""
    pass

class AmbiguousTargetError(Exception):
    """Raised when multiple stacks are found for a given target."""
    pass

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
                for obj in ConfigParser.load_file(yaml_file):
                    if isinstance(obj, PackageConfig):
                        self.packages[obj.name] = obj

        # Load stacks
        stacks_dir = self.config_dir / "stacks"
        if stacks_dir.is_dir():
            for yaml_file in stacks_dir.glob("*.yml"):
                for obj in ConfigParser.load_file(yaml_file):
                    if isinstance(obj, StackConfig):
                        self.stacks[obj.name] = obj

def resolve_stack(registry: Registry, target: Optional[str]) -> ResolvedTarget:
    """
    Resolves a target string to a single StackConfig.

    The target can be:
    1. A name of a stack in the registry.
    2. A path to a directory/file that matches a package source in a stack.

    Resolution follows these steps:
    1. Check if the target matches a stack named in the registry.
    2. Check if the target is a path matching a package source in some stack.
    3. Validate that exactly one unique stack is found.
    """
    target_str = target if target is not None else "."
    try:
        target_path = Path(target_str).resolve()
    except Exception as e:
        # If it's not a valid path, it might just be a name.
        # But we'll try to resolve it as a path first.
        target_path = Path(target_str)

    candidates: List[ResolvedTarget] = []

    # Name-based resolution
    if target_str in registry.stacks:
        candidates.append(ResolvedTarget(target_str, None))

    # Path-based: Does it match a package source in any stack?
    # We look for a stack that references a package which has a source matching target_path.
    for stack_name, stack in registry.stacks.items():
        for pkg_ref in stack.packages:
            pkg_id = pkg_ref.get("id")
            if not pkg_id:
                continue

            package = registry.packages.get(pkg_id)
            if not package:
                continue

            # Check all sources defined in the package
            for source_name, source_path_str in package.sources.items():
                try:
                    source_path = Path(source_path_str).resolve()
                    # If the target path is the source path, or the target is inside the source path
                    if target_path == source_path or source_path in target_path.parents:
                        candidates.append(ResolvedTarget(stack_name, ResolvedPackage(pkg_id, source_name)))
                        break
                except Exception as e:
                    logging.debug(f"Error resolving source {source_path_str} for package {pkg_id}: {e}")

    # 4. Validation
    if not candidates:
        raise StackNotFoundError(f"No stack found for target: '{target_str}'")

    if len(candidates) > 1:
        candidate_names = ", ".join(sorted(c.stack for c in candidates))
        raise AmbiguousTargetError(f"Multiple candidates found for target '{target_str}': {candidate_names}")

    return candidates[0]
