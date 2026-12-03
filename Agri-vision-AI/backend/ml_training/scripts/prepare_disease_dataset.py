import argparse
from pathlib import Path

from ml_training.scripts.common import DATA_DIR, PLANTVILLAGE_URL, download_file, extract_zip


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", type=Path, default=DATA_DIR)
    args = parser.parse_args()
    archive = args.data_dir / "plantvillage.zip"
    destination = args.data_dir / "plantvillage"
    download_file(PLANTVILLAGE_URL, archive)
    extract_zip(archive, destination)
    candidates = list(destination.rglob("train"))
    if not candidates:
        raise SystemExit("The archive was extracted but no train directory was found.")
    print(candidates[0])


if __name__ == "__main__":
    main()
