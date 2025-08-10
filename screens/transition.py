from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QProgressBar, QSizePolicy
from PySide6.QtCore import Qt, QTimer

class TransitionScreen(QWidget):
    def __init__(self, title: str = "Deploying...", duration_ms: int = 1200, done_cb=None):
        super().__init__()
        self.done_cb = done_cb
        lay = QVBoxLayout(self)
        lay.setSpacing(10)

        lbl = QLabel(f"<h2>{title}</h2>")
        lbl.setTextFormat(Qt.RichText)
        lbl.setAlignment(Qt.AlignCenter)
        lay.addWidget(lbl)

        self.bar = QProgressBar()
        self.bar.setRange(0, 0)  # busy
        self.bar.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        lay.addWidget(self.bar)

        lay.addStretch(1)

        QTimer.singleShot(duration_ms, self._finish)

    def _finish(self):
        if self.done_cb:
            self.done_cb()
