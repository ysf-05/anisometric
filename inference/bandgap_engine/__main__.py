"""Local CLI over the same typed scientific service used by future transports."""

import argparse
import json
import sys
from pathlib import Path

from .engine import Engine
from .io import export_csv, export_rankings_csv, read_candidates_csv
from .schemas import BANDGAP, Limits, RequestError
from .visualisation import projection_data

ROOT = Path(__file__).resolve().parents[2]


def local_engine():
    receipt = json.loads((ROOT / 'results/inference_v1/bundle_receipt.json').read_text())
    return Engine(ROOT / 'artifacts/local/m7-reference-v1', expected_manifest_sha256=receipt['manifest_sha256'])


def main():
    parser = argparse.ArgumentParser(description='BandGapAtlas frozen local scientific inference; no training or hosted API.')
    parser.add_argument('command', choices=['registry', 'predict', 'rank', 'compare', 'periodic', 'project', 'evidence'])
    parser.add_argument('--property', default=BANDGAP)
    source = parser.add_mutually_exclusive_group()
    source.add_argument('--formula', action='append')
    source.add_argument('--csv', type=Path)
    source.add_argument('--json', type=Path)
    parser.add_argument('--outputs', help='Comma-separated optional scientific output names')
    parser.add_argument('--interval-level', type=float, default=.9)
    parser.add_argument('--range', nargs=2, type=float, default=[.8, 2.5])
    parser.add_argument('--budget', type=int, default=20)
    parser.add_argument('--strategy', default='ensemble_penalty')
    parser.add_argument('--output', type=Path, help='Explicitly save JSON; otherwise write stdout')
    parser.add_argument('--export-csv', type=Path, help='Explicitly save spreadsheet-safe prediction or ranking CSV')
    args = parser.parse_args()
    try:
        engine = local_engine()
        candidates = [{'formula': formula, 'user_id': str(i)} for i, formula in enumerate(args.formula or [])]
        for path in [args.csv, args.json]:
            if path and path.stat().st_size > Limits().max_csv_bytes:
                raise RequestError('input_size_limit', 'Input file exceeds the permitted byte count.')
        if args.csv:
            candidates = read_candidates_csv(args.csv.read_text())
        elif args.json:
            document = json.loads(args.json.read_text())
            if not isinstance(document, dict) or set(document) != {'candidates'}:
                raise RequestError('input_schema', 'JSON file requires exactly the candidates field.')
            candidates = document['candidates']
        if args.command == 'registry':
            response = engine.registry()
        elif args.command == 'predict':
            response = engine.predict(args.property, candidates, requested_outputs=args.outputs.split(',') if args.outputs else None, interval_level=args.interval_level)
        elif args.command == 'rank':
            response = engine.rank(args.property, candidates, target_range=args.range, budget=args.budget, strategy=args.strategy)
        elif args.command == 'compare':
            response = engine.compare(args.property, candidates, target_range=args.range, budget=args.budget)
        elif args.command == 'periodic':
            response = engine.periodic_table(args.property, engine.predict(args.property, candidates, requested_outputs=['base']))
        elif args.command == 'project':
            response = projection_data(engine.predict(args.property, candidates, requested_outputs=['base', 'ensemble', 'projection']))
        else:
            response = engine.evidence()
        content = json.dumps(response, indent=2, sort_keys=True, allow_nan=False) + '\n'
        if args.output:
            args.output.write_text(content)
        else:
            print(content, end='')
        if args.export_csv:
            if args.command not in ['predict', 'rank']:
                raise RequestError('unsupported_export', 'CSV export is available for predict and rank commands.')
            args.export_csv.write_text(export_csv(response) if args.command == 'predict' else export_rankings_csv(response))
    except RequestError as exc:
        print(json.dumps(exc.as_dict()), file=sys.stderr)
        raise SystemExit(2) from exc
    except (OSError, json.JSONDecodeError) as exc:
        print(json.dumps({'schema_version': '1.0.0', 'error': {'code': 'local_input_or_artifact_error', 'message': f'Local input/artifact operation failed ({type(exc).__name__}); inspect the operator configuration.'}}), file=sys.stderr)
        raise SystemExit(2) from exc


if __name__ == '__main__':
    main()
