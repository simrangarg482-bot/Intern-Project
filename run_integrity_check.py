"""Command line entry point.

python run_integrity_check.py --input_dir ./sample_submissions \
    --output_dir ./reports
"""

import argparse
import logging
import sys
from pathlib import Path

from integrity.config import Config
from integrity.extractors import ModelLoadError
from integrity.pipeline import run

ROOT = Path(__file__).parent


def main():
    parser = argparse.ArgumentParser(
        description="Check submissions for overlap and AI-like text.")
    parser.add_argument("--input_dir", required=True)
    parser.add_argument("--output_dir", default="reports")
    parser.add_argument("--reference_dir", default=ROOT / "reference_corpus",
                        help="folder of .txt sources for external matching")
    parser.add_argument("--template_dir", default=None,
                        help="optional folder of case prompts to ignore")
    parser.add_argument("--config", default=ROOT / "config.json")
    args = parser.parse_args()

    logging.basicConfig(level=logging.WARNING,
                        format="%(levelname)s %(message)s")
    logging.getLogger("integrity").setLevel(logging.INFO)

    if not Path(args.input_dir).is_dir():
        parser.error(f"input folder not found: {args.input_dir}")
    try:
        reports = run(args.input_dir, args.output_dir,
                      Config.load(args.config), args.reference_dir,
                      args.template_dir)
    except (FileNotFoundError, ValueError, ModelLoadError) as error:
        sys.exit(f"error: {error}")

    for report in reports:
        print(f"{report['total_integrity_risk']:9} {report['document_id']}")
    print(f"Reports written to {args.output_dir}")


if __name__ == "__main__":
    main()
