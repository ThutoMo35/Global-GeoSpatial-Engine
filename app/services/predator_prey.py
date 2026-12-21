"""Bounded, deterministic predator-prey scenario simulation.

The solver is a transparent fixed-step RK4 implementation. It is not a fitted
population forecast; field calibration and independent validation are required.
"""
from __future__ import annotations

from math import ceil, isfinite
from typing import Literal


def simulate_predator_prey(
    *,
    model: Literal["classical", "logistic_holling_ii"],
    initial_prey: float,
    initial_predators: float,
    duration: float,
    time_step: float,
    prey_growth_rate: float,
    attack_rate: float,
    predator_mortality: float,
    conversion_efficiency: float,
    carrying_capacity: float | None = None,
    handling_time: float = 0.0,
) -> dict:
    """Simulate two interacting populations over a bounded time horizon."""
    values = [initial_prey, initial_predators, duration, time_step,
              prey_growth_rate, attack_rate, predator_mortality,
              conversion_efficiency, handling_time]
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not isfinite(v) for v in values):
        raise ValueError("All numeric inputs must be finite numbers")
    if initial_prey < 0 or initial_predators < 0:
        raise ValueError("Initial populations cannot be negative")
    if duration <= 0 or time_step <= 0:
        raise ValueError("Duration and time_step must be positive")
    if prey_growth_rate <= 0 or attack_rate <= 0 or predator_mortality <= 0 or conversion_efficiency <= 0:
        raise ValueError("Growth, attack, mortality and conversion rates must be positive")
    if handling_time < 0:
        raise ValueError("handling_time cannot be negative")
    if model == "logistic_holling_ii":
        if carrying_capacity is None or not isfinite(carrying_capacity) or carrying_capacity <= 0:
            raise ValueError("A positive carrying_capacity is required for logistic_holling_ii")
    elif model == "classical" and carrying_capacity is not None:
        raise ValueError("carrying_capacity is only valid for logistic_holling_ii")
    elif model not in ("classical", "logistic_holling_ii"):
        raise ValueError("Unsupported predator-prey model")

    steps = ceil(duration / time_step)
    if steps > 5000:
        raise ValueError("Simulation is limited to 5000 integration steps")
    dt = duration / steps

    def derivative(prey: float, predators: float) -> tuple[float, float]:
        if model == "classical":
            predation = attack_rate * prey * predators
            return (prey_growth_rate * prey - predation,
                    -predator_mortality * predators + conversion_efficiency * predation)
        assert carrying_capacity is not None
        response = attack_rate * prey / (1.0 + attack_rate * handling_time * prey)
        predation = response * predators
        prey_change = prey_growth_rate * prey * (1.0 - prey / carrying_capacity) - predation
        predator_change = conversion_efficiency * predation - predator_mortality * predators
        return prey_change, predator_change

    prey, predators = float(initial_prey), float(initial_predators)
    series = [{"time": 0.0, "prey": prey, "predators": predators}]
    for index in range(1, steps + 1):
        k1 = derivative(prey, predators)
        k2 = derivative(prey + dt*k1[0]/2, predators + dt*k1[1]/2)
        k3 = derivative(prey + dt*k2[0]/2, predators + dt*k2[1]/2)
        k4 = derivative(prey + dt*k3[0], predators + dt*k3[1])
        next_prey = prey + dt*(k1[0] + 2*k2[0] + 2*k3[0] + k4[0])/6
        next_predators = predators + dt*(k1[1] + 2*k2[1] + 2*k3[1] + k4[1])/6
        if not isfinite(next_prey) or not isfinite(next_predators):
            raise ValueError("Numerical instability: reduce time_step or review parameters")
        if next_prey < -1e-9 or next_predators < -1e-9:
            raise ValueError("Numerical step produced a negative population; reduce time_step")
        prey, predators = max(0.0, next_prey), max(0.0, next_predators)
        series.append({"time": round(index * dt, 10), "prey": prey, "predators": predators})

    return {
        "model": model,
        "integration_method": "classical_fourth_order_Runge_Kutta",
        "time_step_used": dt,
        "steps": steps,
        "series": series,
        "final": {"prey": prey, "predators": predators},
        "assumptions": [
            "Closed two-population system with constant parameters over the simulated interval.",
            "Populations are aggregate counts or consistently scaled densities.",
            "No spatial movement, age structure, disease, competition, seasonality or observation error is represented.",
        ],
        "limitations": [
            "Scenario simulation only; parameters are not estimated from field observations.",
            "Do not interpret as a forecast or management recommendation without calibration, uncertainty analysis and independent validation.",
            "Classical Lotka-Volterra assumes unlimited prey growth and linear predation; logistic Holling type II adds prey carrying capacity and predator handling-time saturation.",
        ],
    }
