import argparse
import sys
import logging
from pathlib import Path
from shit.packages import Registry
from shit.logging_config import setup_logging

def main():
    parser = argparse.ArgumentParser(description="simple home infra tool")
    parser.add_argument("-t", "--target-dir", type=str, help="Directory containing config files")
    parser.add_argument("-v", "--verbose", action="count", default=0, help="Increase verbosity (e.g., -v, -vv)")

    subparsers = parser.add_subparsers(dest="command")

    # 'stacks' command
    stacks_parser = subparsers.add_parser("stacks", help="Manage stacks")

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

    if args.command == "stacks":
        logging.info(f"Loaded {len(registry.stacks)} stacks")
        for name in registry.stacks:
            logging.debug(f"Stack found: {name}")
            print(f"  - {name}")

        logging.info(f"Loaded {len(registry.packages)} packages")
        for name in registry.packages:
            logging.debug(f"Package found: {name}")
            print(f"  - {name}")
    elif args.command is None:
        parser.print_help()
    else:
        # This handles cases where a subparser is recognized but not implemented
        logging.warning(f"Command '{args.command}' is not implemented yet.")

if __name__ == "__main__":
    main()
