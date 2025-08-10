from __future__ import annotations
from pathlib import Path
from PySide6.QtWidgets import QApplication, QMainWindow, QStackedWidget
from PySide6.QtGui import QIcon

from state import GameState
from screens.hub import HubScreen
from screens.mission import MissionScreen
from screens.transition import TransitionScreen

APP_TITLE = "Sahel – Airborne Ops (Sprint 2 Base)"

class MainWindow(QMainWindow):
    def __init__(self, state: GameState):
        super().__init__()
        self.state = state
        self.setWindowTitle(APP_TITLE)

        icon_path = Path(__file__).parent / "assets" / "icons" / "plane.png"
        if icon_path.exists():
            self.setWindowIcon(QIcon(str(icon_path)))
        self.resize(1200, 800)

        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)

        # Screens
        self.hub_screen = HubScreen(self.state)
        self.stack.addWidget(self.hub_screen)

        # We'll create/destroy MissionScreen on demand
        self.mission_screen: MissionScreen | None = None

        # Wire navigation
        self.hub_screen.launch_mission_requested.connect(self.on_launch_mission)

    def on_launch_mission(self):
        if not self.state.selected_squad:
            return

        # Clean previous mission screen
        if self.mission_screen is not None:
            self.stack.removeWidget(self.mission_screen)
            self.mission_screen.deleteLater()
            self.mission_screen = None

        def go_to_mission():
            self.mission_screen = MissionScreen(self.state, self.on_return_to_hub)
            self.stack.addWidget(self.mission_screen)
            self.stack.setCurrentWidget(self.mission_screen)
            if hasattr(self.mission_screen, "begin_mission"):
                self.mission_screen.begin_mission()
            # remove transition from stack
            self.stack.removeWidget(self.transition)
            self.transition.deleteLater()

        self.transition = TransitionScreen("Wheels up…", 1200, go_to_mission)
        self.stack.addWidget(self.transition)
        self.stack.setCurrentWidget(self.transition)

    def on_return_to_hub(self):
        # Go back to hub
        self.stack.setCurrentWidget(self.hub_screen)
        self.hub_screen.refresh()

        # Optional: clean up mission screen so next launch is always fresh
        if self.mission_screen is not None:
            self.stack.removeWidget(self.mission_screen)
            self.mission_screen.deleteLater()
            self.mission_screen = None


def project_root() -> Path:
    return Path(__file__).parent


def main():
    import sys
    app = QApplication(sys.argv)
    state = GameState.load_default(project_root())
    win = MainWindow(state)
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
