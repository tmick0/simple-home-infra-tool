import logging
import shutil
import glob
import subprocess
from pathlib import Path
from typing import Optional
from shit.config import StackConfig, PackageConfig
from shit.packages import Registry
from shit.vault import SecretsManager
import tempfile

def sync_package(registry: Registry, stack: StackConfig, package_id: str, secrets_manager: Optional[SecretsManager] = None) -> None:
    """
    Syncs files for a package from its source to the stack's destination root via SSH.
    """
    # 1. Find the package in the registry
    package = registry.packages.get(package_id)
    if not package:
        raise ValueError(f"Package '{package_id}' not found in registry")

    # 2. Find the package reference in the stack
    pkg_ref = next((p for p in stack.packages if p.get("id") == package_id), None)
    if not pkg_ref:
        raise ValueError(f"Package '{package_id}' not found in stack '{stack.name}'")

    # 3. Identify source and destination
    source_path_str = package.sources.get("local")
    if not source_path_str:
        source_path_str = next(iter(package.sources.values()), None)

    if not source_path_str:
        raise ValueError(f"No source path defined for package '{package_id}'")

    dest_root_str = pkg_ref.get("root")
    if not dest_root_str:
        raise ValueError(f"No destination root defined for package '{package_id}' in stack '{stack.name}'")

    source_root = Path(source_path_str).expanduser().resolve()
    dest_root = Path(dest_root_str).expanduser().resolve()

    ssh_config = stack.target.ssh
    host = stack.target.host
    if not ssh_config or not host:
        raise ValueError("SSH target (host and ssh config) is required for remote sync.")

    logging.info(f"Syncing package '{package_id}' from {source_root} to {dest_root} on {host}")

    # 4. Ensure destination root exists on remote
    # Construct ssh command to mkdir -p
    ssh_cmd = ["ssh"]
    if ssh_config.key:
        ssh_cmd.extend(["-i", ssh_config.key])
    ssh_cmd.append(f"{ssh_config.user}@{host}")
    ssh_cmd.extend(["mkdir", "-p", str(dest_root)])

    try:
        subprocess.run(ssh_cmd, check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as e:
        logging.error(f"Failed to create remote directory {dest_root}: {e.stderr}")
        raise

    # 5. Sync files
    for file_pattern in package.files:
        # Expand globs relative to the source root
        if Path(file_pattern).is_absolute():
            files = glob.glob(file_pattern)
        else:
            files = glob.glob(str(source_root / file_pattern))

        if not files:
            logging.warning(f"No files matched pattern: {file_pattern} (source: {source_root})")
            continue

        for file_path_str in files:
            file_path = Path(file_path_str)
            if not file_path.is_file():
                logging.warning(f"Matched path is not a file: {file_path}")
                continue

            # Determine relative path from source root
            relative_path = file_path.relative_to(source_root)
            dest_path = dest_root / relative_path

            # Construct scp command
            # scp -i <key> <local_path> <user>@<host>:<remote_path>
            scp_cmd = ["scp"]
            if ssh_config.key:
                scp_cmd.extend(["-i", ssh_config.key])
            scp_cmd.append(str(file_path))
            scp_cmd.append(f"{ssh_config.user}@{host}:{dest_path}")

            logging.info(f"Copying {file_path} -> {dest_path}")
            try:
                subprocess.run(scp_cmd, check=True, capture_output=True, text=True)
            except subprocess.CalledProcessError as e:
                logging.error(f"Failed to copy {file_path} to {dest_path}: {e.stderr}")
                raise


def sync_stack_configs(registry: Registry, stack: StackConfig, secrets_manager: SecretsManager) -> None:
    """
    Syncs configuration files specified in the stack into the target host's deploy root.
    """
    ssh_config = stack.target.ssh
    host = stack.target.host
    if not ssh_config or not host:
        raise ValueError("SSH target (host and ssh config) is required for stack config sync.")

    for pkg in stack.packages:
        for config_def in pkg.get('config', []):
            rel_src = config_def.get('src')
            rel_dst = config_def.get('dst', rel_src)

            source_path = (stack.stack_root / rel_src).expanduser().resolve()
            deploy_root = Path(pkg["root"])

            if not source_path.exists():
                logging.warning(f"Config file {source_path} does not exist, skipping.")
                continue

            dest_path = deploy_root / rel_dst

            logging.info(f"Syncing stack config {source_path} -> {dest_path}")

            content = source_path.read_text()
            content = secrets_manager.interpolate(content)

            with tempfile.NamedTemporaryFile("w+", encoding="utf-8") as f:
                f.write(content)

                scp_cmd = ["scp"]
                if ssh_config.key:
                    scp_cmd.extend(["-i", ssh_config.key])
                scp_cmd.append(str(f.name))
                scp_cmd.append(f"{ssh_config.user}@{host}:{dest_path}")

                try:
                    subprocess.run(scp_cmd, check=True, capture_output=True, text=True)
                except subprocess.CalledProcessError as e:
                    logging.error(f"Failed to copy stack config {source_path} to {dest_path}: {e.stderr}")
                    raise
