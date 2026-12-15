"""Decoding-pattern rule for string encryption (no tuned parameters).

A string-encryption detection of the ensemble is kept only if the method's
bytecode (javap-style text, one instruction per line) contains at least one of:

  decoder_call          a string constant (ldc) followed within four
                        instructions by an invokestatic that takes a String
                        and returns a String
  numeric_decoder_call  an invokestatic with only numeric arguments that
                        returns a String
  string_table_read     a read from a static String[] field (getstatic
                        followed by aaload)
  xor_array_string      a String built from an array with xor

Calls into the Java and Android framework (java/, javax/, dalvik/, android/
except android/support/) and Kotlin's intrinsic and text helpers
(kotlin/jvm/internal/Intrinsics, kotlin/text/) do not count.

Usage:  from se_rule import decoding_pattern; decoding_pattern(text) -> "" or pattern name
"""
from __future__ import annotations

import re

__version__ = "1.0.0"

_OWN = r"(?!(java|javax|dalvik)/|android/(?!support/)|kotlin/(jvm/internal/Intrinsics|text/))"
_DECODER = re.compile(r"invokestatic # // Method " + _OWN + r"[^\n]*:\([^)]*Ljava/lang/String;[^)]*\)Ljava/lang/String;")
_NUMERIC = re.compile(r"invokestatic # // Method " + _OWN + r"[^\n]*:\([IJSBC]+\)Ljava/lang/String;")
_TABLE = re.compile(r"getstatic # // Field [^\n]*:\[Ljava/lang/String;\s*\n(?:[^\n]*\n){0,3}?\s*aaload", re.S)
_LDC = re.compile(r"\s*ldc(?:_w)? # // String ")
_HEADER = ("-----", "===", "Class:", "public", "private", "protected", "static", "Code:", "Exception", "from")
_STRING_FROM_ARRAY = ("class java/lang/String\n", "String.valueOf:([C)", 'String."<init>":([C', 'String."<init>":([B')


def _xor_array_string(text: str) -> bool:
    return ("ixor" in text and any(x in text for x in ("i2c", "castore", "bastore"))
            and any(x in text for x in _STRING_FROM_ARRAY))


def decoding_pattern(text: str, window: int = 4) -> str:
    lines = [x for x in text.splitlines() if x.strip() and not x.startswith(_HEADER)]
    for i, line in enumerate(lines):
        if _LDC.match(line) and any(_DECODER.search(y) for y in lines[i + 1:i + 1 + window]):
            return "decoder_call"
    if _NUMERIC.search(text):
        return "numeric_decoder_call"
    if _TABLE.search(text):
        return "string_table_read"
    if _xor_array_string(text):
        return "xor_array_string"
    return ""
