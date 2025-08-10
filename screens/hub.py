from __future__ import annotations
from typing import List
from pathlib import Path

from PySide6.QtCore import Signal, Qt, QSize, QEasingCurve, QPropertyAnimation, QParallelAnimationGroup
from PySide6.QtGui import QPixmap, QPainter, QColor, QFont, QImage
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QPushButton, QTabWidget, QFrame, QCheckBox,
    QGridLayout, QHBoxLayout, QSizePolicy, QStackedWidget, QGraphicsOpacityEffect
)

from state import GameState
from models import Soldier

CARD_W = 220
CARD_H = 280


class SoldierCard(QWidget):
    toggled = Signal(str, bool)  # (soldier_id, checked)

    def __init__(self, soldier: Soldier, assets_dir: Path, checked: bool = False, parent=None):
        super().__init__(parent)
        self.soldier = soldier
        self.assets_dir = assets_dir
        self._checked = checked
        self._locked = False

        self.setFixedSize(QSize(CARD_W, CARD_H))
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.setStyleSheet("""
            QWidget#card { background: #1f2330; border: 1px solid #333; border-radius: 12px; }
            QLabel#name { font-weight: 600; }
            QLabel#meta { color: #b0b0b0; }
            QCheckBox::indicator { width: 18px; height: 18px; }
            QWidget#card:hover { border-color:#4e8cff; }
        """)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        container = QFrame(self)
        container.setObjectName("card")
        outer.addWidget(container)

        # ONE shared opacity effect for the whole card (used by flip + lock fades)
        self._fx = QGraphicsOpacityEffect(container)
        container.setGraphicsEffect(self._fx)
        self._fx.setOpacity(1.0)

        stack_layout = QVBoxLayout(container)
        stack_layout.setContentsMargins(10, 10, 10, 10)

        # Flip stack
        self.stack = QStackedWidget(container)

        # ---------- Front face ----------
        front = QWidget()
        f_lay = QVBoxLayout(front)
        f_lay.setSpacing(6)
        f_lay.setContentsMargins(0, 0, 0, 0)

        img = QLabel()
        img.setFixedSize(CARD_W - 40, 120)
        img.setStyleSheet("background:#2b3040; border-radius:8px;")
        pix = self._load_portrait()
        if pix:
            img.setPixmap(pix.scaled(img.size(), Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation))
            img.setAlignment(Qt.AlignCenter)
        else:
            img.setPixmap(self._placeholder_pixmap(img.width(), img.height()))

        name = QLabel(self.soldier.label())
        name.setObjectName("name")
        name.setWordWrap(True)

        meta = QLabel(f"LVL {self.soldier.level} • {self.soldier.role}")
        meta.setObjectName("meta")

        row = QHBoxLayout()
        for key in ("Aim", "Toughness", "Awareness", "Morale"):
            val = self.soldier.stats.get(key, 0)
            pill = QLabel(f"{key[:3]} {val}")
            pill.setStyleSheet("background:#30364a;border-radius:6px;padding:3px 6px;")
            row.addWidget(pill)

        f_lay.addWidget(img)
        f_lay.addSpacing(6)
        f_lay.addWidget(name)
        f_lay.addWidget(meta)
        f_lay.addSpacing(4)
        f_lay.addLayout(row)
        f_lay.addStretch(1)

        # ---------- Back face ----------
        back = QWidget()
        b_lay = QVBoxLayout(back)
        b_lay.setContentsMargins(0, 0, 0, 0)
        b_lay.setSpacing(4)
        b_lay.addWidget(QLabel("<b>Full Stats</b>"))
        for k, v in self.soldier.stats.items():
            stat = QLabel(f"{k}: {v}")
            stat.setStyleSheet("background:#2b3040;border-radius:6px;padding:4px;")
            b_lay.addWidget(stat)
        b_lay.addStretch(1)

        self.stack.addWidget(front)
        self.stack.addWidget(back)
        stack_layout.addWidget(self.stack)

        # Checkbox overlay + flip hint
        bottom_bar = QHBoxLayout()
        bottom_bar.setContentsMargins(0, 6, 0, 0)

        self.checkbox = QCheckBox("Select")
        self.checkbox.setChecked(self._checked)
        self.checkbox.toggled.connect(self._on_toggled_bool)
        bottom_bar.addWidget(self.checkbox, alignment=Qt.AlignLeft)

        flip_hint = QLabel("Click card to flip")
        flip_hint.setStyleSheet("color:#888; font-size:11px;")
        bottom_bar.addWidget(flip_hint, alignment=Qt.AlignRight)

        stack_layout.addLayout(bottom_bar)

        # ---- Flip animation plumbing (uses the single _fx) ----
        self._shrink = QPropertyAnimation(self, b"minimumWidth")
        self._shrink.setDuration(120)
        self._shrink.setEasingCurve(QEasingCurve.InCubic)

        self._fade_out = QPropertyAnimation(self._fx, b"opacity")
        self._fade_out.setDuration(120)
        self._fade_out.setEasingCurve(QEasingCurve.InCubic)

        self._expand = QPropertyAnimation(self, b"minimumWidth")
        self._expand.setDuration(140)
        self._expand.setEasingCurve(QEasingCurve.OutCubic)

        self._fade_in = QPropertyAnimation(self._fx, b"opacity")
        self._fade_in.setDuration(140)
        self._fade_in.setEasingCurve(QEasingCurve.OutCubic)

        self._phase1 = QParallelAnimationGroup(self)
        self._phase1.addAnimation(self._shrink)
        self._phase1.addAnimation(self._fade_out)

        self._phase2 = QParallelAnimationGroup(self)
        self._phase2.addAnimation(self._expand)
        self._phase2.addAnimation(self._fade_in)

        self._phase1.finished.connect(self._swap_face_and_phase2)

        # Reusable fade for lock/unlock (also uses _fx)
        self._fade_anim = QPropertyAnimation(self._fx, b"opacity", self)
        self._fade_anim.setDuration(180)

        # Initial width baseline
        self.setMinimumWidth(self.width())

    # ---------- Helpers ----------
    def _load_portrait(self):
        p = self.assets_dir / f"{self.soldier.id}.png"
        if p.exists():
            return QPixmap(str(p))
        return None

    def _placeholder_pixmap(self, w: int, h: int) -> QPixmap:
        # Safe, memory-only painting; avoids paint conflicts
        w = max(64, w)
        h = max(64, h)
        image = QImage(w, h, QImage.Format_ARGB32_Premultiplied)
        image.fill(QColor("#2b3040"))

        painter = QPainter(image)
        try:
            painter.setPen(Qt.white)
            font = QFont()
            font.setPointSize(28)
            font.setBold(True)
            painter.setFont(font)
            painter.drawText(image.rect(), Qt.AlignCenter, self.soldier.initials if hasattr(self.soldier, "initials") else self.soldier.callsign[:2].upper())
        finally:
            painter.end()

        return QPixmap.fromImage(image)

    # ---------- Flip ----------
    def _run_flip(self):
        full_w = self.width()
        self._shrink.setStartValue(full_w)
        self._shrink.setEndValue(1)          # avoid 0 to prevent edge cases
        self._fade_out.setStartValue(1.0)
        self._fade_out.setEndValue(0.0)

        self._expand.setStartValue(1)
        self._expand.setEndValue(full_w)
        self._fade_in.setStartValue(0.0)
        self._fade_in.setEndValue(1.0)

        # stop any lock fade while flipping
        self._fade_anim.stop()
        self._phase1.start()

    def _swap_face_and_phase2(self):
        self.stack.setCurrentIndex(1 - self.stack.currentIndex())
        self._phase2.start()

    def mousePressEvent(self, event):
        if self._locked:
            return
        child = self.childAt(event.pos())
        if child is not None and (child is self.checkbox or self.checkbox.isAncestorOf(child)):
            return super().mousePressEvent(event)
        self._run_flip()

    # ---------- Selection & Lock ----------
    def _on_toggled_bool(self, on: bool):
        self._checked = on
        self.toggled.emit(self.soldier.id, on)

    def setChecked(self, value: bool):
        self.checkbox.setChecked(value)

    def isChecked(self) -> bool:
        return self._checked

    def setLocked(self, locked: bool):
        """
        Visually and interactively lock/unlock the card WITHOUT disabling the widget,
        to avoid text shifting. We just block interactions and animate opacity.
        """
        if self._locked == locked:
            return
        self._locked = locked

        # Only block the checkbox; card ignores flips when _locked is True
        self.checkbox.setEnabled(not locked)

        # Selected cards stay at full opacity so player can always untick.
        target = 0.4 if locked and not self.isChecked() else 1.0
        self._fade_to(target)

    def _fade_to(self, value: float):
        # Prevent duelling animations on the same property
        self._fade_in.stop()
        self._fade_out.stop()
        self._fade_anim.stop()
        self._fade_anim.setStartValue(self._fx.opacity())
        self._fade_anim.setEndValue(value)
        self._fade_anim.start()


