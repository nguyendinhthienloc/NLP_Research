"""Accent-preserving Vietnamese text normalization, syllable tokenization, and ROUGE F1.

Standard `rouge_scorer` tokenizes via `[a-z0-9]+`, which strips or splits on
Vietnamese diacritics and collapses tone-minimal pairs (e.g., ma/má/mà/mả/mã/mạ).
This module provides exact pure-Python ROUGE-1/2/4/L F1 with both:
  1. `vi_syllable_tokenize`: Unicode NFC + Vietnamese tone-placement normalization +
     diacritic-preserving Unicode word tokenization.
  2. `ascii_default_tokenize`: standard `[a-z0-9]+` tokenization mirroring default ROUGE.
"""
from __future__ import annotations

from collections import Counter
import math
import re
import unicodedata
from typing import Callable, Iterable, Sequence

# Standardize new-style -> old-style Vietnamese tone placement ONLY on open syllables
# (oa / oe / uy NOT preceded by q/Q and NOT followed by any word letter, preserving
# closed syllables like toán, huỳnh, khuỷu, buýt and qu- onsets like quý).
_VI_TONE_MAP: dict[str, str] = {
    "oà": "òa", "oá": "óa", "oả": "ỏa", "oã": "õa", "oạ": "ọa",
    "oè": "òe", "oé": "óe", "oẻ": "ỏe", "oẽ": "õe", "oẹ": "ọe",
    "uỳ": "ùy", "uý": "úy", "uỷ": "ủy", "uỹ": "ũy", "uỵ": "ụy",
    "Oà": "Òa", "Oá": "Óa", "Oả": "Ỏa", "Oã": "Õa", "Oạ": "Ọa",
    "Oè": "Òe", "Oé": "Óe", "Oẻ": "Ỏe", "Oẽ": "Õe", "Oẹ": "Ọe",
    "Uỳ": "Ùy", "Uý": "Úy", "Uỷ": "Ủy", "Uỹ": "Ũy", "Uỵ": "Ụy",
    "OÀ": "ÒA", "OÁ": "ÓA", "OẢ": "ỎA", "OÃ": "ÕA", "OẠ": "ỌA",
    "OÈ": "ÒE", "OÉ": "ÓE", "OẺ": "ỎE", "OẼ": "ÕE", "OẸ": "ỌE",
    "UỲ": "ÙY", "UÝ": "ÚY", "UỶ": "ỦY", "UỸ": "ŨY", "UỴ": "ỤY",
}
_VI_TONE_RE = re.compile(
    r"(?<![qQ])(" + "|".join(re.escape(k) for k in _VI_TONE_MAP) + r")(?![^\W_])",
    flags=re.UNICODE,
)

_VI_TOKEN_RE = re.compile(r"[^\W_]+", flags=re.UNICODE)
_ASCII_TOKEN_RE = re.compile(r"[a-z0-9]+")


def _is_missing(text: object) -> bool:
    return text is None or (isinstance(text, float) and math.isnan(text)) or text == ""


def normalize_vi(text: str) -> str:
    """Apply Unicode NFC normalization, safe open-syllable Vietnamese tone-placement
    canonicalization (preserving closed syllables and `qu-` onsets), and whitespace collapse.
    """
    if _is_missing(text):
        return ""
    s = unicodedata.normalize("NFC", str(text))
    s = _VI_TONE_RE.sub(lambda m: _VI_TONE_MAP[m.group(1)], s)
    return re.sub(r"\s+", " ", s).strip()


def vi_syllable_tokenize(text: str) -> list[str]:
    """Tokenize Vietnamese text into lowercased diacritic-preserving syllable/word tokens."""
    if _is_missing(text):
        return []
    # Lowercase before tone canonicalization so ALL-CAPS ("HOÀ") matches title/lower ("hòa")
    norm = normalize_vi(str(text).lower())
    if not norm:
        return []
    return _VI_TOKEN_RE.findall(norm)


