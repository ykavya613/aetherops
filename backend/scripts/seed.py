"""Seed the application database from data/synthetic_seed.json.

Usage (PowerShell, from backend/):
    python -m scripts.seed

Imported transactionally and idempotently: re-running skips existing
IDs and leaves record counts unchanged. No Groq/Hindsight calls.
Exit codes: 0 = OK, 1 = invalid dataset / import failure (rolled back).
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.database import init_db, make_engine, make_session_factory  # noqa: E402
from app.services.seed_service import (  # noqa: E402
    DEFAULT_SEED_PATH,
    SeedValidationError,
    seed_database,
)


def main() -> int:
    engine = make_engine()
    init_db(engine)
    session = make_session_factory(engine)()
    try:
        counts = seed_database(session, DEFAULT_SEED_PATH)
    except SeedValidationError as exc:
        print(f"SEED FAILED (validation, rolled back): {exc}")
        return 1
    except Exception as exc:  # noqa: BLE001
        print(f"SEED FAILED ({type(exc).__name__}: {exc}); rolled back.")
        return 1
    finally:
        session.close()

    total_imported = total_skipped = 0
    for section, result in counts.items():
        print(f"{section}: imported={result['imported']} skipped={result['skipped']}")
        total_imported += result["imported"]
        total_skipped += result["skipped"]
    print(f"Done. imported={total_imported} skipped={total_skipped} failed=0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
