"""
Command-line interface for bootwhy.

This module provides the CLI entry point and argument parsing.
"""

import argparse
import sys

import bootwhy
from bootwhy.core import (
    format_critical_chain,
    format_raw,
    format_summary,
    format_top_services,
    get_boot_summary,
)
from bootwhy.systemd_integration import is_systemd_available


def print_error(message: str) -> None:
    """Print error message to stderr."""
    print(f"bootwhy: error: {message}", file=sys.stderr)


def main() -> int:
    """
    Main entry point for the bootwhy CLI.

    Returns:
        Exit code: 0 for success, 1 for error
    """
    parser = argparse.ArgumentParser(
        prog="bootwhy",
        description="Analyze Linux boot performance using systemd-analyze data",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  bootwhy                    Show summary with top 5 slowest services
  bootwhy --top 10           Show top 10 slowest services
  bootwhy --summary          Show only boot time summary and top 3 services
  bootwhy --critical-chain   Show critical chain analysis
  bootwhy --raw              Show raw data in JSON format
        """
    )

    parser.add_argument(
        "--version", "-V",
        action="version",
        version=f"bootwhy {bootwhy.__version__}"
    )

    parser.add_argument(
        "--summary", "-s",
        action="store_true",
        help="Show only boot time summary and top 3 slowest services"
    )

    parser.add_argument(
        "--top",
        type=int,
        metavar="N",
        default=5,
        help="Number of top slowest services to display (default: 5)"
    )

    parser.add_argument(
        "--critical-chain", "-c",
        action="store_true",
        help="Show critical chain analysis"
    )

    parser.add_argument(
        "--raw",
        action="store_true",
        help="Show raw data in JSON format"
    )

    args = parser.parse_args()

    # Check if systemd-analyze is available
    if not is_systemd_available():
        print_error(
            "bootwhy requires systemd-analyze. "
            "Please install systemd or run on a systemd-based distribution."
        )
        return 1

    # Collect boot data
    time_data, services, chain_output = get_boot_summary()

    # Handle --raw option
    if args.raw:
        output = format_raw(time_data, services, chain_output)
        print(output)
        return 0

    # Handle --critical-chain option
    if args.critical_chain:
        output = format_critical_chain(chain_output)
        print(output)
        return 0

    # Handle --summary option (shows summary with top 3)
    if args.summary:
        output = format_summary(time_data, services, top_n=3)
        print(output)
        return 0

    # Default behavior: show summary with top N services
    top_n = args.top
    output = format_summary(time_data, services, top_n=top_n)
    print(output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
