#!/usr/bin/python3
import argparse
import os
import re
import subprocess
import sys

"""
100 - Invalid size format
101 - Invalid path format

300 - Swap already enabled
301 - Swap file already exists

400 - Error while checking swap status
401 - Error while creating the swap file
402 - Error while formatting the swap file
403 - Error while enabling the swap file
"""


def configure_parser():
    """Configure the argument parser."""

    parser = argparse.ArgumentParser(
        prog="mkswapfile", description="A tool to create swap files."
    )
    parser.add_argument(
        "-s", "--size", default="8G", help="Size of the swap file (e.g., 1G, 512M)."
    )
    parser.add_argument(
        "-p",
        "--path",
        default="/swapfile",
        help="Path to the swap file (e.g., /swapfile).",
    )
    parser.add_argument(
        "-c",
        "--confirm",
        action="store_true",
        help="Confirm before removing existing swap file.",
    )
    return parser


def check_arguments(args):
    """Check the validity of the arguments."""

    if not re.match(r"^[1-9]\d*[KMGkmg]$", args.size):
        print(
            "⚠️ Invalid size format. Use a number followed by K, M, or G (e.g., 1G, 512M)."
        )
        exit(100)

    if not os.path.isabs(args.path):
        print("⚠️ Path must be absolute (e.g., /swapfile).")
        exit(101)


def check_privileges():
    """Check if the script is run with root privileges, and if not, re-run it with sudo."""

    if os.geteuid() != 0:
        print("⚠️ This script must be run with root privileges. Re-running with sudo...")
        os.execvp("sudo", ["sudo", sys.executable] + sys.argv)


def check_swap_enabled(args):
    """Check if swap is already enabled and handle it based on the --confirm flag."""

    try:
        result = subprocess.run(
            ["swapon", "--show", "--noheadings"],
            capture_output=True,
            text=True,
            check=True,
        )

        if result.stdout.strip():
            existing_swap = args.path in result.stdout.split()
            if not args.confirm:
                print("⚠️ Swap is already enabled. Use --confirm to disable it.")
                exit(300)
            elif existing_swap:
                subprocess.run(["swapoff", args.path], check=True)
                print("✅ Existing swap disabled.")
            else:
                subprocess.run(["swapoff", "--all"], check=True)
                print("✅ All existing swaps disabled.")

    except subprocess.CalledProcessError:
        print("⚠️ Error while checking swap status.")
        exit(400)


def check_swap_file_exists(args):
    """Check if the swap file already exists and handle it based on the --confirm flag."""

    if os.path.exists(args.path):
        if not args.confirm:
            print(
                f"⚠️ Swap file {args.path} already exists. Use --confirm to remove it."
            )
            exit(301)
        else:
            os.remove(args.path)
            print(f"✅ Existing swap file {args.path} removed.")


def create_swap_file(args):
    """Create the swap file using fallocate and set permissions."""

    was_created = False
    try:
        subprocess.run(["fallocate", "-l", args.size, args.path], check=True)
        was_created = True
        os.chmod(args.path, 0o600)
    except subprocess.CalledProcessError | OSError:
        print("⚠️ Error while creating the swap file.")
        if was_created:
            os.remove(args.path)
        exit(401)


def format_swap_file(args):
    """Format the swap file using mkswap."""

    try:
        subprocess.run(["mkswap", args.path], check=True, capture_output=True)
    except subprocess.CalledProcessError:
        print("⚠️ Error while formatting the swap file.")
        os.remove(args.path)
        exit(402)


def enable_swap_file(args):
    """Enable the swap file using swapon."""

    try:
        subprocess.run(["swapon", args.path], check=True)
    except subprocess.CalledProcessError:
        print("⚠️ Error while enabling the swap file.")
        os.remove(args.path)
        exit(403)


def main():
    # Configure the argument parser and parse arguments
    parser = configure_parser()
    args = parser.parse_args()

    # Check arguments
    check_arguments(args)

    # Check privileges
    check_privileges()

    # Display the configuration
    print(f"➡️ Swapfile: {args.path} ({args.size})")

    # Check if swap is already enabled
    check_swap_enabled(args)

    # Check if the swap file already exists
    check_swap_file_exists(args)

    # Create the swap file
    create_swap_file(args)

    # Format the swap file
    format_swap_file(args)

    # Enable the swap file
    enable_swap_file(args)

    print("✅ Swap file created and enabled successfully.")


if __name__ == "__main__":
    main()
