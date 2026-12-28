"""Command line entry point for the HDB pipeline."""
import argparse
import sys

from hdb import RELEASES_DIR
from hdb.db import SettingsError
from hdb.download import SourceFileError, download
from hdb.load import RejectedRows
from hdb.publish import CheckFailed, build, check_live
from hdb.report import report


def newest_release_folder():
    # Folder names are dates, so the last name is the newest. The pattern skips
    # half-finished downloads, which end in ".partial".
    folders = sorted(RELEASES_DIR.glob("????-??-??"))
    if not folders:
        raise SourceFileError("no downloaded release found. Run make download first.")
    return folders[-1]


def main():
    parser = argparse.ArgumentParser(prog="hdb", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("download", help="fetch today's files from data.gov.sg")
    build_parser = commands.add_parser("build", help="build, check and publish a release")
    build_parser.add_argument("--release", metavar="DATE", help="folder in data/releases (default: newest)")
    build_parser.add_argument("--accept", metavar="REASON", help="publish despite a warning, and record why")
    commands.add_parser("check", help="check the live release again")
    commands.add_parser("report", help="show what changed between the last two downloads")
    args = parser.parse_args()

    try:
        if args.command == "download":
            download()
        elif args.command == "build":
            folder = RELEASES_DIR / args.release if args.release else newest_release_folder()
            build(folder, accept=args.accept)
        elif args.command == "check":
            check_live()
        elif args.command == "report":
            report()
    except (SettingsError, SourceFileError, RejectedRows, CheckFailed) as error:
        sys.exit(f"STOPPED: {error}")


if __name__ == "__main__":
    main()
