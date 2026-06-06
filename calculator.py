"""Логика калькулятора без привязки к GUI."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from enum import Enum, auto


class CalcError(Exception):
    """Ошибка вычисления."""


class TokenType(Enum):
    NUMBER = auto()
    OPERATOR = auto()
    LPAREN = auto()
    RPAREN = auto()


@dataclass
class Token:
    type: TokenType
    value: str


@dataclass
class CalculatorState:
    expression: str = ""
    display: str = "0"
    last_result: str = "0"
    error: str | None = None
    fresh_result: bool = False


@dataclass
class CalculatorEngine:
    state: CalculatorState = field(default_factory=CalculatorState)

    def snapshot(self) -> CalculatorState:
        return CalculatorState(
            expression=self.state.expression,
            display=self.state.display,
            last_result=self.state.last_result,
            error=self.state.error,
            fresh_result=self.state.fresh_result,
        )

    def clear(self) -> None:
        self.state = CalculatorState()

    def backspace(self) -> None:
        if self.state.error or self.state.fresh_result:
            self.clear()
            return

        if not self.state.expression:
            self.state.display = "0"
            return

        self.state.expression = self.state.expression[:-1]

        try:
            tokens = self._tokenize(self.state.expression)
            if tokens:
                self.state.display = tokens[-1].value
            else:
                self.state.display = "0"
        except CalcError:
            self.state.display = self.state.expression[-1] if self.state.expression else "0"

    def append_digit(self, digit: str) -> None:
        if self.state.error:
            self.clear()

        if self.state.fresh_result:
            self.state.expression = ""
            self.state.display = "0"
            self.state.fresh_result = False

        # Защита от нескольких точек в одном числе
        try:
            tokens = self._tokenize(self.state.expression)
            if tokens and tokens[-1].type == TokenType.NUMBER:
                if digit == "." and "." in tokens[-1].value:
                    return
        except CalcError:
            pass

        # Добавляем цифру в общее выражение
        if digit == ".":
            if not self.state.expression or self.state.expression[-1] in "+-×÷()":
                self.state.expression += "0."
            else:
                self.state.expression += "."
        else:
            self.state.expression += digit

        # Обновляем дисплей на основе последнего токена
        try:
            tokens = self._tokenize(self.state.expression)
            if tokens:
                self.state.display = tokens[-1].value
        except CalcError:
            self.state.display = self.state.expression[-1]

    def append_operator(self, operator: str) -> None:
        if self.state.error:
            self.clear()

        if self.state.fresh_result:
            self.state.expression = self.state.last_result
            self.state.fresh_result = False

        current = self.state.expression
        if not current:
            if operator == "-":
                self.state.expression = "-"
                self.state.display = "-"
            return

        if current[-1] in "+-×÷":
            self.state.expression = current[:-1] + operator
        else:
            self.state.expression = current + operator

        self.state.display = operator

    def append_parenthesis(self, parenthesis: str) -> None:
        if self.state.error:
            self.clear()

        if self.state.fresh_result:
            self.state.expression = ""
            self.state.fresh_result = False

        self.state.expression += parenthesis
        self.state.display = parenthesis

    def percent(self) -> None:
        if self.state.error or not self.state.expression:
            return

        try:
            tokens = self._tokenize(self.state.expression)
            if not tokens or tokens[-1].type != TokenType.NUMBER:
                return

            number = Decimal(tokens[-1].value)
            result = (number / Decimal("100")).normalize()
            formatted = self._format_decimal(result)

            new_expr = "".join(t.value for t in tokens[:-1]) + formatted
            self.state.expression = new_expr
            self.state.display = formatted
            self.state.fresh_result = False
        except (InvalidOperation, CalcError):
            pass

    def toggle_sign(self) -> None:
        if self.state.error or not self.state.expression:
            return

        try:
            tokens = self._tokenize(self.state.expression)
            if not tokens or tokens[-1].type != TokenType.NUMBER:
                return

            val = tokens[-1].value
            if val.startswith("-"):
                new_val = val[1:]
            else:
                new_val = "-" + val

            new_expr = "".join(t.value for t in tokens[:-1]) + new_val
            self.state.expression = new_expr
            self.state.display = new_val
            self.state.fresh_result = False
        except CalcError:
            pass

    def evaluate(self) -> None:
        if self.state.error:
            return

        expression = self.state.expression
        if not expression:
            return

        try:
            result = self._evaluate_expression(expression)
        except CalcError as exc:
            self._set_error(str(exc))
            return

        formatted = self._format_decimal(result)
        self.state.last_result = formatted
        self.state.display = formatted
        self.state.expression = expression + " ="
        self.state.fresh_result = True
        self.state.error = None

    def _set_error(self, message: str) -> None:
        self.state.error = message
        self.state.display = message
        self.state.expression = ""

    @staticmethod
    def _format_decimal(value: Decimal) -> str:
        quantized = value.quantize(Decimal("1e-10"), rounding=ROUND_HALF_UP).normalize()
        text = format(quantized, "f")
        if "." in text:
            text = text.rstrip("0").rstrip(".")
        return text or "0"

    def _evaluate_expression(self, expression: str) -> Decimal:
        tokens = self._tokenize(expression)
        if not tokens:
            raise CalcError("Пустое выражение")

        output: list[Decimal] = []
        operators: list[str] = []

        def apply_operator() -> None:
            if len(output) < 2 or not operators:
                raise CalcError("Некорректное выражение")
            right = output.pop()
            left = output.pop()
            op = operators.pop()
            if op == "+":
                output.append(left + right)
            elif op == "-":
                output.append(left - right)
            elif op == "×":
                output.append(left * right)
            elif op == "÷":
                if right == 0:
                    raise CalcError("Деление на ноль")
                output.append(left / right)
            else:
                raise CalcError("Неизвестный оператор")

        for token in tokens:
            if token.type == TokenType.NUMBER:
                output.append(Decimal(token.value))
            elif token.type == TokenType.OPERATOR:
                while (
                    operators
                    and operators[-1] != "("
                    and self._precedence(operators[-1]) >= self._precedence(token.value)
                ):
                    apply_operator()
                operators.append(token.value)
            elif token.type == TokenType.LPAREN:
                operators.append("(")
            elif token.type == TokenType.RPAREN:
                while operators and operators[-1] != "(":
                    apply_operator()
                if not operators:
                    raise CalcError("Несбалансированные скобки")
                operators.pop()

        while operators:
            if operators[-1] == "(":
                raise CalcError("Несбалансированные скобки")
            apply_operator()

        if len(output) != 1:
            raise CalcError("Некорректное выражение")
        return output[0]

    @staticmethod
    def _precedence(operator: str) -> int:
        if operator in ("×", "÷"):
            return 2
        if operator in ("+", "-"):
            return 1
        return 0

    def _tokenize(self, expression: str) -> list[Token]:
        tokens: list[Token] = []
        i = 0
        n = len(expression)

        while i < n:
            char = expression[i]

            if char.isspace():
                i += 1
                continue

            if char.isdigit() or char == ".":
                start = i
                dot_seen = char == "."
                i += 1
                while i < n and (expression[i].isdigit() or expression[i] == "."):
                    if expression[i] == ".":
                        if dot_seen:
                            break
                        dot_seen = True
                    i += 1
                tokens.append(Token(TokenType.NUMBER, expression[start:i]))
                continue

            if char in "+-×÷":
                if char in "+-" and (
                    not tokens
                    or tokens[-1].type in (TokenType.OPERATOR, TokenType.LPAREN)
                ):
                    start = i
                    i += 1
                    while i < n and (expression[i].isdigit() or expression[i] == "."):
                        i += 1
                    if i > start + 1:
                        tokens.append(Token(TokenType.NUMBER, expression[start:i]))
                        continue
                tokens.append(Token(TokenType.OPERATOR, char))
                i += 1
                continue

            if char == "(":
                tokens.append(Token(TokenType.LPAREN, char))
                i += 1
                continue

            if char == ")":
                tokens.append(Token(TokenType.RPAREN, char))
                i += 1
                continue

            raise CalcError("Недопустимый символ")

        return tokens