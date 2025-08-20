"""Quick CLI smoke test for the place-first pipeline.

Usage (Windows PowerShell/CMD):
  set PYTHONPATH=src
  set OPENAI_API_KEY=sk-...
  python -m placeflow.smoke "pismo sb camping next friday for 2 nights"

Usage (macOS/Linux):
  export PYTHONPATH=src
  export OPENAI_API_KEY=sk-...
  python -m placeflow.smoke "book hearst castle tomorrow for 4"
"""

from __future__ import annotations

import json
import sys

from placeflow.utils.logger import configure_logging, get_logger
from placeflow.utils.llm_openai import configure_openai_provider
from placeflow.graph.place_first import run_to_dict

log = get_logger(__name__)


def main() -> None:
    configure_logging()
    configure_openai_provider()  # reads OPENAI_API_KEY

    message = " ".join(sys.argv[1:]).strip() if len(sys.argv) > 1 else ""
    if not message:
        print("Please provide a message, e.g.: python -m placeflow.smoke \"pismo sb next friday 2 nights\"")
        sys.exit(1)

    result = run_to_dict(message)
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
