"""Download the five source files and describe them in a manifest."""
import csv
import hashlib
import json
import time
from datetime import datetime, timezone

import requests

from hdb import CONF_DIR, RELEASES_DIR

API = "https://api-open.data.gov.sg/v1/public/api/datasets"


class SourceFileError(Exception):
    """A source file is not what the pipeline expects."""


def load_sources(conf_dir=CONF_DIR):
    return json.loads((conf_dir / "sources.json").read_text())


def get_json(url):
    """Call the API, waiting when it says there were too many requests."""
    for _ in range(6):
        response = requests.get(url, timeout=60)
        if response.status_code != 429:
            break
        time.sleep(10)
    response.raise_for_status()
    return response.json()["data"]


def find_file_url(dataset_id):
    """data.gov.sg prepares each file on request, so ask first and then wait."""
    get_json(f"{API}/{dataset_id}/initiate-download")
    for _ in range(40):
        status = get_json(f"{API}/{dataset_id}/poll-download")
        if status["status"] == "DOWNLOAD_SUCCESS":
            return status["url"]
        time.sleep(3)
    raise SourceFileError(f"data.gov.sg did not prepare {dataset_id} in time")


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def describe_file(path, source):
    """Check the header and return the facts that identify this file."""
    with path.open(encoding="utf-8", newline="") as file:
        rows = csv.reader(file)
        header = next(rows, [])
        # Order matters too: COPY fills columns by position, not by name.
        if header != source["columns"]:
            raise SourceFileError(
                f"{path.name}: columns differ.\n"
                f"  expected {source['columns']}\n  found    {header}"
            )
        months = [row[0] for row in rows]
    if not months:
        raise SourceFileError(f"{path.name}: no rows")
    return {
        "file": source["file"],
        "dataset_id": source["dataset_id"],
        "sha256": sha256(path),
        "rows": len(months),
        "first_month": min(months),
        "last_month": max(months),
    }


def write_manifest(folder, sources, downloaded_at):
    files = [describe_file(folder / source["file"], source) for source in sources]
    manifest = {"downloaded_at": downloaded_at, "files": files}
    (folder / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest


def download():
    """Save today's files in data/releases/<date>/ and return that folder."""
    now = datetime.now(timezone.utc).astimezone()
    folder = RELEASES_DIR / now.date().isoformat()
    if folder.exists():
        print(f"{folder.name} is already downloaded. Delete the folder to fetch it again.")
        return folder

    # Work in a temporary name so a half-finished download is never mistaken
    # for a complete release.
    partial = folder.with_name(folder.name + ".partial")
    partial.mkdir(parents=True, exist_ok=True)
    sources = load_sources()
    for source in sources:
        response = requests.get(find_file_url(source["dataset_id"]), timeout=300)
        response.raise_for_status()
        (partial / source["file"]).write_bytes(response.content)
        print(f"downloaded {source['file']}")
    manifest = write_manifest(partial, sources, now.isoformat(timespec="seconds"))
    partial.rename(folder)

    for file in manifest["files"]:
        print(f"{file['file']}: {file['rows']:,} rows, {file['first_month']} to {file['last_month']}")
    return folder
