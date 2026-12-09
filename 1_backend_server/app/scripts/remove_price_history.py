"""Remove the one-year Kalimati history (source "kalimati_history") from the database, ONLY once the price agent works.

Status: Implemented, Proposed (3 Dec 2026). Not run yet.

    python -m app.scripts.remove_price_history                         shows what WOULD be removed (nothing is deleted)
    python -m app.scripts.remove_price_history --keep-market-days 60 --yes     removes, keeping the newest 60 market days
    python -m app.scripts.remove_price_history --keep-market-days 0 --yes      removes all of the history

Safety rules:
  * It refuses unless the agent reports "ready" (14 Nepal days in a row handled, no refusal by Kalimati);
    see app/kalimati/agent_rules.py, READY_AFTER_DAYS. Check with: python -m app.kalimati.agent --status
  * Only rows with source "kalimati_history" are touched. The agent's own prices (kalimati_auto) and admin prices stay.
  * The CSV copy in 5_data_and_sources/kalimati/ is NOT touched: it is the project's record of where the data came from.
  * The price screen's trend chart (1 week to 2 months) needs about 2 months of prices, so the default keeps the newest
    60 market days of history until the agent has collected that much itself.
"""
from __future__ import annotations

import sys


def history_dates_to_remove(history_dates: list[str], keep_market_days: int, agent_dates: set[str]) -> list[str]:
    """BS dates of history rows to delete. Keeps the newest [keep_market_days] market days counted over ALL prices
    (agent + history), so the chart always has that many days."""
    all_dates = sorted(set(history_dates) | agent_dates, reverse=True)
    keep = set(all_dates[:keep_market_days]) if keep_market_days > 0 else set()
    return sorted(d for d in set(history_dates) if d not in keep)


def main() -> int:
    from app.database import get_db
    from app.kalimati import agent

    args = sys.argv[1:]
    keep = 60
    if "--keep-market-days" in args:
        keep = int(args[args.index("--keep-market-days") + 1])
    db = get_db()
    health = agent.current_health(db)
    history_dates = db.market_prices.distinct("price_date_bs", {"source": "kalimati_history"})
    agent_dates = set(db.market_prices.distinct("price_date_bs", {"source": {"$ne": "kalimati_history"}}))
    remove = history_dates_to_remove(history_dates, keep, agent_dates)
    rows = db.market_prices.count_documents({"source": "kalimati_history", "price_date_bs": {"$in": remove}}) if remove else 0
    print(f"History: {len(history_dates)} market days. Would remove {len(remove)} days ({rows} prices), "
          f"keeping the newest {keep} market days.")
    if remove:
        print(f"  oldest removed {remove[0]}, newest removed {remove[-1]} (BS)")
    print(f"Agent: {health.state}, {health.days_in_a_row} days in a row, ready: {'yes' if health.ready_to_remove_history else 'no'}")
    if not health.ready_to_remove_history:
        print("REFUSED: the price agent has not proved itself yet. Nothing was deleted.")
        return 1
    if "--yes" not in args:
        print("Test mode: nothing was deleted. Add --yes to remove.")
        return 0
    if remove:
        db.market_prices.delete_many({"source": "kalimati_history", "price_date_bs": {"$in": remove}})
    print(f"Removed {rows} history prices.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
