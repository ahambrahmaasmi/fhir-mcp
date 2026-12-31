"""Strict JSON text for stored payloads and cache files, on the standard library."""

import json
import math
import re
from typing import Any

# A surrogate code point (D800 to DFFF) written as an escape.
_SURROGATE_ESCAPE = re.compile(r"\\u[dD][89a-fA-F][0-9a-fA-F]{2}")
# What can be dropped without hiding a lone surrogate: an escaped backslash, which also keeps
# the text after it from being read as an escape, and a high surrogate escape followed at
# once by a low one.
_ESCAPED_BACKSLASH_OR_PAIR = re.compile(
    r"\\(?:\\|u[dD][89abAB][0-9a-fA-F]{2}\\u[dD][c-fC-F][0-9a-fA-F]{2})"
)


def dump_compact_json(value: Any) -> str:
    """Write compact JSON that keeps non-ASCII text; NaN and infinity raise ValueError."""
    return json.dumps(value, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def parse_json(text: str) -> Any:
    """Parse JSON text and refuse what cannot be written back as strict UTF-8 JSON.

    The standard parser accepts NaN, Infinity, numbers that overflow to infinity and lone
    surrogates. Those would reach the MCP transport as invalid JSON or as an encode error, so
    they raise ValueError, wherever they stand in the text: a duplicate key keeps only its
    last value, and the refused token may sit in an earlier one.
    """
    try:
        value = json.loads(text, parse_float=_finite_float, parse_constant=_refuse_constant)
    except RecursionError as exc:
        raise ValueError("JSON text is nested too deeply") from exc
    if _has_lone_surrogate(text):
        raise ValueError("JSON text holds a lone surrogate")
    return value


def _refuse_constant(token: str) -> float:
    raise ValueError("JSON text holds a non-finite number")


def _finite_float(literal: str) -> float:
    number = float(literal)
    if math.isinf(number):
        raise ValueError("JSON text holds a non-finite number")
    return number


def _has_lone_surrogate(text: str) -> bool:
    """Tell whether the JSON text has a surrogate that is not half of an escaped pair."""
    if not text.isascii():
        try:
            text.encode("utf-8")
        except UnicodeEncodeError:
            return True
    if _SURROGATE_ESCAPE.search(text) is None:  # the usual case
        return False
    # Any surrogate escape left once the escaped backslashes and the pairs are dropped is lone.
    rest = _ESCAPED_BACKSLASH_OR_PAIR.sub("", text)
    return _SURROGATE_ESCAPE.search(rest) is not None
