"""Калькулятор с графическим интерфейсом на PySide6."""

from __future__ import annotations

import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QGuiApplication, QPalette
from PySide6.QtWidgets import QApplication, QGridLayout, QMainWindow, QVBoxLayout, QWidget

from calculator import CalculatorEngine
from widgets import AnimatedDisplay, RippleButton


class CalculatorWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.engine = CalculatorEngine()
        self.setWindowTitle("Калькулятор")
        self.setMinimumSize(380, 640)
        self.resize(420, 700)
        self._build_ui()
        self._apply_theme()

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)

        root = QVBoxLayout(central)
        root.setContentsMargins(22, 22, 22, 22)
        root.setSpacing(18)

        self.display = AnimatedDisplay()
        root.addWidget(self.display)

        grid_host = QWidget()
        grid = QGridLayout(grid_host)
        grid.setSpacing(12)
        root.addWidget(grid_host)

        buttons = [
            ("C", "clear", "func"),
            ("⌫", "backspace", "func"),
            ("%", "percent", "func"),
            ("÷", "÷", "operator"),
            ("7", "7", "digit"),
            ("8", "8", "digit"),
            ("9", "9", "digit"),
            ("×", "×", "operator"),
            ("4", "4", "digit"),
            ("5", "5", "digit"),
            ("6", "6", "digit"),
            ("−", "-", "operator"),
            ("1", "1", "digit"),
            ("2", "2", "digit"),
            ("3", "3", "digit"),
            ("+", "+", "operator"),
            ("±", "sign", "func"),
            ("0", "0", "digit"),
            (".", ".", "digit"),
            ("=", "equals", "equals"),
        ]

        palette = self._button_palette()
        for index, (label, value, kind) in enumerate(buttons):
            row, col = divmod(index, 4)
            colors = palette[kind]
            button = RippleButton(
                label,
                value,
                base_color=colors["base"],
                hover_color=colors["hover"],
                text_color=colors["text"],
            )
            if kind == "equals":
                button.setMinimumHeight(72)
            button.clicked_value.connect(self._on_button)
            grid.addWidget(button, row, col)

        self.display.set_value("0", animate=False)

    def _button_palette(self) -> dict[str, dict[str, QColor]]:
        return {
            "digit": {
                "base": QColor(0, 150, 255),
                "hover": QColor(0, 200, 255),
                "text": QColor(245, 250, 240),
            },
            "operator": {
                "base": QColor(255, 159, 67),
                "hover": QColor(255, 183, 107),
                "text": QColor(28, 20, 12),
            },
            "func": {
                "base": QColor(74, 78, 105),
                "hover": QColor(96, 101, 132),
                "text": QColor(240, 244, 255),
            },
            "equals": {
                "base": QColor(46, 213, 115),
                "hover": QColor(92, 230, 154),
                "text": QColor(12, 36, 22),
            },
        }

    def _apply_theme(self) -> None:
        self.setStyleSheet(
            """
            QMainWindow {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:1,
                    stop:0 #151821,
                    stop:0.55 #1d2230,
                    stop:1 #10131b
                );
            }
            #displayFrame {
                background: rgba(255, 255, 255, 0.04);
                border: 1px solid rgba(255, 255, 255, 0.08);
                border-radius: 24px;
            }
            #expressionLabel {
                color: rgba(220, 228, 255, 0.55);
                font-size: 16px;
                font-family: "Segoe UI";
            }
            #valueLabel {
                color: #f5f7ff;
                font-size: 42px;
                font-weight: 700;
                font-family: "Segoe UI";
            }
            """
        )

    def _on_button(self, value: str) -> None:
        handlers = {
            "clear": self.engine.clear,
            "backspace": self.engine.backspace,
            "percent": self.engine.percent,
            "sign": self.engine.toggle_sign,
            "equals": self.engine.evaluate,
        }

        if value in handlers:
            handlers[value]()
        elif value in "+-×÷":
            self.engine.append_operator(value)
        elif value in "()":
            self.engine.append_parenthesis(value)
        else:
            self.engine.append_digit(value)

        state = self.engine.state
        self.display.set_expression(state.expression)
        
        # Включаем пульсацию на каждое действие (ввод цифры, стерку, результат)
        self.display.set_value(state.display, animate=True)

    def keyPressEvent(self, event) -> None:  # noqa: N802
        key = event.key()
        text = event.text()

        mapping = {
            Qt.Key.Key_Return: "equals",
            Qt.Key.Key_Enter: "equals",
            Qt.Key.Key_Equal: "equals",
            Qt.Key.Key_Plus: "+",
            Qt.Key.Key_Minus: "-",
            Qt.Key.Key_Asterisk: "×",
            Qt.Key.Key_Slash: "÷",
            Qt.Key.Key_Period: ".",
            Qt.Key.Key_Comma: ".",
            Qt.Key.Key_ParenLeft: "(",
            Qt.Key.Key_ParenRight: ")",
            Qt.Key.Key_Backspace: "backspace",
            Qt.Key.Key_Escape: "clear",
            Qt.Key.Key_Delete: "clear",
            Qt.Key.Key_Percent: "percent",
        }

        if key in mapping:
            self._on_button(mapping[key])
            return

        if text.isdigit():
            self._on_button(text)
            return

        super().keyPressEvent(event)


def main() -> int:
    QGuiApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication(sys.argv)
    app.setFont(QFont("Segoe UI", 10))

    palette = app.palette()
    palette.setColor(QPalette.ColorRole.Window, QColor(21, 24, 33))
    palette.setColor(QPalette.ColorRole.WindowText, QColor(245, 247, 255))
    app.setPalette(palette)

    window = CalculatorWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())