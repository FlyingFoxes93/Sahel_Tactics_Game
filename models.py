from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, Any

@dataclass
class Soldier:
    id: str
    name: str
    callsign: str
    role: str  # e.g., "Leader", "Medic", "Scout"
    stats: Dict[str, int]  # Aim, Toughness, Awareness, Morale
    level: int = 1  # optional, defaults to 1

    def label(self) -> str:
        return f"{self.callsign} – {self.name} ({self.role})"

    @property
    def initials(self) -> str:
        parts = [p for p in self.name.replace("-", " ").split() if p]
        return "".join(p[0].upper() for p in parts[:2]) or "?"

@dataclass
class MissionBrief:
    id: str
    name: str
    summary: str
    grid_w: int
    grid_h: int
    lz: list[dict[str, int]]
    pois: list[dict[str, Any]]
    win: dict[str, Any]
