import argparse
import logging
import sys
from pathlib import Path
from typing import Optional

from shit.secrets import SecretsConfigParser, SecretsConfig, RootKeyConfig
from shit.vault import SecretsManager, SecretsVault, Fernet

def setup_secrets_manager(config_dir: Path):
    secrets_file = config_dir / "secrets.yml"

    if not secrets_file.exists():
        return None, None

    # Load existing
    try:
        config = SecretsConfigParser.load_file(str(secrets_file))

        host_secret_path = Path(config.root.host_secret_path).expanduser()
        if not host_secret_path.exists():
            logging.error(f"Host secret not found at {host_secret_path}. Did you run 'secret setup'?")
            sys.exit(1)

        with open(host_secret_path, "rb") as f:
            host_secret = f.read()

        root_key = SecretsVault.decrypt_root_key(config.root.ciphertext, host_secret)

        manager = SecretsManager(secrets_file)
        manager.load(config, root_key)
        return manager, config
    except Exception as e:
        logging.error(f"Failed to load secrets: {e}")
        sys.exit(1)

def handle_secret_setup(config_dir: Path, args: argparse.Namespace):
    secrets_file = config_dir / "secrets.yml"

    if secrets_file.exists():
        logging.error(f"Secrets file {secrets_file} already exists.")
        sys.exit(1)

    # 1. Determine host secret path
    if args.host_secret:
        host_secret_path = Path(args.host_secret).expanduser()
    else:
        host_secret_path = config_dir / ".vault-secret"

    if host_secret_path.exists():
        logging.error(f"Host secret file {host_secret_path} already exists.")
        sys.exit(1)

    # 2. Generate host secret
    host_secret = SecretsVault.generate_host_secret()
    host_secret_path.write_bytes(host_secret)
    logging.info(f"Host secret created at {host_secret_path}")

    # 3. Generate root key
    root_key = SecretsVault.generate_root_key()

    # 4. Encrypt root key with host secret
    ciphertext = SecretsVault.encrypt_root_key(root_key, host_secret)

    # 5. Create config
    from shit.secrets import SecretsConfig, RootKeyConfig, SecretEntry
    config = SecretsConfig(
        root=RootKeyConfig(
            host_secret_path=str(host_secret_path),
            ciphertext=ciphertext
        ),
        secrets=[]
    )

    SecretsConfigParser.save_file(str(secrets_file), config)
    logging.info(f"Vault initialized in {secrets_file}")

def handle_secret_create(manager, config, args):
    if manager is None:
        logging.error("Vault not setup. Run 'secret setup' first.")
        return

    name = args.name
    value = input(f"Enter value for secret '{name}': ")

    try:
        manager.create_secret(name, value)
        from shit.secrets import SecretsConfigParser
        SecretsConfigParser.save_file(str(manager.config_path), manager.config)
        logging.info(f"Secret '{name}' created.")
    except ValueError as e:
        logging.error(str(e))

def handle_secret_update(manager, config, args):
    if manager is None:
        logging.error("Vault not setup. Run 'secret setup' first.")
        return

    name = args.name
    value = input(f"Enter new value for secret '{name}': ")
    try:
        manager.update_secret(name, value)
        from shit.secrets import SecretsConfigParser
        SecretsConfigParser.save_file(str(manager.config_path), manager.config)
        logging.info(f"Secret '{name}' updated.")
    except ValueError as e:
        logging.error(str(e))

def handle_secret_get(manager, config, args):
    if manager is None:
        logging.error("Vault not setup. Run 'secret setup' first.")
        return

    name = args.name
    try:
        value = manager.get_secret(name)
        print(value)
    except ValueError as e:
        logging.error(str(e))

def register_secret_commands(subparsers):
    secret_parser = subparsers.add_parser("secret", help="Manage secrets")
    secret_subparsers = secret_parser.add_subparsers(dest="subcommand")

    setup_p = secret_subparsers.add_parser("setup", help="Initialize the secrets vault")
    setup_p.add_argument("--host-secret", type=str, help="Path to store the host secret (defaults to .vault-secret in config dir)")

    create_p = secret_subparsers.add_parser("create", help="Create a new secret")
    create_p.add_argument("name", help="Name of the secret")

    update_p = secret_subparsers.add_parser("update", help="Update an existing secret")
    update_p.add_argument("name", help="Name of the secret")

    get_p = secret_subparsers.add_parser("get", help="Get a secret value")
    get_p.add_argument("name", help="Name of the secret")

    return secret_parser
