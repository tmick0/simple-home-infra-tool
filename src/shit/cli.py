import argparse
import sys
from pathlib import Path
from shit.packages import Registry

def main():
    parser = argparse.ArgumentParser(description="simple home infra tool")
    parser.add_argument("-t", "--target-dir", type=str, help="Directory containing config files")

    subparsers = parser.add_subparsers(dest="command")

    # 'stacks' command
    stacks_parser = subparsers.add_parser("stacks", help="Manage stacks")

    args = parser.parse_args()

    if not args.target_dir:
        print("Error: --target-dir (-t) is required.", file=sys.stderr)
        sys.exit(1)

    config_dir = Path(args.target_dir)
    if not config_dir.is_dir():
        print(f"Error: {config_dir} is not a directory.", file=sys.stderr)
        sys.exit(1)

    registry = Registry(config_dir)
    registry.load()

    if args.command == "stacks":
        print(f"Loaded {len(registry.stacks)} stacks:")
        for name in registry.stacks:
            print(f"  - {name}")
        print(f"Loaded {len(registry.packages)} packages:")
        for name in registry.packages:
            print(f"  - {name}")
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
