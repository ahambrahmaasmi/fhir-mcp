import json

import pytest

from packages.shared.json_text import dump_compact_json, parse_json


def test_dump_compact_json_uses_compact_separators_and_keeps_non_ascii_text():
    value = {"a": [1, 2.5, True, None], "b": {"c": "Café 😀"}}
    assert dump_compact_json(value) == '{"a":[1,2.5,true,null],"b":{"c":"Café 😀"}}'


def test_dump_compact_json_escapes_quotes_backslashes_and_control_characters():
    assert dump_compact_json('a"b\\c\nd\x1f') == '"a\\"b\\\\c\\nd\\u001f"'


def test_dump_compact_json_writes_integers_beyond_64_bits_exactly():
    assert (
        dump_compact_json([2**64, -(2**100)])
        == "[18446744073709551616,-1267650600228229401496703205376]"
    )


@pytest.mark.parametrize("number", [float("nan"), float("inf"), float("-inf")])
def test_dump_compact_json_refuses_non_finite_numbers(number):
    with pytest.raises(ValueError):
        dump_compact_json({"v": number})


def test_parse_json_returns_exact_python_types():
    value = parse_json('{"a":[1,2.5,1.50,true,null,"Caf\\u00e9"],"b":{}}')
    assert value == {"a": [1, 2.5, 1.5, True, None, "Café"], "b": {}}
    assert [type(item) for item in value["a"]] == [int, float, float, bool, type(None), str]


@pytest.mark.parametrize("number", [2**63, 2**64, 2**100, -(2**63) - 1])
def test_parse_json_keeps_integers_beyond_64_bits_exactly(number):
    parsed = parse_json(f'{{"v": {number}}}')["v"]
    assert type(parsed) is int
    assert parsed == number


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (r'"\ud83d\ude00"', "😀"),
        (r'"\uD83D\uDE00"', "😀"),
        (r'"\udbff\udfff"', "\U0010ffff"),
        (r'"a\ud83d\ude00b\ud83d\ude01"', "a😀b😁"),
        (r'"\\ud800"', "\\ud800"),
        (r'"\\\\ud800"', "\\\\ud800"),
        (r'"\\\ud83d\ude00"', "\\😀"),
        (r'"\ud55c\ud7ff\ue000"', "\ud55c\ud7ff\ue000"),
        ('"Café 😀"', "Café 😀"),
        (r'"é\ud83d\ude00"', "é😀"),
    ],
    ids=[
        "surrogate-pair",
        "surrogate-pair-in-upper-case",
        "highest-surrogate-pair",
        "two-pairs-in-text",
        "escaped-backslash-then-surrogate-text",
        "two-escaped-backslashes-then-surrogate-text",
        "escaped-backslash-then-surrogate-pair",
        "escapes-next-to-the-surrogate-range",
        "non-ascii-text-without-escapes",
        "non-ascii-text-before-a-surrogate-pair",
    ],
)
def test_parse_json_accepts_escapes_that_are_not_lone_surrogates(text, expected):
    assert parse_json(text) == expected


@pytest.mark.parametrize(
    "text",
    [
        r'"\ud800\u00e9"',
        r'"\ud800\ud800"',
        r'"\ud800"',
        r'"\udc00"',
        r'"\ud83d\\\ude00"',
        r'"\\\ud800"',
        r'"\\\\\ud800"',
        r'"x\ud83d\ude00\ude00"',
        '"\ud800"',
        '"\udc00"',
        '{"\ud800": 1}',
        r'"é\ud800"',
    ],
    ids=[
        "high-surrogate-before-an-ordinary-escape",
        "two-high-surrogates",
        "high-surrogate-at-the-end",
        "low-surrogate-at-the-start",
        "pair-split-by-an-escaped-backslash",
        "surrogate-after-an-escaped-backslash",
        "surrogate-after-two-escaped-backslashes",
        "low-surrogate-after-a-complete-pair",
        "raw-high-surrogate-character",
        "raw-low-surrogate-character",
        "raw-surrogate-character-in-a-key",
        "lone-surrogate-escape-after-non-ascii-text",
    ],
)
def test_parse_json_refuses_a_lone_surrogate_wherever_it_stands(text):
    with pytest.raises(ValueError, match="lone surrogate") as refusal:
        parse_json(text)
    assert type(refusal.value) is ValueError


def test_parse_json_refuses_non_finite_numbers_and_lone_surrogates(refused_json):
    with pytest.raises(ValueError, match="non-finite number|lone surrogate") as refusal:
        parse_json(refused_json)
    assert type(refusal.value) is ValueError


def test_parse_json_accepts_a_number_that_underflows_to_zero():
    """Pins existing behaviour: only numbers that overflow to infinity are refused."""
    assert parse_json("1e-999") == 0.0


def test_parse_json_reports_absurd_nesting_as_value_error():
    """Pins existing behaviour: the previous parser refused absurd nesting with a ValueError."""
    with pytest.raises(ValueError, match="nested too deeply") as refusal:
        parse_json("[" * 1_000_000 + "]" * 1_000_000)
    assert type(refusal.value) is ValueError


def test_parse_json_keeps_malformed_text_as_json_decode_error():
    with pytest.raises(json.JSONDecodeError):
        parse_json('{"a":')
