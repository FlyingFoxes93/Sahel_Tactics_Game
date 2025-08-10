from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton, QGraphicsView, QGraphicsScene, QGraphicsRectItem, QGraphicsEllipseItem, QHBoxLayout
from PySide6.QtCore import Qt, QRectF, QObject, Signal
from PySide6.QtGui import QBrush, QPen, QColor, QPainter

from state import GameState

TILE = 40  # px

class MissionScreen(QWidget):
    def __init__(self, state: GameState, return_callback):
        super().__init__()
        self.state = state
        self.return_callback = return_callback
        self.selected_lz = None

        root = QVBoxLayout(self)
        title = QLabel(f"<h2>Mission: {self.state.current_mission.name}</h2>")
        title.setTextFormat(Qt.RichText)
        root.addWidget(title)

        # Graphics view
        self.scene = QGraphicsScene(self)
        self.view = QGraphicsView(self.scene)
        self.view.setRenderHint(QPainter.Antialiasing, True)
        root.addWidget(self.view, 1)

        # Controls
        controls = QHBoxLayout()
        self.deploy_btn = QPushButton("Deploy")
        self.deploy_btn.setEnabled(False)
        self.deploy_btn.clicked.connect(self._deploy)
        back_btn = QPushButton("Return to Hub")
        back_btn.clicked.connect(self.return_callback)
        controls.addWidget(self.deploy_btn)
        controls.addStretch(1)
        controls.addWidget(back_btn)
        root.addLayout(controls)

        self._build_map()

    def begin_mission(self):
        # In case you need to refresh if state changed before showing
        pass

    # ---- Map building ----
    def _build_map(self):
        m = self.state.current_mission
        w, h = m.grid_w, m.grid_h

        # Background tiles
        ocean = QBrush(QColor("#122037"))
        land = QBrush(QColor("#2a5d4a"))
        grid_pen = QPen(QColor("#1e2b45"))
        grid_pen.setWidthF(0.5)

        for y in range(h):
            for x in range(w):
                rect = QGraphicsRectItem(x*TILE, y*TILE, TILE, TILE)
                rect.setBrush(ocean)
                rect.setPen(grid_pen)
                self.scene.addItem(rect)

        # Simple “island shape” rectangle (placeholder)
        island = QGraphicsRectItem(TILE*2, TILE*2, TILE*(w-4), TILE*(h-5))
        island.setBrush(land)
        island.setPen(QPen(Qt.NoPen))
        self.scene.addItem(island)

        # POIs (optional visual nubs)
        poi_pen = QPen(QColor("#f2d16b")); poi_brush = QBrush(QColor("#f2d16b"))
        for poi in m.pois:
            cx = poi["x"] * TILE + TILE/2
            cy = poi["y"] * TILE + TILE/2
            dot = QGraphicsEllipseItem(cx-4, cy-4, 8, 8)
            dot.setBrush(poi_brush); dot.setPen(poi_pen)
            self.scene.addItem(dot)

        # LZ markers (clickable)
        self.lz_items = []
        lz_pen = QPen(QColor("#7bd3ff")); lz_pen.setWidth(2)
        lz_fill = QBrush(QColor(0,0,0,0))
        for idx, lz in enumerate(m.lz):
            cx = lz["x"] * TILE + TILE/2
            cy = lz["y"] * TILE + TILE/2
            circ = LZItem(idx, cx, cy, 14, lz_pen, lz_fill)
            circ.clicked.connect(self._on_lz_clicked)
            self.scene.addItem(circ)
            self.lz_items.append(circ)

        # Fit the view
        self.view.setSceneRect(0, 0, TILE*w, TILE*h)
        self.view.fitInView(self.view.sceneRect(), Qt.KeepAspectRatio)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.view.fitInView(self.view.sceneRect(), Qt.KeepAspectRatio)

    # ---- LZ handling ----
    def _on_lz_clicked(self, idx: int):
        # Clear previous highlight
        for item in self.lz_items:
            item.set_selected(False)
        self.lz_items[idx].set_selected(True)
        self.selected_lz = idx
        self.deploy_btn.setEnabled(True)

    def _deploy(self):
        # For Sprint 2, just simulate success and go back
        # Later: start turn loop at this LZ
        self.return_callback()


class LZItem(QObject, QGraphicsEllipseItem):
    clicked = Signal(int)

    def __init__(self, idx: int, cx: float, cy: float, r: float, pen: QPen, brush: QBrush):
        QObject.__init__(self)
        QGraphicsEllipseItem.__init__(self, QRectF(cx - r, cy - r, r*2, r*2))
        self.idx = idx
        self._selected = False
        self.setPen(pen)
        self.setBrush(brush)
        self.setAcceptHoverEvents(True)

    def set_selected(self, sel: bool):
        self._selected = sel
        if sel:
            p = QPen(QColor("#00ffa6")); p.setWidth(3)
        else:
            p = QPen(QColor("#7bd3ff")); p.setWidth(2)
        self.setPen(p)

    def hoverEnterEvent(self, e):
        if not self._selected:
            p = QPen(QColor("#a6e8ff")); p.setWidth(2)
            self.setPen(p)
        super().hoverEnterEvent(e)

    def hoverLeaveEvent(self, e):
        if not self._selected:
            p = QPen(QColor("#7bd3ff")); p.setWidth(2)
            self.setPen(p)
        super().hoverLeaveEvent(e)

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.clicked.emit(self.idx)
        super().mousePressEvent(e)