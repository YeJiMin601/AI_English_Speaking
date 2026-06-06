import asyncio

from backend.app.services import custom_scene


def test_mock_custom_airport_description():
    ctx, used_mock = asyncio.run(
        custom_scene.generate_from_description(
            "我在希思罗机场问路找去纽约的登机口",
            ai_role="",
            user_role="",
        )
    )
    assert used_mock is True
    assert ctx["is_custom"] is True
    assert ctx["variant_id"] == "custom_user"
    assert "机场" in ctx["variant_label_zh"] or "Airport" in ctx["variant_label_en"]
    assert ctx["opening_reply"]
    assert "你的描述" in ctx["scene_description_zh"]


def test_mock_custom_with_explicit_roles():
    ctx, used_mock = asyncio.run(
        custom_scene.generate_from_description(
            "Practice ordering coffee at a small cafe in Paris.",
            ai_role="Barista",
            user_role="Tourist",
        )
    )
    assert used_mock is True
    assert ctx["role_label"] == "Barista"
    assert ctx["user_role_hint"] == "Tourist"


def test_validate_description_rejects_short():
    import pytest

    with pytest.raises(ValueError):
        custom_scene.validate_description("hi")
