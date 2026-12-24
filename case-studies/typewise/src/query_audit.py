"""CLI for reusable six-platform query audits."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .q001_audit import OUTPUT_DIR, prepare_query_batch, write_query_audit_outputs
from .reviewed_vendor_orders import REVIEW_REGISTRY_PATH, create_review_template
from .validate_data import ROOT


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit one normalized six-platform query batch.")
    parser.add_argument("--query-id", required=True)
    parser.add_argument("--input-dir", type=Path, default=ROOT / "research" / "raw")
    parser.add_argument("--output-dir", type=Path, default=OUTPUT_DIR)
    parser.add_argument("--post-import", action="store_true", help="Verify stored observations against retained captures.")
    parser.add_argument("--create-review-template", action="store_true", help="Create a pending reviewed-order entry from current extraction.")
    parser.add_argument("--registry-file", type=Path, default=REVIEW_REGISTRY_PATH, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.create_review_template:
        template = create_review_template(args.input_dir, query_id=args.query_id, registry_path=args.registry_file)
        print(json.dumps({args.query_id.upper(): template}, indent=2))
        return 0
    prepared = prepare_query_batch(
        args.input_dir,
        query_id=args.query_id,
        verify_imported=args.post_import,
        registry_path=args.registry_file,
    )
    write_query_audit_outputs(prepared.audit, args.output_dir)
    print(json.dumps(prepared.audit, indent=2))
    return 0 if prepared.audit["safe_to_import"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
