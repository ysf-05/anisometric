"""Auditable data, feature and development-baseline commands."""

import argparse
import json
import logging
from pathlib import Path

from .data import load_official


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["download", "audit", "figures", "features", "baselines", "baseline-figures", "verify-baselines"])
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
    elif args.command == "features":
        from .data import audit_rows
        from .features import generate_features

        raw, _ = load_official(args.root)
        generate_features(args.root, audit_rows(raw))
    elif args.command == "baselines":
        from .baselines import run_baselines

        result = run_baselines(args.root, smoke=args.smoke)
        print(json.dumps({"smoke": args.smoke, "duration_seconds": result["duration_seconds"],
                          "test_predictions_generated": result["test_predictions_generated"]}))
    elif args.command == "baseline-figures":
        from .baseline_figures import baseline_figures

        baseline_figures(args.root)
    elif args.command == "verify-baselines":
        from .evaluation import verify_saved_metrics

        local = args.root / "results/baselines/local"
        verify_saved_metrics(local / "development_predictions.csv", local / "metrics_complete.csv")
        logging.info("All development metrics reproduced from saved predictions")
    else:
        from .visualisation import make_figures

        make_figures(args.root)
        logging.info("Regenerated dataset and substitution figures")


if __name__ == "__main__":
    main()
