from backend.app.services.spoken_text import sanitize_for_speech


def test_strips_inline_latex_dollars():
    raw = (
        "It's convex because the constraints become linear—specifically, "
        "$ p_k g_{kk} \\geq \\bar{\\gamma}_k \\left( \\sum_{j\\neq k} p_j g_{kj} + \\sigma^2 \\right) $, "
        "which is affine in $p$."
    )
    clean = sanitize_for_speech(raw)
    assert "$" not in clean
    assert "dollar" not in clean.lower()
    assert "convex" in clean.lower()
    assert "affine" in clean.lower()


def test_strips_block_math():
    clean = sanitize_for_speech("See $$\\frac{a}{b}$$ here.")
    assert "$" not in clean
    assert "here" in clean


def test_plain_text_unchanged():
    text = "SINR is signal power divided by interference plus noise."
    assert sanitize_for_speech(text) == text


def test_empty_input():
    assert sanitize_for_speech("") == ""
    assert sanitize_for_speech("   ") == ""
