import argparse
import sys
import logging
from pathlib import Path
from shit.packages import Registry, resolve_stack
from shit.logging_config import setup_logging

def main():
    parser = argparse.ArgumentParser(description="simple home infra tool")
    parser.add_argument("-t", "--target-dir", type=str, help="Directory containing config files")
    parser.add_argument("-v", "--verbose", action="count", default=0, help="Increase verbosity (e.g., -v, -vv)")
    parser.add_argument("target", nargs="?", help="Stack name or path to stack config")

    subparsers = parser.add_subparsers(dest="command")

    # 'stacks' command
    subparsers.add_parser("stacks", help="Manage stacks")

    # 'update' command
    subparsers.add_parser("update", help="Update a stack")

    args = parser.parse_args()

    # Setup logging based on verbosity
    setup_logging(args.verbose)

    if not args.target_dir:
        logging.error("Target directory (-t) is required.")
        sys.exit(1)

    config_dir = Path(args.target_dir)
    if not config_dir.is_dir():
        logging.error(f"Target directory does not exist: {config_dir}")
        sys.exit(1)

    registry = Registry(config_dir)
    registry.load()

    # If a command is provided, try to resolve the target stack
    resolved_stack = None
    if args.command:
        # If target is provided, resolve it.
        # Note: args.target is the positional argument from the top level.
        try:
            resolved_stack = resolve_stack(registry, args.target)
        except Exception as e:
            logging.error(str(e))
            sys.exit(1)

    if args.command == "stacks":
        logging.info(f"Loaded {len(registry.stacks)} stacks")
        for name in registry.stacks:
            logging.debug(f"Stack found: {name}")
            print(f"  - {name}")

        logging.info(f"Loaded {len(registry.packages)} packages")
        for name in registry.packages:
            logging.debug(f"Package found: {name}")
            print(f"  - {name}")
    elif args.command == "update":
        if not resolved_stack:
             logging.error("Update requires a target stack.")
             sys.exit(1)
        logging.info(f"Updating stack: {resolved_stack}")
        # Placeholder for actual update logic
    elif args.command is None:
        parser.print_help()
    else:
        # This handles cases where a subparser is recognized but not implemented
        logging.warning(f"Command '{args.command}' is not implemented yet.")
        if resolved_stack:
            logging.info(f"Resolved stack: {resolved_stack}")

if __name__ == "__main__":
    main()
