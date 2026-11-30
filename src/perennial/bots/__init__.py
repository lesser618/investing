"""Dogma-compliant mutualistic human-agent bots for The Perennial Institution."""

from __future__ import annotations

from perennial.bots.base import DogmaCompliantBot, DogmaViolationError
from perennial.bots.countercyclical_stabilizer import CounterCyclicalStabilizerBot
from perennial.bots.ecosystem_cultivator import EcosystemCultivatorBot
from perennial.bots.signal_cartographer import SignalCartographerBot
from perennial.bots.sustainability_sentinel import SustainabilitySentinelBot
from perennial.dogma import DogmaConstitution
from perennial.ledger import EpistemicLedger


def default_institutional_bots(
    constitution: DogmaConstitution | None = None,
    ledger: EpistemicLedger | None = None,
) -> tuple[DogmaCompliantBot, ...]:
    """Instantiate all four reference Dogma-governed institutional bots."""
    shared_constitution = (
        constitution if constitution is not None else DogmaConstitution()
    )
    return (
        SignalCartographerBot(constitution=shared_constitution, ledger=ledger),
        EcosystemCultivatorBot(constitution=shared_constitution, ledger=ledger),
        CounterCyclicalStabilizerBot(constitution=shared_constitution, ledger=ledger),
        SustainabilitySentinelBot(constitution=shared_constitution, ledger=ledger),
    )


__all__ = [
    "CounterCyclicalStabilizerBot",
    "DogmaCompliantBot",
    "DogmaViolationError",
    "EcosystemCultivatorBot",
    "SignalCartographerBot",
    "SustainabilitySentinelBot",
    "default_institutional_bots",
]
