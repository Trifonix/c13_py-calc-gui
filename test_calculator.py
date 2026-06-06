"""Тесты логики калькулятора."""

from calculator import CalculatorEngine


def test_basic_addition() -> None:
    engine = CalculatorEngine()
    engine.append_digit("2")
    engine.append_operator("+")
    engine.append_digit("3")
    engine.evaluate()
    assert engine.state.display == "5"


def test_multiplication_and_parentheses() -> None:
    engine = CalculatorEngine()
    engine.append_parenthesis("(")
    engine.append_digit("2")
    engine.append_operator("+")
    engine.append_digit("3")
    engine.append_parenthesis(")")
    engine.append_operator("×")
    engine.append_digit("4")
    engine.evaluate()
    assert engine.state.display == "20"


def test_division_by_zero() -> None:
    engine = CalculatorEngine()
    engine.append_digit("8")
    engine.append_operator("÷")
    engine.append_digit("0")
    engine.evaluate()
    assert engine.state.error == "Деление на ноль"


def test_percent() -> None:
    engine = CalculatorEngine()
    engine.append_digit("5")
    engine.append_digit("0")
    engine.percent()
    assert engine.state.display == "0.5"
