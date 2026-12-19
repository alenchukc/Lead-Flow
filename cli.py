"""Process the sample leads from samples/leads.json and print the results.

    python cli.py                      # all samples
    python cli.py "Your own message"   # one message
"""

import json
import logging
import sys
from pathlib import Path

from app.config import get_settings
from app.logging_setup import setup_logging
from app.extractor import ExtractionError
from app.llm import LLMUnavailableError
from app.main import build_pipeline


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")  # Cyrillic in the Windows console
    setup_logging(logging.WARNING)
    logging.getLogger().setLevel(logging.WARNING)
    pipeline = build_pipeline(get_settings())
    if len(sys.argv) > 1:
        leads = [{"source": "cli", "text": " ".join(sys.argv[1:])}]
    else:
        leads = json.loads((Path(__file__).parent / "samples" / "leads.json").read_text(encoding="utf-8"))

    failed = 0
    for lead in leads:
        try:
            result = pipeline.process(lead["text"], lead["source"])
        except (LLMUnavailableError, ExtractionError) as e:
            print(f"\n[error] {lead['text'][:60]}...\n  {e}")
            failed += 1
            continue
        a = result.analysis
        print(f"\n[{a.category.value} / {a.urgency.value} / {a.language}] {a.summary}")
        print(f"  contacts: {a.name or '-'} | {a.company or '-'} | {a.email or '-'} | {a.phone or '-'}"
              f" | budget: {a.budget or '-'}")
        print(f"  telegram: {'sent' if result.notified else 'not sent'}")
        if a.suggested_reply:
            print("  reply draft: " + a.suggested_reply.replace("\n", "\n               "))

    if failed:
        sys.exit(f"\n{failed} of {len(leads)} leads failed")


if __name__ == "__main__":
    main()
