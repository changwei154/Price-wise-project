"""Transparent pricing calculations used by the PriceWise local web app."""

from __future__ import annotations

import math
from typing import Any

PROFILES = {
    "balanced": {"label": "Balanced", "elasticity": -1.2},
    "sensitive": {"label": "Price-sensitive", "elasticity": -2.0},
    "premium": {"label": "Quality-oriented", "elasticity": -0.6},
}


def _number(
    value: Any, label: str, *, minimum: float | None = None, maximum: float | None = None
) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{label} must be a number.") from None
    if not math.isfinite(result):
        raise ValueError(f"{label} must be a finite number.")
    if minimum is not None and result < minimum:
        raise ValueError(f"{label} must be at least {minimum}.")
    if maximum is not None and result > maximum:
        raise ValueError(f"{label} must be no more than {maximum}.")
    return result


def elasticity_volume_change(price: float, baseline_price: float, elasticity: float) -> float:
    """Return the illustrative percent volume change from a constant-elasticity curve."""
    price = _number(price, "Scenario price", minimum=0.01, maximum=1_000_000_000)
    baseline_price = _number(baseline_price, "Current price", minimum=0.01, maximum=1_000_000_000)
    elasticity = _number(elasticity, "Elasticity")
    return ((price / baseline_price) ** elasticity - 1.0) * 100.0


def calculate_scenario(
    *,
    name: str,
    price: float,
    unit_cost: float,
    extra_variable_cost: float,
    fixed_costs: float,
    base_units: int,
    volume_change_pct: float,
) -> dict[str, Any]:
    """Calculate a scenario from user inputs; all costs are explicit and separate."""
    price = _number(price, "Scenario price", minimum=0.01, maximum=1_000_000_000)
    unit_cost = _number(unit_cost, "Unit cost", minimum=0.0)
    extra_variable_cost = _number(extra_variable_cost, "Extra variable cost", minimum=0.0)
    fixed_costs = _number(fixed_costs, "Monthly fixed costs", minimum=0.0)
    base_units_value = _number(base_units, "Base monthly units", minimum=1.0)
    volume_change_pct = _number(volume_change_pct, "Volume change", minimum=-100.0, maximum=1_000_000.0)
    if not base_units_value.is_integer():
        raise ValueError("Base monthly units must be a whole number.")
    units = max(0, round(base_units_value * (1.0 + volume_change_pct / 100.0)))
    total_variable_per_unit = unit_cost + extra_variable_cost
    contribution_per_unit = price - total_variable_per_unit
    revenue = price * units
    product_cost = unit_cost * units
    extra_cost = extra_variable_cost * units
    contribution = contribution_per_unit * units
    net_profit = contribution - fixed_costs
    break_even = (
        math.ceil(fixed_costs / contribution_per_unit)
        if contribution_per_unit > 0
        else None
    )
    return {
        "name": str(name),
        "price": price,
        "volume_change_pct": volume_change_pct,
        "units": units,
        "revenue": revenue,
        "product_cost": product_cost,
        "extra_variable_cost": extra_cost,
        "gross_profit": contribution,
        "net_profit": net_profit,
        "gross_margin_pct": (contribution_per_unit / price * 100.0),
        "break_even_units": break_even,
        "covers_fixed_costs": net_profit >= 0,
    }


def calculate(payload: dict[str, Any]) -> dict[str, Any]:
    """Validate one request and calculate all scenario and competitor metrics."""
    current_price = _number(payload.get("current_price"), "Current price", minimum=0.01, maximum=1_000_000_000)
    unit_cost = _number(payload.get("unit_cost"), "Unit cost", minimum=0.0)
    extra_cost = _number(payload.get("extra_variable_cost", 0), "Extra variable cost", minimum=0.0)
    fixed = _number(payload.get("fixed_costs", 0), "Monthly fixed costs", minimum=0.0)
    base_units = _number(payload.get("base_units"), "Base monthly units", minimum=1.0)
    target_margin = _number(payload.get("target_margin_pct", 35), "Target gross margin", minimum=0.0, maximum=99.9)
    if not base_units.is_integer():
        raise ValueError("Base monthly units must be a whole number.")
    profile_key = str(payload.get("profile", "balanced"))
    if profile_key not in PROFILES:
        raise ValueError("Choose one of the three available customer profiles.")
    profile = PROFILES[profile_key]
    elasticity = _number(payload.get("elasticity", profile["elasticity"]), "Price elasticity", minimum=-10.0, maximum=0.0)

    competitor_prices = payload.get("competitor_prices", [])
    if not isinstance(competitor_prices, list):
        raise ValueError("Competitor prices must be a list.")
    competitors = [_number(x, "Competitor price", minimum=0.01) for x in competitor_prices]
    competitor_average = sum(competitors) / len(competitors) if competitors else None
    price_gap = (
        (current_price - competitor_average) / competitor_average * 100.0
        if competitor_average is not None
        else None
    )

    raw_scenarios = payload.get("scenarios", [])
    if not isinstance(raw_scenarios, list) or not raw_scenarios:
        raise ValueError("Add at least one pricing scenario.")
    results = []
    for row in raw_scenarios:
        if not isinstance(row, dict):
            raise ValueError("Each scenario must include a price and volume assumption.")
        price = _number(row.get("price"), f"{row.get('name', 'Scenario')} price", minimum=0.01, maximum=1_000_000_000)
        change = row.get("volume_change_pct")
        if change is None:
            change = elasticity_volume_change(price, current_price, elasticity)
        results.append(calculate_scenario(
            name=str(row.get("name", "Scenario")),
            price=price,
            unit_cost=unit_cost,
            extra_variable_cost=extra_cost,
            fixed_costs=fixed,
            base_units=int(base_units),
            volume_change_pct=change,
        ))

    leader = max(results, key=lambda result: result["net_profit"])
    if leader["net_profit"] < 0:
        summary = "No scenario covers the entered monthly fixed costs under these assumptions. Review the cost base, prices, and volume assumptions."
    else:
        summary = (
            f"{leader['name']} has the highest estimated monthly net profit "
            f"({leader['net_profit']:.2f}) under the inputs shown. This is a scenario comparison, not a guaranteed forecast."
        )
    return {
        "current_price": current_price,
        "unit_cost": unit_cost,
        "extra_variable_cost_per_unit": extra_cost,
        "fixed_costs": fixed,
        "target_margin_pct": target_margin,
        "base_units": int(base_units),
        "profile": profile_key,
        "profile_label": profile["label"],
        "elasticity": elasticity,
        "competitor_prices": competitors,
        "competitor_average": competitor_average,
        "price_gap_pct": price_gap,
        "leader": leader["name"],
        "summary": summary,
        "scenarios": results,
    }
