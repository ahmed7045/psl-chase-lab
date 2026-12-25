"""Download Cricsheet PSL ball-by-ball JSON into data/raw/ (safe to re-run)."""
import io
import zipfile
from datetime import date
from pathlib import Path

import requests

URL = "https://cricsheet.org/downloads/psl_json.zip"
RAW_DIR = Path("data/raw/psl_json")


def main() -> None:
    if RAW_DIR.exists() and any(RAW_DIR.glob("*.json")):
        n = len(list(RAW_DIR.glob("*.json")))
        print(f"Already downloaded: {n} files in {RAW_DIR}. Delete the folder to re-download.")
        return

    print(f"Downloading {URL} ...")
    resp = requests.get(URL, timeout=60)
    resp.raise_for_status()

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(io.BytesIO(resp.content)) as zf:
        zf.extractall(RAW_DIR)

    (RAW_DIR / "_SOURCE.txt").write_text(f"source: {URL}\ndownloaded: {date.today()}\n")
    n = len(list(RAW_DIR.glob("*.json")))
    print(f"Done: {n} match files saved to {RAW_DIR}")


if __name__ == "__main__":
    main()