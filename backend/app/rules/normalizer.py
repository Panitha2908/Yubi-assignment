"""Adversarial text canonicalizer handling Unicode evasion, homoglyphs, leetspeak, and spoken digits."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

_INVISIBLE_CHARS_RE = re.compile(
    r"[\u00ad\u034f\u061c\u115f\u1160\u17b4\u17b5\u180e\u200b-\u200f"
    r"\u202a-\u202e\u2060-\u206f\u3164\ufeff\uffa0]"
)

_HOMOGLYPH_MAP = str.maketrans({
    "а": "a", "А": "A", "à": "a", "á": "a", "â": "a", "ä": "a", "α": "a",
    "в": "b", "В": "B", "β": "b",
    "с": "c", "С": "C", "ç": "c",
    "ԁ": "d", "ɗ": "d",
    "е": "e", "Е": "E", "è": "e", "é": "e", "ê": "e", "ë": "e", "ε": "e",
    "ɡ": "g",
    "һ": "h", "Н": "H", "н": "h",
    "і": "i", "І": "I", "í": "i", "ì": "i", "î": "i", "ï": "i", "ι": "i",
    "ј": "j", "Ј": "J",
    "к": "k", "К": "K", "κ": "k",
    "ӏ": "l", "ℓ": "l",
    "м": "m", "М": "M",
    "п": "n", "ո": "n", "ν": "n",
    "о": "o", "О": "O", "ο": "o", "Ο": "O", "ó": "o", "ò": "o", "ö": "o", "ø": "o",
    "р": "p", "Р": "P", "ρ": "p",
    "ԛ": "q",
    "г": "r",
    "ѕ": "s", "Ѕ": "S",
    "т": "t", "Т": "T", "τ": "t",
    "у": "y", "У": "Y", "ý": "y", "ÿ": "y",
    "ѵ": "v",
    "х": "x", "Х": "X", "χ": "x",
    "з": "3",
})

_LEET_MAP = str.maketrans({
    "@": "a", "4": "a", "3": "e", "1": "i", "!": "i", "0": "o", "$": "s", "5": "s", "7": "t", "+": "t",
})

_SPOKEN_DIGITS: dict[str, str] = {
    "zero": "0", "oh": "0", "one": "1", "two": "2", "three": "3", "four": "4",
    "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9",
}

_MULTI_SPACE_RE = re.compile(r"\s+")
_SPACED_LETTERS_RE = re.compile(r"(?<![A-Za-z0-9])(?:[A-Za-z][\s._\-*]){2,}[A-Za-z](?![A-Za-z0-9])")
_SPOKEN_TOKEN_RE = re.compile(r"\b(" + "|".join(_SPOKEN_DIGITS.keys()) + r")\b", re.IGNORECASE)


@dataclass(frozen=True)
class NormalizedText:
    raw: str
    canonical: str
    policy_lower: str
    deobfuscated_lower: str
    digit_stream: str
    had_evasion_artifacts: bool


def _collapse_spaced(match: re.Match[str]) -> str:
    return re.sub(r"[\s._\-*]+", "", match.group(0))


def _deobfuscate_mixed_tokens(text: str) -> str:
    tokens = text.split(" ")
    return " ".join(
        tok.translate(_LEET_MAP) if any("a" <= ch <= "z" for ch in tok) else tok
        for tok in tokens
    )


def normalize_text(text: str) -> NormalizedText:
    if not isinstance(text, str):
        text = "" if text is None else str(text)

    had_invisible = bool(_INVISIBLE_CHARS_RE.search(text))
    nfkc = unicodedata.normalize("NFKC", text)
    stripped = _INVISIBLE_CHARS_RE.sub("", nfkc)
    folded = stripped.translate(_HOMOGLYPH_MAP)
    had_homoglyph = folded != stripped

    canonical = _MULTI_SPACE_RE.sub(" ", folded).strip()
    policy_lower = canonical.lower()
    despaced = _SPACED_LETTERS_RE.sub(_collapse_spaced, policy_lower)
    deobfuscated_lower = _deobfuscate_mixed_tokens(despaced)

    spoken = _SPOKEN_TOKEN_RE.sub(lambda m: _SPOKEN_DIGITS[m.group(1).lower()], policy_lower)
    digit_stream = re.sub(r"[^0-9]", "", spoken)

    return NormalizedText(
        raw=text,
        canonical=canonical,
        policy_lower=policy_lower,
        deobfuscated_lower=deobfuscated_lower,
        digit_stream=digit_stream,
        had_evasion_artifacts=had_invisible or had_homoglyph,
    )
