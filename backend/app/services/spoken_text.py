"""Normalize assistant text for display and TTS (no LaTeX / dollar signs)."""

import re

# Display math / LaTeX delimiters
_INLINE_MATH = re.compile(r"\$([^$]+)\$")
_BLOCK_MATH = re.compile(r"\$\$([^$]+)\$\$", re.DOTALL)
_BACKSLASH_CMD = re.compile(r"\\[a-zA-Z]+")
_LATEX_BRACES = re.compile(r"[{}]")
_SUBSCRIPT = re.compile(r"_\{([^}]*)\}|_(\w)")
_SUPERSCRIPT = re.compile(r"\^\{([^}]*)\}|\^(\w)")
_LEFT_RIGHT = re.compile(r"\\left|\\right")
_NEQ = re.compile(r"\\neq|≠")
_GEQ = re.compile(r"\\geq|≥")
_LEQ = re.compile(r"\\leq|≤")
_SUM = re.compile(r"\\sum")
_SIGMA = re.compile(r"\\sigma|σ")
_GAMMA = re.compile(r"\\bar\{\\gamma\}|\\gamma|γ")
_MULTIPLE_SPACES = re.compile(r"\s+")


def _replace_math_block(match: re.Match[str]) -> str:
    inner = (match.group(1) or "").strip()
    if not inner:
        return ""
    return _plain_math_fragment(inner)


def _plain_math_fragment(text: str) -> str:
    t = text
    t = _SUM.sub("the sum of", t)
    t = _SIGMA.sub("sigma squared", t)
    t = _GAMMA.sub("gamma", t)
    t = _GEQ.sub(" is at least ", t)
    t = _LEQ.sub(" is at most ", t)
    t = _NEQ.sub(" is not equal to ", t)
    t = _LEFT_RIGHT.sub("", t)
    t = _BACKSLASH_CMD.sub("", t)
    t = _SUBSCRIPT.sub(lambda m: f" sub {m.group(1) or m.group(2)}", t)
    t = _SUPERSCRIPT.sub(lambda m: f" to the {m.group(1) or m.group(2)}", t)
    t = _LATEX_BRACES.sub(" ", t)
    t = t.replace("\\", " ")
    return t.strip()


def sanitize_for_speech(text: str) -> str:
    """
    Strip LaTeX/markdown math so TTS does not read 'dollar' and transcripts stay readable.
    """
    if not text:
        return ""

    out = text
    out = _BLOCK_MATH.sub(lambda m: _replace_math_block(m), out)
    out = _INLINE_MATH.sub(lambda m: _replace_math_block(m), out)
    out = out.replace("$", "")
    out = _BACKSLASH_CMD.sub("", out)
    out = _SUBSCRIPT.sub(lambda m: f" sub {m.group(1) or m.group(2)}", out)
    out = _SUPERSCRIPT.sub(lambda m: f" to the {m.group(1) or m.group(2)}", out)
    out = _LATEX_BRACES.sub(" ", out)
    out = out.replace("\\", " ")
    out = _MULTIPLE_SPACES.sub(" ", out)
    return out.strip()
