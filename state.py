from __future__ import annotations
from dataclasses import dataclass, field
from pathlib import Path
import json
from typing import List, Optional

from models import Soldier, MissionBrief

@dataclass
class GameState:
    root: Path
    roster: List[Soldier] = field(default_factory=list)
    selected_squad: List[str] = field(default_factory=list)  # soldier ids
    current_mission: Optional[MissionBrief] = None

    @classmethod
    def load_default(cls, root: Path) -> "GameState":
        state = cls(root=root)
        state.roster = cls._load_roster(root / "content" / "soldiers.json")
        state.current_mission = cls._load_mission(root / "content" / "islands" / "mission_01.json")
        return state

    @staticmethod
    def _load_roster(path: Path) -> List[Soldier]:
        data = json.loads(path.read_text(encoding="utf-8"))
        soldiers = []
        for s in data["soldiers"]:
            if "level" not in s:
                s["level"] = 1
            soldiers.append(Soldier(**s))
        return soldiers

    @staticmethod
    def _load_mission(path: Path) -> MissionBrief:
        data = json.loads(path.read_text(encoding="utf-8"))
        return MissionBrief(
            id=data["id"],
            name=data["name"],
            summary=data.get("summary", ""),
            grid_w=data["grid"]["w"],
            grid_h=data["grid"]["h"],
            lz=data.get("lz", []),
            pois=data.get("pois", []),
            win=data.get("win", {}),
        )

    # Convenience helpers
    def get_soldier(self, sid: str) -> Optional[Soldier]:
        return next((s for s in self.roster if s.id == sid), None)

    def set_selected(self, selected_ids: list[str]):
        self.selected_squad = selected_ids

