import argparse
import logging
import sys
from pathlib import Path

from shit.deploy import run_command, sync_packages
from shit.logging_config import setup_logging
from shit.packages import Registry, resolve_stack
from shit.secret_commands import (
    handle_secret_create,
    handle_secret_get,
    handle_secret_setup,
    handle_secret_update,
    register_secret_commands,
    setup_secrets_manager,
)
from shit.sync import sync_stack_configs

UPDATE_COMMANDS = ["update"]
STACK_COMMANDS = ["start", "stop", "status", "logs"] + UPDATE_COMMANDS

def main():
    parser = argparse.ArgumentParser(description="simple home infra tool")
    parser.add_argument("-c", "--config", type=str, help="Directory containing config files")
    parser.add_argument("-v", "--verbose", action="count", default=0, help="Increase verbosity (e.g., -v, -vv)")

    subparsers = parser.add_subparsers(dest="command")

    subparsers.add_parser("stacks", help="Manage stacks")
    for c in STACK_COMMANDS:
        p = subparsers.add_parser(c, help=f"Stack {c}")
        p.add_argument("target", nargs="?", help="Stack name or path to stack checkout")

    register_secret_commands(subparsers)

    args = parser.parse_args()

    setup_logging(args.verbose)

    if not args.config:
        logging.error("Config directory (-c) is required.")
        sys.exit(1)

    config_dir = Path(args.config)
    if not config_dir.is_dir():
        logging.error(f"Config directory does not exist: {config_dir}")
        sys.exit(1)

    manager, config = setup_secrets_manager(config_dir)

    if args.command == "secret":
        subcommand = args.subcommand
        if subcommand == "setup":
            handle_secret_setup(config_dir, args)
        elif subcommand == "create":
            handle_secret_create(manager, config, args)
        elif subcommand == "update":
            handle_secret_update(manager, config, args)
        elif subcommand == "get":
            handle_secret_get(manager, config, args)
        return

    registry = Registry(config_dir)
    registry.load()

    if args.command == "stacks":
        logging.info(f"Loaded {len(registry.stacks)} stacks")
        for name in registry.stacks:
            logging.debug(f"Stack found: {name}")
            print(f"  - {name}")

        logging.info(f"Loaded {len(registry.packages)} packages")
        for name in registry.packages:
            logging.debug(f"Package found: {name}")
            print(f"  - {name}")
    elif args.command in STACK_COMMANDS:
        resolved_stack = None
        try:
            resolved_stack = resolve_stack(registry, args.target)
        except Exception as e:
            logging.error(str(e))
            sys.exit(1)
        if not resolved_stack:
             logging.error("Update requires a target stack.")
             sys.exit(1)
        logging.info(f"Running {args.command} on stack: {resolved_stack.stack}")

        stack = registry.stacks[resolved_stack.stack]

        if args.command in UPDATE_COMMANDS:
            sync_packages(registry, stack)
            sync_stack_configs(registry, stack, manager)

        packages = [registry.packages[pkg['id']] for pkg in stack.packages]
        if resolved_stack.package is not None:
            packages = [registry.packages[resolved_stack.package.package]]

        for pkg in packages:
            try:
                exit_code = run_command(
                    stack,
                    pkg,
                    args.command,
                    secrets_manager=manager)
                logging.info(f"Process exited with return code {exit_code}")
            except Exception as e:
                logging.error(f"Failed to run command")
                logging.exception(e)
                sys.exit(1)
    else:
        parser.print_help()
        sys.exit(1)

if __name__ == "__main__":
    main()
