import pytest
import subprocess
from unittest.mock import MagicMock, patch
from shit.config import PackageConfig, StackConfig, TargetConfig, SSHConfig
from shit.deploy import run_command

def test_run_command_no_ssh():
    stack = StackConfig(
        name="test_stack",
        target=TargetConfig(host="host1")  # No ssh config
    )
    pkg = PackageConfig(name="pkg1", commands={"build": "make"})

    with pytest.raises(ValueError, match="SSH target required to execute remote commands."):
        run_command(stack, pkg, "build")

def test_run_command_no_host():
    stack = StackConfig(
        name="test_stack",
        target=TargetConfig(host=None, ssh=SSHConfig(user="user"))
    )
    pkg = PackageConfig(name="pkg1", commands={"build": "make"})

    with pytest.raises(ValueError, match="SSH target requires a host."):
        run_command(stack, pkg, "build")

@patch("subprocess.Popen")
def test_run_command_success(mock_popen):
    # Setup mock
    mock_proc = MagicMock()
    mock_proc.stdout = [b"Output line 1\nOutput line 2\n"]
    mock_proc.returncode = 0
    mock_proc.wait.return_value = 0
    mock_popen.return_value = mock_proc

    stack = StackConfig(
        name="test_stack",
        target=TargetConfig(
            host="host1",
            ssh=SSHConfig(user="user", key="/path/to/key")
        ),
        packages=[{"id": "pkg1", "root": "/app/path"}]
    )
    pkg = PackageConfig(name="pkg1", commands={"build": "make"})

    run_command(stack, pkg, "build")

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
    mock_proc.stdout = [b"Line 1\n", b"Line 2\n"]
    mock_proc.returncode = 0
    mock_proc.wait.return_value = 0
    mock_popen.return_value = mock_proc

    stack = StackConfig(
        name="test_stack",
        target=TargetConfig(
            host="host1",
            ssh=SSHConfig(user="user")
        ),
        packages=[{"id": "pkg1", "root": "/app/path"}]
    )
    pkg = PackageConfig(name="pkg1", commands={"build": "make"})

    # We don't need to check logs specifically, but we want to ensure it doesn't crash
    # while iterating over stdout.
    run_command(stack, pkg, "build")

    assert mock_proc.wait.called
