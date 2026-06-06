"""Анимированные виджеты калькулятора."""

from __future__ import annotations

from PySide6.QtCore import (
    Property,
    QEasingCurve,
    QPointF,
    QPropertyAnimation,
    QRectF,
    Qt,
    Signal,
)
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import (
    QFrame,
    QGraphicsDropShadowEffect,
    QGraphicsOpacityEffect,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class RippleButton(QPushButton):
    """Кнопка с ripple-эффектом и анимацией нажатия."""

    clicked_value = Signal(str)

    def __init__(
        self,
        text: str,
        value: str,
        *,
        base_color: QColor,
        hover_color: QColor,
        text_color: QColor,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(text, parent)
        self._value = value
        self._base_color = base_color
        self._hover_color = hover_color
        self._text_color = text_color
        self._pressed = False
        self._hovered = False
        self._scale = 1.0
        self._ripple_progress = 0.0
        self._ripple_origin = QPointF()
        self._ripple_color = QColor(255, 255, 255, 90)

        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumSize(72, 72)
        self.setFont(QFont("Segoe UI", 18, QFont.Weight.DemiBold))

        self._scale_animation = QPropertyAnimation(self, b"scale", self)
        self._scale_animation.setDuration(160)
        self._scale_animation.setEasingCurve(QEasingCurve.Type.OutBack)

        self._ripple_animation = QPropertyAnimation(self, b"rippleProgress", self)
        self._ripple_animation.setDuration(420)
        self._ripple_animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._ripple_animation.finished.connect(self._reset_ripple)

        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(18)
        shadow.setOffset(0, 6)
        shadow.setColor(QColor(0, 0, 0, 80))
        self.setGraphicsEffect(shadow)

        self.clicked.connect(self._emit_value)

    def _emit_value(self) -> None:
        self.clicked_value.emit(self._value)

    def enterEvent(self, event) -> None:  # noqa: N802
        self._hovered = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802
        self._hovered = False
        self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        self._pressed = True
        self._ripple_origin = event.position()
        self._ripple_progress = 0.0
        self._scale_animation.stop()
        self._scale_animation.setStartValue(self._scale)
        self._scale_animation.setEndValue(0.92)
        self._scale_animation.start()
        self._ripple_animation.stop()
        self._ripple_animation.setStartValue(0.0)
        self._ripple_animation.setEndValue(1.0)
        self._ripple_animation.start()
        self.update()
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        self._pressed = False
        self._scale_animation.stop()
        self._scale_animation.setStartValue(self._scale)
        self._scale_animation.setEndValue(1.0)
        self._scale_animation.start()
        self.update()
        super().mouseReleaseEvent(event)

    def _reset_ripple(self) -> None:
        self._ripple_progress = 0.0
        self.update()

    @Property(float)
    def scale(self) -> float:
        return self._scale

    @scale.setter
    def scale(self, value: float) -> None:
        self._scale = value
        self.update()

    @Property(float)
    def rippleProgress(self) -> float:
        return self._ripple_progress

    @rippleProgress.setter
    def rippleProgress(self, value: float) -> None:
        self._ripple_progress = value
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = QRectF(self.rect()).adjusted(4, 4, -4, -4)
        center = rect.center()
        painter.translate(center)
        painter.scale(self._scale, self._scale)
        painter.translate(-center)

        color = self._base_color
        if self._pressed:
            color = color.darker(118)
        elif self._hovered:
            color = self._hover_color

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(color)
        painter.drawRoundedRect(rect, 18, 18)

        if self._ripple_progress > 0:
            max_radius = max(rect.width(), rect.height()) * 0.75
            radius = max_radius * self._ripple_progress
            ripple_color = QColor(self._ripple_color)
            ripple_color.setAlpha(int(90 * (1 - self._ripple_progress)))
            painter.setBrush(ripple_color)
            painter.drawEllipse(self._ripple_origin, radius, radius)

        painter.setPen(QPen(self._text_color))
        painter.setFont(self.font())
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, self.text())


class AnimatedDisplay(QFrame):
    """Дисплей с короткой анимацией только при смене результата."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("displayFrame")
        self._value_text = "0"

        # Настраиваем лейбл с выражением
        self._expression_label = QLabel("", self)
        self._expression_label.setObjectName("expressionLabel")
        self._expression_label.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )

        # Настраиваем лейбл с основным значением
        self._value_label = QLabel("0", self)
        self._value_label.setObjectName("valueLabel")
        self._value_label.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )
        self._value_label.setMinimumHeight(56)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 18, 24, 18)
        layout.setSpacing(6)
        layout.addWidget(self._expression_label)
        layout.addWidget(self._value_label)

        # Эффект прозрачности для красивых анимаций
        self._opacity_effect = QGraphicsOpacityEffect(self._value_label)
        self._value_label.setGraphicsEffect(self._opacity_effect)

        self._pulse_animation = QPropertyAnimation(self._opacity_effect, b"opacity", self)
        self._pulse_animation.setDuration(180)
        self._pulse_animation.setEasingCurve(QEasingCurve.Type.OutQuad)

        # Тень от дисплея
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(28)
        shadow.setOffset(0, 10)
        shadow.setColor(QColor(0, 0, 0, 110))
        self.setGraphicsEffect(shadow)

    def set_expression(self, text: str) -> None:
        self._expression_label.setText(text)

    def set_value(self, text: str, *, animate: bool = True) -> None:
        if text == self._value_text and not animate:
            return

        self._value_text = text
        self._value_label.setText(text)

        if animate:
            self._pulse_animation.stop()
            self._pulse_animation.setStartValue(0.15)
            self._pulse_animation.setEndValue(1.0)
            self._pulse_animation.start()
        else:
            self._pulse_animation.stop()
            self._opacity_effect.setOpacity(1.0)
            
        # Обязательно форсируем перерисовку, иначе QGraphicsOpacityEffect может "зажевать" текст
        self._value_label.update()