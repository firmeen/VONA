"""Local Voice Lab policy. Only a trusted deployment can supply the read-only file."""
import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass(frozen=True)
class Policy:
    live: bool = False
    max_attempts: int = 5
    session_s: int = 90
    max_reserved_s: int = 450
    concurrent: int = 1
    emergency_stop: bool = False
    warning_pct: int = 80
    suspend_on_error: bool = True
    acknowledged_holds: int = 0
    cost_ceiling_thb: float | None = None


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate policy field")
    return result


def load(path=Path("/run/vona-lab/policy.json")):
    try:
        if not path.exists():
            return Policy(), None
        data = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)
        if not isinstance(data, dict) or set(data) != set(asdict(Policy())):
            raise ValueError()
        for name, low, high in (("max_attempts", 0, 100), ("session_s", 10, 90),
                                ("max_reserved_s", 0, 9000), ("concurrent", 0, 1),
                                ("warning_pct", 1, 100), ("acknowledged_holds", 0, 1000)):
            if type(data[name]) is not int or not low <= data[name] <= high:
                raise ValueError()
        for name in ("live", "emergency_stop", "suspend_on_error"):
            if type(data[name]) is not bool:
                raise ValueError()
        cap = data["cost_ceiling_thb"]
        if cap is not None and (type(cap) not in (int, float) or not 0 < cap <= 1000):
            raise ValueError()
        return Policy(**data), None
    except (OSError, TypeError, ValueError, RecursionError):
        return Policy(), "invalid_policy"


def event_cost(rows):
    if not rows:
        return None
    total = 0
    seen = set()
    for row in rows:
        value = row.get("estimated_thb")
        signature = (row.get("turn_index"), tuple(sorted(row["tokens"].items())))
        if (row.get("possible_duplicate") or signature in seen or
                type(value) not in (int, float) or not 0 <= value < math.inf):
            return None
        seen.add(signature)
        total += value
    return round(total, 6)


def snapshot(rows, policy, active_id=None):
    """Never reprice old reservations using the current duration."""
    attempts, ends, holds, reasons = {}, {}, 0, []
    for row in rows:
        kind = row["kind"]
        if kind == "emergency":
            holds += 1
            continue
        key = row["id"]
        if not isinstance(key, str) or not key or row["path"] not in ("sip", "direct"):
            raise ValueError()
        if kind == "reserve":
            duration = row["max_s"]
            if key in attempts or type(duration) is not int or duration <= 0:
                raise ValueError()
            attempts[key] = row
        elif kind == "end" and key in attempts and key not in ends and attempts[key]["path"] == row["path"]:
            if ("connected_s" not in row or type(row["connected_s"]) not in (int, float)
                    or not 0 <= row["connected_s"] < math.inf or not isinstance(row.get("usage"), list)):
                raise ValueError()
            ends[key] = row
            error = row.get("error")
            if error in ("permission", "billing", "quota"):
                reasons.append(error)
            elif error and error != "emergency_stop" and policy.suspend_on_error:
                holds += 1
        else:
            raise ValueError()
    pending = set(attempts) - set(ends)
    reserved = sum(r["max_s"] for r in attempts.values())
    available = max(0, policy.max_reserved_s - reserved)
    remaining = max(0, policy.max_attempts - len(attempts))
    capacity = min(remaining, available // policy.session_s)
    if pending != ({active_id} if active_id else set()):
        reasons.append("unfinished_reservation")
    if not policy.live:
        reasons.append("live_disabled")
    if policy.emergency_stop:
        reasons.append("emergency_stop")
    if policy.acknowledged_holds != holds:
        reasons.append("review_holds")
    if not capacity:
        reasons.append("budget_exhausted")
    if not policy.concurrent or active_id:
        reasons.append("concurrency")
    costs = [event_cost(r["usage"]) if not r.get("error") and r.get("outcome") != "cancelled" else None
             for r in ends.values()]
    cost = None if pending or None in costs else round(sum(costs), 6)
    if policy.cost_ceiling_thb is not None:
        if cost is None or cost >= policy.cost_ceiling_thb:
            reasons.append("unknown_cost" if cost is None else "cost_ceiling")
    outcomes = [r.get("outcome") or ("failed" if r.get("error") else "legacy_closed")
                for r in ends.values()]
    warnings = [name for name, used, limit in (
        ("attempts", len(attempts), policy.max_attempts),
        ("seconds", reserved, policy.max_reserved_s))
        if used * 100 >= policy.warning_pct * limit]
    connected = [r.get("connected_s") for r in ends.values()]
    return dict(attempts=len(attempts), reserved_s=reserved, remaining_s=available,
                remaining_attempts=remaining, capacity=capacity, active=int(bool(active_id)),
                outcomes={k: outcomes.count(k) for k in ("success","failed","cancelled","legacy_closed")},
                connected_s=round(sum(connected), 3) if None not in connected else None,
                estimated_thb=cost, holds=holds, warnings=warnings,
                reasons=sorted(set(reasons)), pending=len(pending))
