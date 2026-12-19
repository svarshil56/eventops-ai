"""Deterministic registration capacity utilisation calculation and threshold rule."""

from __future__ import annotations

from dataclasses import dataclass

from app.alerts.models import AlertType


@dataclass(frozen=True)
class CapacityRuleResult:
    """Explainable outcome of evaluating one event against the warning threshold."""

    event_id: str
    event_name: str
    valid: bool
    triggered: bool = False
    should_resolve: bool = False
    current_registration_count: int | None = None
    capacity: int | None = None
    utilisation_pct: float | None = None
    threshold: float = 85.0
    message: str = ""
    skip_reason: str | None = None
    alert_type: AlertType = AlertType.REGISTRATION_APPROACHING_CAPACITY


def calculate_utilisation(registration_count: object, capacity: object) -> float | None:
    """Compute (registration_count / capacity) * 100 safely, returning None if invalid."""
    if registration_count is None or capacity is None:
        return None
    if isinstance(registration_count, bool) or isinstance(capacity, bool):
        return None
    try:
        reg = int(registration_count)
        cap = int(capacity)
    except (TypeError, ValueError):
        return None
    if reg < 0 or cap <= 0:
        return None
    return round((reg / cap) * 100.0, 2)


def evaluate_capacity_rule(
    *,
    event_id: object,
    event_name: object,
    registration_count: object,
    capacity: object,
    threshold: float = 85.0,
    hysteresis_pct: float = 2.0,
) -> CapacityRuleResult:
    """Evaluate a single event's registration capacity against the warning threshold."""
    eid = str(event_id).strip() if event_id is not None else ""
    ename = str(event_name).strip() if event_name is not None else ""
    if not eid or not ename:
        return CapacityRuleResult(
            event_id=eid,
            event_name=ename,
            valid=False,
            threshold=threshold,
            skip_reason="Missing event_id or event_name.",
        )

    utilisation = calculate_utilisation(registration_count, capacity)
    if utilisation is None:
        return CapacityRuleResult(
            event_id=eid,
            event_name=ename,
            valid=False,
            threshold=threshold,
            skip_reason="Missing, zero, or invalid capacity or registration count.",
        )

    reg_int = int(registration_count)  # validated above
    cap_int = int(capacity)  # validated above
    triggered = utilisation >= threshold
    resolve_floor = max(0.0, threshold - hysteresis_pct)
    should_resolve = utilisation < resolve_floor

    message = (
        f"{ename} has reached {utilisation:.2f}% of its registration capacity "
        f"({reg_int}/{cap_int}). Consider reviewing registration availability."
        if triggered
        else ""
    )

    return CapacityRuleResult(
        event_id=eid,
        event_name=ename,
        valid=True,
        triggered=triggered,
        should_resolve=should_resolve,
        current_registration_count=reg_int,
        capacity=cap_int,
        utilisation_pct=utilisation,
        threshold=threshold,
        message=message,
    )
