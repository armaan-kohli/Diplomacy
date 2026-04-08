"""Structured game state models for a Backstabbr Diplomacy game."""

from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class UnitType(str, Enum):
    ARMY = "Army"
    FLEET = "Fleet"


class Phase(str, Enum):
    SPRING_MOVES = "Spring Moves"
    SPRING_RETREATS = "Spring Retreats"
    FALL_MOVES = "Fall Moves"
    FALL_RETREATS = "Fall Retreats"
    WINTER_ADJUSTMENTS = "Winter Adjustments"
    COMPLETED = "Completed"
    UNKNOWN = "Unknown"


POWERS = [
    "Austria",
    "England",
    "France",
    "Germany",
    "Italy",
    "Russia",
    "Turkey",
]

# Canonical long names for territory abbreviations used by Backstabbr
TERRITORY_NAMES: dict[str, str] = {
    "lon": "London", "edi": "Edinburgh", "lvp": "Liverpool",
    "wal": "Wales", "yor": "Yorkshire", "nth": "North Sea",
    "nwg": "Norwegian Sea", "nao": "North Atlantic Ocean",
    "iri": "Irish Sea", "eng": "English Channel", "mao": "Mid-Atlantic Ocean",
    "par": "Paris", "bre": "Brest", "mar": "Marseilles",
    "pic": "Picardy", "bur": "Burgundy", "gas": "Gascony",
    "spa": "Spain", "por": "Portugal", "wes": "Western Mediterranean",
    "lyo": "Gulf of Lyon", "tus": "Tuscany",
    "ber": "Berlin", "kie": "Kiel", "mun": "Munich",
    "pru": "Prussia", "sil": "Silesia", "ruh": "Ruhr",
    "hol": "Holland", "bel": "Belgium", "den": "Denmark",
    "hel": "Helgoland Bight", "ska": "Skagerrak",
    "rom": "Rome", "nap": "Naples", "ven": "Venice",
    "pie": "Piedmont", "apu": "Apulia", "adr": "Adriatic Sea",
    "ion": "Ionian Sea", "tyn": "Tyrrhenian Sea", "naf": "North Africa",
    "tun": "Tunis",
    "vie": "Vienna", "bud": "Budapest", "tri": "Trieste",
    "gal": "Galicia", "boh": "Bohemia", "tyr": "Tyrolia",
    "ser": "Serbia", "rum": "Rumania", "bul": "Bulgaria",
    "alb": "Albania", "gre": "Greece", "aeg": "Aegean Sea",
    "eas": "Eastern Mediterranean",
    "con": "Constantinople", "ank": "Ankara", "smy": "Smyrna",
    "arm": "Armenia", "syr": "Syria",
    "sev": "Sevastopol", "mos": "Moscow", "stp": "St. Petersburg",
    "war": "Warsaw", "ukr": "Ukraine", "fin": "Finland",
    "lvn": "Livonia", "bot": "Gulf of Bothnia", "bal": "Baltic Sea",
    "ber": "Berlin", "nwy": "Norway", "swe": "Sweden",
    "bar": "Barents Sea", "bla": "Black Sea",
    "bul/sc": "Bulgaria (SC)", "bul/ec": "Bulgaria (EC)",
    "stp/nc": "St. Petersburg (NC)", "stp/sc": "St. Petersburg (SC)",
    "spa/nc": "Spain (NC)", "spa/sc": "Spain (SC)",
}


@dataclass
class Unit:
    type: UnitType
    territory: str

    @property
    def territory_long(self) -> str:
        return TERRITORY_NAMES.get(self.territory.lower(), self.territory)

    def __str__(self) -> str:
        prefix = "A" if self.type == UnitType.ARMY else "F"
        return f"{prefix} {self.territory_long}"


@dataclass
class Order:
    """A single order submitted by a player."""
    unit: str          # territory the unit is in
    order_text: str    # raw order string from Backstabbr

    def __str__(self) -> str:
        return self.order_text


@dataclass
class PowerState:
    name: str
    units: list[Unit] = field(default_factory=list)
    supply_centers: list[str] = field(default_factory=list)
    orders: list[Order] = field(default_factory=list)
    has_submitted: bool = False

    @property
    def unit_count(self) -> int:
        return len(self.units)

    @property
    def supply_center_count(self) -> int:
        return len(self.supply_centers)

    @property
    def is_eliminated(self) -> bool:
        return self.unit_count == 0 and self.supply_center_count == 0


@dataclass
class GameState:
    game_id: str
    game_name: str
    year: int
    phase: Phase
    raw_stage: str

    powers: dict[str, PowerState] = field(default_factory=dict)

    # Territories not owned by any power (neutral)
    neutral_supply_centers: list[str] = field(default_factory=list)

    # Retreat context (only populated during retreat phases)
    retreat_options: dict[str, list[str]] = field(default_factory=dict)

    # Build context (only populated during adjustment phase)
    buildable_territories: list[str] = field(default_factory=list)

    next_adjudication: Optional[str] = None
    game_url: str = ""

    @property
    def active_powers(self) -> list[PowerState]:
        return [p for p in self.powers.values() if not p.is_eliminated]

    @property
    def total_supply_centers(self) -> int:
        return sum(p.supply_center_count for p in self.powers.values())
