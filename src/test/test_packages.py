import pytest
from pathlib import Path
from unittest.mock import MagicMock, patch
from shit.config import PackageConfig, StackConfig, ResolvedTarget, ResolvedPackage, ConfigParser
from shit.packages import Registry, resolve_stack, StackNotFoundError, AmbiguousTargetError

def test_registry_load_packages(tmp_path):
    # Setup mock directory structure
    packages_dir = tmp_path / "packages"
    packages_dir.mkdir()

    pkg_file = packages_dir / "pkg1.yml"
    pkg_file.write_text("""
shit-package:
  name: pkg1
  sources:
    src: /tmp/src
  files: [f1]
  commands:
    build: make
""")

    # Mock ConfigParser.load_file to avoid actual file reading if necessary,
    # but here we want to test the actual loading logic.
    # Since load_file is already tested, we test Registry.load.

    registry = Registry(tmp_path)
    registry.load()

    assert "pkg1" in registry.packages
    assert registry.packages["pkg1"].name == "pkg1"

def test_registry_load_stacks(tmp_path):
    stacks_dir = tmp_path / "stacks"
    stacks_dir.mkdir()

    stack_file = stacks_dir / "stack1.yml"
    stack_file.write_text("""
shit-stack:
  name: stack1
  target:
    host: host1
  packages:
    - id: pkg1
""")

    registry = Registry(tmp_path)
    registry.load()

    assert "stack1" in registry.stacks
    assert registry.stacks["stack1"].name == "stack1"

def test_resolve_stack_name_only():
    registry = MagicMock(spec=Registry)
    registry.stacks = {
        "stack1": MagicMock(spec=StackConfig, packages=[])
    }

    resolved = resolve_stack(registry, "stack1")
    assert resolved.stack == "stack1"
    assert resolved.package is None

def test_resolve_stack_path_success(tmp_path):
    # Create a real path to resolve
    src_path = tmp_path / "src"
    src_path.mkdir()

    registry = MagicMock(spec=Registry)

    # Mock package config
    pkg_id = "pkg1"
    pkg_config = MagicMock(spec=PackageConfig)
    pkg_config.name = "pkg1"
    pkg_config.sources = {"src": str(src_path)}

    registry.packages = {pkg_id: pkg_config}
    registry.stacks = {
        "stack1": MagicMock(spec=StackConfig, packages=[])
    }
    # Mock the stack's package list
    registry.stacks["stack1"].packages = [{"id": pkg_id}]

    # Resolve a path inside the source
    target_path = src_path / "subdir" / "file.txt"

    resolved = resolve_stack(registry, str(target_path))
    assert resolved.stack == "stack1"
    assert resolved.package.package == pkg_id
    assert resolved.package.source == "src"

def test_resolve_stack_not_found():
    registry = MagicMock(spec=Registry)
    registry.stacks = {}
    registry.packages = {}

    with pytest.raises(StackNotFoundError):
        resolve_stack(registry, "nonexistent")

def test_resolve_stack_ambiguous():
    registry = MagicMock(spec=Registry)

    # Mock two stacks that match the same path
    pkg_id = "pkg1"
    pkg_config = MagicMock(spec=PackageConfig)
    pkg_config.name = "pkg1"
    pkg_config.sources = {"src": "/tmp/shared_src"}

    registry.packages = {pkg_id: pkg_config}
    registry.stacks = {
        "stack1": MagicMock(spec=StackConfig),
        "stack2": MagicMock(spec=StackConfig)
    }
    registry.stacks["stack1"].packages = [{"id": pkg_id}]
    registry.stacks["stack2"].packages = [{"id": pkg_id}]

    # Target path that matches both
    target_path = Path("/tmp/shared_src")

    with pytest.raises(AmbiguousTargetError):
        resolve_stack(registry, str(target_path))
