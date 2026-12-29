from PySide6.QtCore import QEvent, QRect, Qt, QTimer, Signal, Slot
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QLabel,
    QMenu,
    QPushButton,
    QSpinBox,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)

from clicker import Clicker
from config import Config
from resources import resource_path

ICON_SIZES = (16, 24, 32, 48, 64)
MAX_MILLIS = 24 * 60 * 60 * 1000


def create_icon(active: bool) -> QIcon:
    pixmap = QPixmap(str(resource_path("yclicker.ico")))
    if pixmap.isNull():
        pixmap = QPixmap(64, 64)
        pixmap.fill(Qt.GlobalColor.transparent)
    if active:
        draw_active_marker(pixmap)

    icon = QIcon()
    for size in ICON_SIZES:
        icon.addPixmap(
            pixmap.scaled(
                size,
                size,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        )
    return icon


def draw_active_marker(pixmap: QPixmap):
    margin = 4
    diameter = 84
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.setBrush(QColor(76, 175, 80))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawEllipse(QRect(margin, margin, diameter, diameter))
    painter.end()


def create_millis_input(value: int) -> QSpinBox:
    spin_box = QSpinBox()
    spin_box.setRange(0, MAX_MILLIS)
    spin_box.setButtonSymbols(QSpinBox.ButtonSymbols.NoButtons)
    spin_box.setValue(value)
    return spin_box


class MainWindow(QWidget):
    # Lets other threads request a toggle; the slot runs in the UI thread.
    toggle_requested = Signal()

    def __init__(self, config: Config, clicker: Clicker, status: str):
        super().__init__()
        self.config = config
        self.clicker = clicker
        self.texture = QPixmap(str(resource_path("steel.png")))
        self.active_icon = create_icon(True)
        self.inactive_icon = create_icon(False)

        self.setWindowTitle("yclicker")
        self._create_widgets(status)
        self._create_layout()
        self._create_tray()
        self._show_running(False)

        self.toggle_requested.connect(self.toggle, Qt.ConnectionType.QueuedConnection)

    def _create_widgets(self, status: str):
        self.interval_input = create_millis_input(self.config.interval_millis)
        self.interval_input.valueChanged.connect(self._save_config)

        self.keypress_delay_input = create_millis_input(self.config.keypress_delay_millis)
        self.keypress_delay_input.valueChanged.connect(self._save_config)

        self.press_key_check_box = QCheckBox("with keypress (r)")
        self.press_key_check_box.setChecked(self.config.with_keypress)
        self.press_key_check_box.toggled.connect(self._save_config)

        self.start_stop_button = QPushButton("start/stop (f8)")
        self.start_stop_button.clicked.connect(self.toggle)

        self.exit_button = QPushButton("exit")
        self.exit_button.clicked.connect(QApplication.quit)

        self.status_label = QLabel()
        self.status_label.setWordWrap(True)
        self.set_status(status)

    def _create_layout(self):
        header = QLabel("yClicker Pro")
        header_font = header.font()
        header_font.setBold(True)
        header.setFont(header_font)

        layout = QVBoxLayout(self)
        layout.addWidget(header)
        layout.addWidget(QLabel("click interval (ms)"))
        layout.addWidget(self.interval_input)
        layout.addWidget(self.press_key_check_box)
        layout.addWidget(QLabel("delay keypress (ms)"))
        layout.addWidget(self.keypress_delay_input)
        layout.addWidget(self.start_stop_button)
        layout.addWidget(self.exit_button)
        layout.addWidget(QLabel("version 3.1.0 special edition (certified)"))
        layout.addWidget(self.status_label)

    def _create_tray(self):
        self.tray_menu = QMenu()
        self.tray_menu.addAction("Start/Stop").triggered.connect(self.toggle)
        self.tray_menu.addAction("Exit").triggered.connect(QApplication.quit)

        self.tray = QSystemTrayIcon(self.inactive_icon, self)
        self.tray.setContextMenu(self.tray_menu)
        self.tray.activated.connect(self._on_tray_activated)
        self.tray.show()

    @Slot()
    def toggle(self):
        if self.clicker.is_running:
            self.clicker.stop()
        else:
            self.clicker.start()
        self._show_running(self.clicker.is_running)

    @Slot(str)
    def set_status(self, status: str):
        self.status_label.setText(f"Status: {status}")

    def _show_running(self, running: bool):
        for widget in (self.interval_input, self.keypress_delay_input, self.press_key_check_box):
            widget.setEnabled(not running)
        self.start_stop_button.setStyleSheet(
            "background-color: #4CAF50; color: white" if running else ""
        )
        self.tray.setToolTip("yclicker – running" if running else "yclicker – stopped")
        self._set_icon(self.active_icon if running else self.inactive_icon)

    def _set_icon(self, icon: QIcon):
        self.tray.setIcon(icon)
        QApplication.setWindowIcon(icon)
        self.setWindowIcon(icon)
        handle = self.windowHandle()
        if handle is not None:
            handle.setIcon(icon)
        # Makes the window manager pick up the new icon.
        self.setWindowState(self.windowState())

    def _save_config(self):
        self.config.interval_millis = self.interval_input.value()
        self.config.with_keypress = self.press_key_check_box.isChecked()
        self.config.keypress_delay_millis = self.keypress_delay_input.value()
        self.config.save()

    def _on_tray_activated(self, reason):
        if reason in (
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        ):
            self.restore_from_tray()

    def restore_from_tray(self):
        self.showNormal()
        self.activateWindow()
        self.raise_()

    def changeEvent(self, event):
        super().changeEvent(event)
        if (
            event.type() == QEvent.Type.WindowStateChange
            and self.isMinimized()
            and QSystemTrayIcon.isSystemTrayAvailable()
        ):
            # Hide only after Qt has finished handling the state change.
            QTimer.singleShot(0, self.hide)

    def closeEvent(self, event):
        event.accept()
        QApplication.exit()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.drawTiledPixmap(self.rect(), self.texture)
        super().paintEvent(event)
