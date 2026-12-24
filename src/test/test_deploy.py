from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from shit.models import PackageConfig, SSHConfig, StackConfig, TargetConfig
from shit.deploy import run_command
from shit.packages import Registry
from shit.sync import sync_package
from shit.vault import SecretsManager


def test_run_command_no_ssh():
    stack = StackConfig(
        name="test_stack",
        stack_root=Path("/"),
        target=TargetConfig(host="host1")  # No ssh config
    )
    pkg = PackageConfig(name="pkg1", commands={"build": "make"})

    with pytest.raises(ValueError, match="SSH target required to execute remote commands."):
        run_command(stack, pkg, "build", secrets_manager=SecretsManager(None))

def test_run_command_no_host():
    stack = StackConfig(
        name="test_stack",
        stack_root=Path("/"),
        target=TargetConfig(host=None, ssh=SSHConfig(user="user"))
    )
    pkg = PackageConfig(name="pkg1", commands={"build": "make"})

    with pytest.raises(ValueError, match="SSH target requires a host."):
        run_command(stack, pkg, "build", secrets_manager=SecretsManager(None))

@patch("subprocess.Popen")
def test_run_command_success(mock_popen):
    # Setup mock
    mock_proc = MagicMock()
    mock_proc.stdout = ["Output line 1\nOutput line 2\n"]
    mock_proc.returncode = 0
    mock_proc.wait.return_value = 0
    mock_popen.return_value = mock_proc

    stack = StackConfig(
        name="test_stack",
        stack_root=Path("/"),
        target=TargetConfig(
            host="host1",
            ssh=SSHConfig(user="user", key="/path/to/key")
        ),
        packages=[{"id": "pkg1", "root": "/app/path"}]
    )
    pkg = PackageConfig(name="pkg1", commands={"build": "make"})

    run_command(stack, pkg, "build", secrets_manager=SecretsManager(None))

    # Verify Popen arguments
    args, kwargs = mock_popen.call_args
    cmd = args[0]

    # Check SSH parts
    assert "ssh" in cmd
    assert "-i" in cmd
    assert "/path/to/key" in cmd
    assert "user@host1" in cmd

    # Check command execution
    assert "bash -c 'cd /app/path && make'" in cmd
    assert "bash -c" in cmd[-1]

@patch("subprocess.Popen")
def test_run_command_output_logging(mock_popen):
    # Setup mock with stdout lines
    mock_proc = MagicMock()
    mock_proc.stdout = ["Line 1\n", "Line 2\n"]
    mock_proc.returncode = 0
    mock_proc.wait.return_value = 0
    mock_popen.return_value = mock_proc

    stack = StackConfig(
        name="test_stack",
        stack_root=Path("/"),
        target=TargetConfig(
            host="host1",
            ssh=SSHConfig(user="user")
        ),
        packages=[{"id": "pkg1", "root": "/app/path"}]
    )
    pkg = PackageConfig(name="pkg1", commands={"build": "make"})

    # We don't need to check logs specifically, but we want to ensure it doesn't crash
    # while iterating over stdout.
    run_command(stack, pkg, "build", secrets_manager=SecretsManager(None))

    assert mock_proc.wait.called

def test_run_command_secret_interpolation():
    # Setup SecretsManager mock
    # We need a real SecretsManager because we want to test the interpolation logic
    # but we can mock the get_secret method or the config.
    manager = SecretsManager(None)
    manager.config = MagicMock()
    manager.root_key = b"dummy"

    # Mock get_secret to return a specific value
    def mock_get_secret(name):
        if name == "my_secret":
            return "secret_value"
        raise ValueError(f"Secret '{name}' not found")
    manager.get_secret = mock_get_secret

    stack = StackConfig(
        name="test_stack",
        stack_root=Path("/"),
        target=TargetConfig(
            host="host1",
            ssh=SSHConfig(user="user", key="/path/to/key")
        ),
        packages=[{"id": "pkg1", "root": "/app/path"}]
    )
    # Command with interpolation
    pkg = PackageConfig(name="pkg1", commands={"build": "echo {{secret:my_secret}}"})

    @patch("subprocess.Popen")
    def run_with_mock(mock_popen_inner):
        mock_proc = MagicMock()
        mock_proc.stdout = ["Output\n"]
        mock_proc.returncode = 0
        mock_proc.wait.return_value = 0
        mock_popen_inner.return_value = mock_proc

        run_command(stack, pkg, "build", secrets_manager=manager)

        args, kwargs = mock_popen_inner.call_args
        cmd = args[0]
        # Verify that the secret was interpolated in the command string
        assert any("echo secret_value" in s for s in cmd)
        assert "{{secret:my_secret}}" not in cmd

    run_with_mock()