def ascii_default_tokenize(text: str) -> list[str]:
    """Standard `rouge_scorer`-equivalent ASCII-only `[a-z0-9]+` tokenizer."""
    if _is_missing(text):
        return []
    return _ASCII_TOKEN_RE.findall(str(text).lower())


def _ngrams(tokens: Sequence[str], n: int) -> Counter:
    if len(tokens) < n:
        return Counter()
    return Counter(tuple(tokens[i : i + n]) for i in range(len(tokens) - n + 1))


def rouge_n_f1(ref_tokens: Sequence[str], pred_tokens: Sequence[str], n: int) -> float:
    """Exact ROUGE-N F1 score on pre-tokenized sequences."""
    ref_ng = _ngrams(ref_tokens, n)
    pred_ng = _ngrams(pred_tokens, n)
    ref_total = sum(ref_ng.values())
    pred_total = sum(pred_ng.values())
    if ref_total == 0 or pred_total == 0:
        return 0.0
    overlap = sum((ref_ng & pred_ng).values())
    if overlap == 0:
        return 0.0
    prec = overlap / pred_total
    rec = overlap / ref_total
    return 2.0 * prec * rec / (prec + rec)


def _lcs_length(a: Sequence[str], b: Sequence[str]) -> int:
    """Space-efficient exact LCS length between two token sequences."""
    if not a or not b:
        return 0
    # Ensure b is the shorter sequence for O(min(m, n)) memory
    if len(a) < len(b):
        a, b = b, a
    prev = [0] * (len(b) + 1)
    for tok_a in a:
        curr = [0] * (len(b) + 1)
        for j, tok_b in enumerate(b, start=1):
            if tok_a == tok_b:
                curr[j] = prev[j - 1] + 1
            else:
                curr[j] = prev[j] if prev[j] >= curr[j - 1] else curr[j - 1]
        prev = curr
    return prev[-1]


def rouge_l_f1(ref_tokens: Sequence[str], pred_tokens: Sequence[str]) -> float:
    """Exact ROUGE-L F1 score on pre-tokenized sequences."""
    if not ref_tokens or not pred_tokens:
        return 0.0
    lcs = _lcs_length(ref_tokens, pred_tokens)
    if lcs == 0:
        return 0.0
    prec = lcs / len(pred_tokens)
    rec = lcs / len(ref_tokens)
    return 2.0 * prec * rec / (prec + rec)


def _compute_rouge_batch(
    refs: Iterable[str],
    preds: Iterable[str],
    tokenizer: Callable[[str], list[str]],
    rouge_types: Sequence[str],
) -> dict[str, list[float]]:
    out: dict[str, list[float]] = {rt: [] for rt in rouge_types}
    for ref, pred in zip(refs, preds):
        r_tok = tokenizer(ref)
        p_tok = tokenizer(pred)
        for rt in rouge_types:
            if rt == "rougeL":
                out[rt].append(rouge_l_f1(r_tok, p_tok))
            elif rt.startswith("rouge") and rt[5:].isdigit():
                out[rt].append(rouge_n_f1(r_tok, p_tok, int(rt[5:])))
            else:
                raise ValueError(f"Unsupported rouge_type: {rt}")
    return out


def rouge_vi_scores(
    refs: Iterable[str],
    preds: Iterable[str],
    rouge_types: Sequence[str] = ("rouge1", "rouge2", "rouge4", "rougeL"),
) -> dict[str, list[float]]:
    """Compute accent-preserving Vietnamese ROUGE F1 scores."""
    return _compute_rouge_batch(refs, preds, vi_syllable_tokenize, rouge_types)


def rouge_default_ascii_scores(
    refs: Iterable[str],
    preds: Iterable[str],
    rouge_types: Sequence[str] = ("rouge1", "rouge2", "rouge4", "rougeL"),
) -> dict[str, list[float]]:
    """Compute standard ASCII `[a-z0-9]+` ROUGE F1 scores for direct benchmarking."""
    return _compute_rouge_batch(refs, preds, ascii_default_tokenize, rouge_types)
