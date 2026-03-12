"""Event service — state event pairing logic."""

from decimal import Decimal

from app.db.models import Event


def get_state_behaviors(ethogram_behaviors: list[dict]) -> set[str]:
    """Return set of behavior codes that are STATE EVENT type."""
    return {b["code"] for b in ethogram_behaviors if b.get("behavior_type", "").upper() == "STATE EVENT"}


def check_state_events_paired(events: list[Event], state_codes: set[str]) -> dict[str, list[str]]:
    """
    Check if state events are paired per (subject, behavior).
    Returns {subject_name: [behavior_code, ...]} for subjects that have unpaired state events.
    An odd count of events for a (subject, behavior) pair means they are unpaired.
    """
    counts: dict[tuple[str, str], int] = {}
    for e in events:
        if e.behavior_code in state_codes and not e.is_deleted:
            key = (e.subject_name, e.behavior_code)
            counts[key] = counts.get(key, 0) + 1

    unpaired: dict[str, list[str]] = {}
    for (subject, behavior), count in counts.items():
        if count % 2 != 0:
            unpaired.setdefault(subject, []).append(behavior)
    return unpaired


def get_active_states(events: list[Event], at_time_s: Decimal, state_codes: set[str]) -> list[dict]:
    """
    Return list of currently active state events at a given time.
    Even-indexed events (0, 2, ...) are STARTs; odd-indexed (1, 3, ...) are STOPs.
    A behavior is active if, after filtering to events <= at_time_s, the count is odd.

    Returns list of {"subject_name": str, "behavior_code": str, "started_at": str}.
    """
    # Group non-deleted state events by (subject, behavior), sorted by time
    groups: dict[tuple[str, str], list[Event]] = {}
    for e in events:
        if e.behavior_code in state_codes and not e.is_deleted and Decimal(str(e.time_s)) <= at_time_s:
            key = (e.subject_name, e.behavior_code)
            groups.setdefault(key, []).append(e)

    active: list[dict] = []
    for (subject, behavior), evts in groups.items():
        evts_sorted = sorted(evts, key=lambda e: Decimal(str(e.time_s)))
        if len(evts_sorted) % 2 != 0:
            # Last START event is the most recent odd-indexed one
            last_start = evts_sorted[len(evts_sorted) - 1]
            active.append({"subject_name": subject, "behavior_code": behavior, "started_at": str(last_start.time_s)})
    return active
