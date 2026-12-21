import subprocess
import logging
import shlex
from typing import Optional
from shit.config import StackConfig, PackageConfig
from shit.sync import sync_package
from shit.vault import SecretsManager
from shit.packages import Registry

def run_command(stack: StackConfig, package: PackageConfig, command_name: str, secrets_manager: Optional[SecretsManager] = None) -> str:
    """
    Runs one package command on the stack's target via SSH.
    """

    if not stack.target.ssh:
        raise ValueError("SSH target required to execute remote commands.")
    ssh_config = stack.target.ssh
    host = stack.target.host
    if not host:
        raise ValueError("SSH target requires a host.")

    ssh_cmd = ["ssh"]
    if ssh_config.key:
        ssh_cmd.extend(["-i", ssh_config.key])
    ssh_cmd.append(f"{ssh_config.user}@{host}")

    package_name = package.name
    package_config = [p['root'] for p in stack.packages if p['id'] == package_name][0]
    package_command = package.commands[command_name]

    if secrets_manager:
        package_command = secrets_manager.interpolate(package_command)

    command = "cd " + package_config + " && " + package_command
    command = "bash -c " + shlex.quote(command)

    full_cmd = ssh_cmd + [command]
    logging.info(f"Running command via SSH: {' '.join(full_cmd)}")

    try:
        proc = subprocess.Popen(full_cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        for line in proc.stdout:
            for l in line.decode('utf8').split("\n"):
                logging.info(f"[{host}] {l}")
        proc.wait()
        return proc.returncode
    except subprocess.CalledProcessError as e:
        logging.error(f"Command failed: {e.stderr}")
        raise

def sync_packages(registry: Registry, stack: StackConfig) -> None:
    """
    Syncs all packages for a stack to their destination roots.
    """
    for pkg_ref in stack.packages:
        package_id = pkg_ref.get("id")
        if package_id:
            sync_package(registry, stack, package_id)
