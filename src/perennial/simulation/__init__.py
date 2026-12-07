"""Multi-regime adversarial Monte Carlo & Anti-Goodhart Gauntlet simulation package."""

from __future__ import annotations

from perennial.simulation.gauntlet import (
    GauntletSimulator,
    run_adversarial_gauntlet,
    run_gauntlet_stress,
)

__all__ = [
    "GauntletSimulator",
    "run_adversarial_gauntlet",
    "run_gauntlet_stress",
]