class HubScreen(QWidget):
    launch_mission_requested = Signal()

    def __init__(self, state: GameState):
        super().__init__()
        self.state = state
        self.assets_dir = Path(state.root) / "assets" / "soldiers"

        self.tabs = QTabWidget()
        self.brief_tab = QWidget()
        self.squad_tab = QWidget()
        self.loadout_tab = QWidget()
        self.intel_tab = QWidget()

        self.tabs.addTab(self.brief_tab, "Briefing")
        self.tabs.addTab(self.squad_tab, "Squad")
        self.tabs.addTab(self.loadout_tab, "Loadout")
        self.tabs.addTab(self.intel_tab, "Intel")

        root_layout = QVBoxLayout(self)
        root_layout.addWidget(self.tabs)

        self._build_brief_tab()
        self._build_squad_tab()
        self._build_placeholder(self.loadout_tab, "Loadouts will be here (Sprint 2+)")
        self._build_placeholder(self.intel_tab, "Intel & flags appear here (Sprint 3+)")
        self.tabs.currentChanged.connect(self._on_tab_changed)

    def _build_brief_tab(self):
        w = self.brief_tab
        lay = QVBoxLayout(w)
        m = self.state.current_mission
        title = QLabel(f"<h2>Mission: {m.name}</h2>")
        title.setTextFormat(Qt.RichText)
        desc = QLabel(m.summary or "No summary provided.")
        desc.setWordWrap(True)
        grid = QLabel(f"Map: {m.grid_w} × {m.grid_h}  |  LZ options: {len(m.lz)}  |  POIs: {len(m.pois)}")
        grid.setStyleSheet("color: #777;")

        self.launch_btn = QPushButton("Launch Mission")
        self.launch_btn.setEnabled(False)
        self.launch_btn.clicked.connect(self.launch_mission_requested.emit)

        self.count_label = QLabel("0 selected / 6")
        self.count_label.setStyleSheet("color:#777")

        lay.addWidget(title)
        lay.addWidget(desc)
        lay.addSpacing(8)
        lay.addWidget(grid)
        lay.addSpacing(8)
        lay.addWidget(self.count_label)
        lay.addStretch(1)
        lay.addWidget(self._hline())
        lay.addWidget(QLabel("Select squad in the Squad tab to enable launch."))
        lay.addWidget(self.launch_btn)
        self._update_briefing_from_state()

    def _build_squad_tab(self):
        w = self.squad_tab
        lay = QVBoxLayout(w)

        info = QLabel("Click a card to flip for full stats. Tick to select up to 6 for the drop.")
        info.setStyleSheet("color:#aaa;")
        lay.addWidget(info)

        self.card_grid = QGridLayout()
        self.card_grid.setHorizontalSpacing(12)
        self.card_grid.setVerticalSpacing(12)

        self.cards: list[SoldierCard] = []
        cols = 3
        r = c = 0
        for s in self.state.roster:
            card = SoldierCard(s, self.assets_dir, checked=(s.id in self.state.selected_squad))
            card.toggled.connect(self._on_card_toggled)
            self.cards.append(card)
            self.card_grid.addWidget(card, r, c)
            c += 1
            if c >= cols:
                c = 0
                r += 1

        lay.addLayout(self.card_grid)
        lay.addStretch(1)

        # Ensure lock state is correct from the start
        maxed = len(self.state.selected_squad) >= 6
        for card in self.cards:
            card.setLocked(maxed and not card.isChecked())

    def _build_placeholder(self, tab: QWidget, text: str):
        lay = QVBoxLayout(tab)
        lbl = QLabel(text)
        lbl.setStyleSheet("color:#888")
        lay.addStretch(1)
        lay.addWidget(lbl, alignment=Qt.AlignCenter)
        lay.addStretch(2)

    def _hline(self) -> QFrame:
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setStyleSheet("color:#444")
        return line

    # -------- Selection wiring --------
    def _on_card_toggled(self, sid: str, checked: bool):
        # print(f"Toggled: {sid} {checked} -> was: {self.state.selected_squad}")  # debug
        selected = list(self.state.selected_squad)

        if checked:
            if sid not in selected:
                if len(selected) >= 6:
                    # Max reached: uncheck
                    for card in self.cards:
                        if card.soldier.id == sid:
                            card.blockSignals(True)
                            card.setChecked(False)
                            card.blockSignals(False)
                            break
                    return
                selected.append(sid)
        else:
            if sid in selected:
                selected.remove(sid)

        self.state.set_selected(selected)
        self._update_briefing_from_state()

        # Lock/unlock logic
        maxed = len(self.state.selected_squad) >= 6
        for card in self.cards:
            card.setLocked(maxed and not card.isChecked())

    def refresh(self):
        # Future: refresh based on injuries/flags
        pass

    def _update_briefing_from_state(self):
        if hasattr(self, "count_label"):
            self.count_label.setText(f"{len(self.state.selected_squad)} selected / 6")
        if hasattr(self, "launch_btn"):
            self.launch_btn.setEnabled(len(self.state.selected_squad) > 0)

    def _on_tab_changed(self, index: int):
        if self.tabs.tabText(index) == "Briefing":
            self._update_briefing_from_state()
