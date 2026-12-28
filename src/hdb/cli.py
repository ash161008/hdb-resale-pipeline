"""Command line entry point: hdb download."""
import argparse
import sys

from hdb.download import SourceFileError, download


def main():
    parser = argparse.ArgumentParser(prog="hdb", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("download", help="fetch today's files from data.gov.sg")
    parser.parse_args()

    try:
        download()
    except SourceFileError as error:
        sys.exit(f"STOPPED: {error}")


if __name__ == "__main__":
    main()
