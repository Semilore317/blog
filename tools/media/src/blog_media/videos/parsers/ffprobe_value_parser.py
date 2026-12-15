"""Interpret primitive values returned by FFprobe"""

import re
from decimal import Decimal, InvalidOperation
from fractions import Fraction


class FFprobeValueParser:
    @staticmethod
    def optional_integer(
        value: str | None,
    ) -> int | None:
        if value is None or value == "N/A":
            return None

        if re.fullmatch(r"[+-]?[0-9]+", value) is None:
            raise ValueError(f"Invalid integer: {value!r}")

        return int(value)

    @staticmethod
    def optional_decimal(
        value: str | None,
    ) -> Decimal | None:
        if value is None or value == "N/A":
            return None

        try:
            result = Decimal(value)
        except InvalidOperation as error:
            raise ValueError(f"Invalid decimal: {value!r}") from error

        # stuff like Nan, Infinity etc
        if not result.is_finite():
            raise ValueError(f"Non-finite decimal: {value!r}")

        return result

    @staticmethod
    def optional_fraction(
        value: str | None,
    ) -> Fraction | None:
        if value is None or value == "N/A":
            return None

        if value in ("0/0", "0:0"):
            return None

        if re.fullmatch(r"[0-9]+[/:][0-9]+", value) is None:
            raise ValueError(f"Invalid fraction: {value!r}")

        try:
            return Fraction(value.replace(":", "/"))
        except ZeroDivisionError as error:
            raise ValueError(f"Invalid fraction denominator: {value!r}") from error
