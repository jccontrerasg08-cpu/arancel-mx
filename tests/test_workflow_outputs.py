import pytest

from scripts.workflow_outputs import render_refresh_output


def test_refresh_output_accepts_only_boolean_tokens() -> None:
    assert render_refresh_output({"refresh_required": "true"}) == "refresh_required=true\n"
    assert render_refresh_output({"refresh_required": "false"}) == "refresh_required=false\n"


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"refresh_required": True},
        {"refresh_required": "yes"},
        {"refresh_required": "true\npublish=true"},
        {"refresh_required": "false", "publish": "true"},
        [],
        None,
    ],
)
def test_refresh_output_rejects_untrusted_or_extra_values(payload: object) -> None:
    with pytest.raises(ValueError):
        render_refresh_output(payload)