@patch("subprocess.Popen")
@patch("subprocess.run")
def test_sync_package_success(mock_run, mock_popen, tmp_path):
    # Setup mock for Popen (used by shell_command for mkdir)
    mock_proc = MagicMock()
    mock_proc.stdout = []
    mock_proc.returncode = 0
    mock_proc.wait.return_value = 0
    mock_popen.return_value = mock_proc

    # Setup mock for run (used by scp)
    mock_run.return_value = MagicMock(returncode=0)

    # Create a real temporary source directory
    src_dir = tmp_path / "repo"
    src_dir.mkdir()
    (src_dir / "config.yaml").write_text("content")
    (src_dir / "data").mkdir()
    (src_dir / "data" / "info.json").write_text('{"key": "value"}')

    registry = MagicMock(spec=Registry)
    registry.packages = {
        "pkg1": PackageConfig(
            name="pkg1",
            sources={"local": str(src_dir)},
            files=["config.yaml", "data/*.json"]
        )
    }

    stack = StackConfig(
        name="test_stack",
        stack_root=Path("/"),
        target=TargetConfig(
            host="host1",
            ssh=SSHConfig(user="user", key="/path/to/key")
        ),
        packages=[{"id": "pkg1", "root": "/remote/path"}]
    )

    sync_package(registry, stack, "pkg1")

    # Verify mkdir (via Popen)
    # Verify scp (via run)
    # mkdir uses shell_command which uses Popen
    # scp uses subprocess.run
    
    # Check that mkdir was called via Popen
    popen_calls = [call for call in mock_popen.call_args_list if "mkdir" in str(call.args[0])]
    assert len(popen_calls) > 0
    
    # Check that scp was called via run
    assert mock_run.call_count >= 2 # 2 for files
    
    # Verify scp arguments (check at least one)
    last_call = mock_run.call_args_list[-1][0][0]
    assert "scp" in last_call
    assert "user@host1:/remote/path/data/info.json" in last_call or "/remote/path/data/" in str(last_call)

@patch("subprocess.run")
def test_sync_package_missing_source(mock_run):
    registry = MagicMock(spec=Registry)
    registry.packages = {
        "pkg1": PackageConfig(
            name="pkg1",
            sources={}, # Missing local source
            files=["config.yaml"]
        )
    }

    stack = StackConfig(
        name="test_stack",
        stack_root=Path("/"),
        target=TargetConfig(host="host1", ssh=SSHConfig(user="user")),
        packages=[{"id": "pkg1", "root": "/remote/path"}]
    )

    with pytest.raises(ValueError, match=r"No source path defined"):
        sync_package(registry, stack, "pkg1")

@patch("subprocess.run")
def test_sync_package_no_ssh(mock_run):
    registry = MagicMock(spec=Registry)
    registry.packages = {
        "pkg1": PackageConfig(
            name="pkg1",
            sources={"local": "/home/user/repo"},
            files=["config.yaml"]
        )
    }

    stack = StackConfig(
        name="test_stack",
        stack_root=Path("/"),
        target=TargetConfig(host="host1", ssh=None), # No ssh config
        packages=[{"id": "pkg1", "root": "/remote/path"}]
    )

    with pytest.raises(ValueError, match=r"SSH target \(host and ssh config\) is required"):
        sync_package(registry, stack, "pkg1")
