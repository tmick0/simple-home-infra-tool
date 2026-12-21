import pytest
import yaml
from pathlib import Path
from shit.config import PackageConfig, StackConfig, ResolvedTarget, ResolvedPackage, ConfigParser
from shit.packages import Registry, resolve_stack, StackNotFoundError, AmbiguousTargetError

@pytest.fixture
def registry_setup(tmp_path):
    config_dir = tmp_path / "config"
    config_dir.mkdir()
    packages_dir = config_dir / "packages"
    packages_dir.mkdir()
    stacks_dir = config_dir / "stacks"
    stacks_dir.mkdir()

    # Create a package
    pkg_yaml = tmp_path / "pkg.yml"
    pkg_yaml.write_text("""
shit-package:
  name: my-pkg
  sources:
    src: /tmp/my-pkg-src
""")
    # We need to put this in the packages dir of the registry
    pkg_file = packages_dir / "pkg.yml"
    pkg_file.write_text(pkg_yaml.read_text())

    # Create a stack
    stack_yaml = stacks_dir / "my-stack.yml"
    stack_yaml.write_text("""
shit-stack:
  name: my-stack
  packages:
    - id: my-pkg
""")

    registry = Registry(config_dir)
    registry.load()
    return registry, config_dir

def test_registry_load(registry_setup):
    registry, _ = registry_setup
    assert "my-pkg" in registry.packages
    assert "my-stack" in registry.stacks

def test_resolve_stack_by_name(registry_setup):
    registry, _ = registry_setup
    resolved = resolve_stack(registry, "my-stack")
    assert resolved.stack == "my-stack"
    assert resolved.package is None

def test_resolve_stack_by_path(registry_setup, tmp_path):
    registry, _ = registry_setup
    # Create the source directory
    src_dir = Path("/tmp/my-pkg-src")
    src_dir.mkdir(parents=True, exist_ok=True)

    # Test resolving by path (it's inside the source path)
    resolved = resolve_stack(registry, "/tmp/my-pkg-src/some/file")
    assert resolved.stack == "my-stack"
    assert resolved.package.package == "my-pkg"
    assert resolved.package.source == "src"

def test_resolve_stack_not_found(registry_setup):
    registry, _ = registry_setup
    with pytest.raises(StackNotFoundError):
        resolve_stack(registry, "non-existent")

def test_resolve_stack_ambiguous(registry_setup, tmp_path):
    registry, _ = registry_setup

    # Add another package and stack that also uses /tmp/my-pkg-src (for testing ambiguity)
    # But resolve_stack checks if target_path is in source_path.parents or target_path == source_path.
    # To make it ambiguous, we need two stacks to claim the same target.

    # Let's just add another stack that also includes 'my-pkg'
    # Wait, resolve_stack implementation:
    # if target_path == source_path or source_path in target_path.parents:

    # If we have two stacks that both include my-pkg, and my-pkg's source is /tmp/my-pkg-src,
    # then resolving /tmp/my-pkg-src will find both stacks.

    stacks_dir = registry.config_dir / "stacks"
    ambiguous_stack_yaml = stacks_dir / "ambiguous.yml"
    ambiguous_stack_yaml.write_text("""
shit-stack:
  name: ambiguous
  packages:
    - id: my-pkg
""")
    registry.load() # Reload to get the new stack

    with pytest.raises(AmbiguousTargetError):
        resolve_stack(registry, "/tmp/my-pkg-src")
