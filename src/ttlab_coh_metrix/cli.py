"""Command line: ttlab-coh-metrix download <folder>"""
import argparse
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(prog="ttlab-coh-metrix")
    sub = parser.add_subparsers(dest="command", required=True)
    download = sub.add_parser("download", help="download the resources (not GermaNet) into a folder (Settings.data_dir)")
    download.add_argument("folder", type=Path)
    download.add_argument("--force", action="store_true", help="download again even if a file exists")
    download.add_argument("--no-nltk", action="store_true", help="do not download the NLTK data")
    args = parser.parse_args()
    if args.command == "download":
        from .download import download_all
        download_all(args.folder, force=args.force, nltk_data=not args.no_nltk)


if __name__ == "__main__":
    main()
