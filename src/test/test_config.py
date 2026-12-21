import pytest
import yaml
from pathlib import Path
from shit.config import ConfigParser, PackageConfig, StackConfig, TargetConfig, SSHConfig

def test_parse_package():
    data = {
        "shit-package": {
            "name": "test-pkg",
            "sources": {"src": "path/to/src"},
            "files": ["file1.txt"],
            "commands": {"build": "make"}
        }
    }
    config = ConfigParser.parse_package(data)
    assert config.name == "test-pkg"
    assert config.sources == {"src": "path/to/src"}
    assert config.files == ["file1.txt"]
    assert config.commands == {"build": "make"}

def test_parse_package_missing_key():
    data = {"not-shit-package": {"name": "test-pkg"}}
    with pytest.raises(ValueError, match="Missing 'shit-package' key"):
        ConfigParser.parse_package(data)

def test_parse_stack():
    data = {
        "shit-stack": {
            "name": "test-stack",
            "target": {"host": "linux"},
            "packages": [{"id": "pkg1"}],
            "triggers": [{"event": "deploy"}]
        }
    }
    config = ConfigParser.parse_stack(data, Path("."))
    assert config.name == "test-stack"
    assert config.target.host == "linux"
    assert config.packages == [{"id": "pkg1"}]
    assert config.triggers == [{"event": "deploy"}]

def test_parse_stack_ssh():
    data = {
        "shit-stack": {
            "name": "test-stack",
            "target": {
                "host": "myhost",
                "ssh": {
                    "user": "myuser",
                    "key": "~/.ssh/id_rsa"
                }
            },
            "packages": [{"id": "pkg1"}],
            "triggers": [{"event": "deploy"}]
        }
    }
    config = ConfigParser.parse_stack(data, Path("."))
    assert config.name == "test-stack"
    assert config.target.host == "myhost"
    assert config.target.ssh.user == "myuser"
    assert config.target.ssh.key == "~/.ssh/id_rsa"

def test_parse_stack_ssh_no_key():
    data = {
        "shit-stack": {
            "name": "test-stack",
            "target": {
                "host": "myhost",
                "ssh": {
                    "user": "myuser"
                }
            },
            "packages": [{"id": "pkg1"}],
            "triggers": [{"event": "deploy"}]
        }
    }
    config = ConfigParser.parse_stack(data, Path("."))
    assert config.name == "test-stack"
    assert config.target.host == "myhost"
    assert config.target.ssh.user == "myuser"
    assert config.target.ssh.key is None

def test_parse_stack_missing_key():
    data = {"not-shit-stack": {"name": "test-stack"}}
    with pytest.raises(ValueError, match="Missing 'shit-stack' key"):
        ConfigParser.parse_stack(data, Path("."))

def test_load_file(tmp_path):
    yaml_content = """
shit-package:
  name: pkg1
  sources:
    src: path/to/src
---
shit-stack:
  name: stack1
  packages:
    - id: pkg1
"""
    p = tmp_path / "config.yml"
    p.write_text(yaml_content)

    results = ConfigParser.load_file(p)
    assert len(results) == 2
    assert isinstance(results[0], PackageConfig)
    assert results[0].name == "pkg1"
    assert isinstance(results[1], StackConfig)
    assert results[1].name == "stack1"

def test_load_file_empty(tmp_path):
    p = tmp_path / "empty.yml"
    p.write_text("")
    results = ConfigParser.load_file(p)
    assert results == []
