"""Ingest eligible historical experiences into Hindsight (Phase 3).

Usage (PowerShell, from backend/):
    python -m scripts.seed_memory [--bank-id aetherops-dev] [--verify]

Only closed + human_verified incidents with verified outcomes and
human_approved decisions are eligible (16 in the seed dataset).
In disabled mode ingestion is explicitly skipped and nothing is
marked retained. Live incidents and evaluation data are never read.
Exit codes: 0 = OK, 2 = disabled/skipped, 1 = retention failures.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import get_settings  # noqa: E402
from app.database import init_db, make_engine, make_session_factory  # noqa: E402
from app.services import memory_ingestion_service as ingestion  # noqa: E402
from app.services.memory_service import build_memory_service  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bank-id", default=None, help="Override HINDSIGHT_BANK_ID (use dev/demo/smoke bank).")
    parser.add_argument("--verify", action="store_true", help="Recall after retaining to verify discoverability.")
    args = parser.parse_args(argv)

    settings = get_settings()
    bank_id = args.bank_id or settings.hindsight_bank_id
    if args.bank_id:
        settings.hindsight_bank_id = args.bank_id
    memory = build_memory_service(settings)
    engine = make_engine(settings.resolved_database_url)
    init_db(engine)
    session = make_session_factory(engine)()
    try:
        experiences = ingestion.eligible_experiences(session)
        print(f"Eligible verified experiences: {len(experiences)}  bank: {bank_id}")
        if not getattr(memory, "enabled", False):
            print(f"SKIPPED: MEMORY_MODE=disabled — {len(experiences)} experience(s) NOT retained, "
                  "none marked retained.")
            return 2
        summary = ingestion.ingest_eligible_experiences(session, memory, bank_id)
        print(f"retained={summary['retained']} already_retained={summary['already_retained']} "
              f"failed={summary['failed']}")
        if args.verify and summary["failed"] == 0 and experiences:
            ok = 0
            for incident, outcome, _ in experiences:
                if ingestion.verify_recall(memory, incident.incident_id, outcome.outcome_id):
                    ok += 1
            print(f"recall verification: {ok}/{len(experiences)} discoverable")
        return 1 if summary["failed"] else 0
    finally:
        session.close()


if __name__ == "__main__":
    raise SystemExit(main())
