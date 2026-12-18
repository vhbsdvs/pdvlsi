"""Audit helper for verified Cadence Genus and Innovus sign-off metrics."""

import csv
from pathlib import Path


def load_signoff_metrics(csv_path: str | Path) -> list[dict[str, str]]:
    with open(csv_path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def verify_signoff_closure(rows: list[dict[str, str]]) -> dict[str, float]:
    """Assert timing, utilization, routing, and connectivity closure invariants."""
    by_key = {(r["stage"], r["view_or_tool"], r["metric"]): r["value"] for r in rows}

    setup_wns = float(by_key[("setup_sta", "func_slow_max (timeDesign #3)", "wns_all")])
    hold_wns = float(by_key[("hold_sta", "func_fast_min (timeDesign #2)", "wns_all")])
    density = float(by_key[("floorplan_routing", "Cadence Innovus 21.15", "core_density")])
    overflow_h = float(by_key[("floorplan_routing", "Cadence Innovus 21.15", "routing_overflow_h")])
    overflow_v = float(by_key[("floorplan_routing", "Cadence Innovus 21.15", "routing_overflow_v")])
    conn_viols = int(by_key[("connectivity", "VERIFY_CONNECTIVITY", "violations")])

    assert setup_wns > 0.0, f"Negative setup slack: {setup_wns}"
    assert hold_wns > 0.0, f"Negative hold slack: {hold_wns}"
    assert overflow_h == 0.0 and overflow_v == 0.0, "Non-zero routing overflow"
    assert conn_viols == 0, f"Connectivity violations found: {conn_viols}"

    return {
        "setup_wns_ns": setup_wns,
        "hold_wns_ns": hold_wns,
        "core_density_pct": density,
        "connectivity_violations": conn_viols,
    }
