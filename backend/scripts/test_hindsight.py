"""Hindsight smoke test with separate retain and recall operations.

Run retain now, then (after restarting app/Hindsight) run recall to
prove persistence. Examples (PowerShell, from backend/):

    # Store one smoke memory (use a smoke bank, not the demo bank):
    python -m scripts.test_hindsight retain --bank-id aetherops-smoke-test

    # Later / after a restart, retrieve it:
    python -m scripts.test_hindsight recall --bank-id aetherops-smoke-test

    # Or both in one run:
    python -m scripts.test_hindsight smoke --bank-id aetherops-smoke-test

Requires MEMORY_MODE=hindsight in .env (or pass --force-hindsight).
Exit codes: 0 = OK, 2 = disabled/not configured, 1 = SDK/server error.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import get_settings  # noqa: E402
from app.services.hindsight_service import HindsightMemoryService  # noqa: E402

DEFAULT_CONTENT = (
    "INC-SMOKE: Checkout timeouts caused by pool saturation; "
    "operator verified recovery after approved configuration correction."
)
DEFAULT_QUERY = "checkout timeouts due to pool saturation"


def _service(bank_id: str | None):
    settings = get_settings()
    if bank_id:
        settings.hindsight_bank_id = bank_id
    return HindsightMemoryService(settings), settings


def do_retain(service, content: str, context: str | None) -> int:
    result = service.retain(content, context=context)
    print(f"retain: status={result.status} stored={result.stored} bank={result.bank_id}")
    if result.detail:
        print(f"  detail: {result.detail}")
    return 0 if result.stored else 1


def do_recall(service, query: str, retries: int = 3, delay: float = 2.0) -> int:
    # Ingestion may be asynchronous depending on server config; retry briefly.
    for attempt in range(1, retries + 1):
        result = service.recall(query)
        print(f"recall (attempt {attempt}): status={result.status} hits={len(result.results)} bank={result.bank_id}")
        for item in result.results:
            print(f"  - [{item.memory_type}] {item.text}")
        if result.status != "ok":
            if result.detail:
                print(f"  detail: {result.detail}")
            return 1
        if result.results:
            return 0
        if attempt < retries:
            time.sleep(delay)
    print("WARN: recall returned no results (may be async ingestion lag).")
    return 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bank-id", default=None, help="Override HINDSIGHT_BANK_ID (use a smoke bank).")
    parser.add_argument("--force-hindsight", action="store_true",
                        help="Run even if MEMORY_MODE != hindsight.")
    sub = parser.add_subparsers(dest="command", required=True)

    # Also accept --bank-id/--force-hindsight after the subcommand
    # (e.g. `retain --bank-id aetherops-smoke-test`). SUPPRESS defaults
    # keep a value given before the subcommand from being overwritten.
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--bank-id", default=argparse.SUPPRESS,
                        help="Override HINDSIGHT_BANK_ID (use a smoke bank).")
    common.add_argument("--force-hindsight", action="store_true", default=argparse.SUPPRESS,
                        help="Run even if MEMORY_MODE != hindsight.")

    p_retain = sub.add_parser("retain", parents=[common], help="Retain one memory only.")
    p_retain.add_argument("--content", default=DEFAULT_CONTENT)
    p_retain.add_argument("--context", default="AetherOps smoke test")

    p_recall = sub.add_parser("recall", parents=[common], help="Recall only (use after restart to prove persistence).")
    p_recall.add_argument("--query", default=DEFAULT_QUERY)

    p_smoke = sub.add_parser("smoke", parents=[common], help="Retain then recall in one run.")
    p_smoke.add_argument("--content", default=DEFAULT_CONTENT)
    p_smoke.add_argument("--query", default=DEFAULT_QUERY)
    p_smoke.add_argument("--context", default="AetherOps smoke test")

    args = parser.parse_args(argv)
    settings = get_settings()
    if settings.memory_mode != "hindsight" and not args.force_hindsight:
        print("SKIP: MEMORY_MODE is not 'hindsight'. Set MEMORY_MODE=hindsight in .env "
              "(and start the Hindsight OSS service), or pass --force-hindsight.")
        return 2

    service, effective = _service(getattr(args, "bank_id", None))
    print(f"Hindsight URL: {effective.hindsight_api_url}  bank: {effective.hindsight_bank_id}")

    if args.command == "retain":
        return do_retain(service, args.content, args.context)
    if args.command == "recall":
        return do_recall(service, args.query)
    rc = do_retain(service, args.content, args.context)
    return rc or do_recall(service, args.query)


if __name__ == "__main__":
    raise SystemExit(main())
