"""Small Milestone 1 command line; intentionally exposes no model-training commands."""

import argparse
import json
import logging
from pathlib import Path

from .data import load_official


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["download", "audit", "figures"])
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument(
        "--smoke", action="store_true", help="Audit first 200 official rows separately"
    )
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    logging.getLogger("fontTools").setLevel(logging.WARNING)
    if args.command == "download":
        frame, provenance = load_official(args.root, download=True)
        logging.info("Verified %d rows; SHA-256 %s", len(frame), provenance["sha256"])
    elif args.command == "audit":
        from .audit import run_audit

        result = run_audit(args.root, smoke=args.smoke)
        print(
            json.dumps(
                {
                    "records": result["audit"]["records"],
                    "pairs": result["substitutions"]["pairs"],
                    "smoke": args.smoke,
                }
            )
        )
    else:
        from .visualisation import make_figures

        make_figures(args.root)
        logging.info("Regenerated dataset and substitution figures")


if __name__ == "__main__":
    main()
