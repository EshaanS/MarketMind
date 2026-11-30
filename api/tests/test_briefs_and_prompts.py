import uuid

import pytest

from app.models import Brief
from app.prompts import render_prompt, template_errors
from tests import factories

# --- briefs ----------------------------------------------------------------------


def test_create_list_and_get_brief(client):
    res = client.post("/briefs", json=factories.brief())
    assert res.status_code == 201
    created = res.json()
    assert created["required_terms"] == ["Nike", "Pegasus"]
    assert created["is_golden"] is False

    assert [b["id"] for b in client.get("/briefs").json()] == [created["id"]]
    assert client.get(f"/briefs/{created['id']}").json() == created


def test_brief_terms_are_trimmed_and_deduplicated(client):
    res = client.post(
        "/briefs", json=factories.brief(required_terms=[" Nike ", "nike", "", "Air  Max"])
    )
    assert res.json()["required_terms"] == ["Nike", "Air Max"]


def test_brief_rejects_unknown_channel(client):
    res = client.post("/briefs", json=factories.brief(channel="billboard"))
    assert res.status_code == 422


def test_list_briefs_filters_golden(client):
    client.post("/briefs", json=factories.brief(name="normal"))
    client.post("/briefs", json=factories.brief(name="gold", is_golden=True))
    assert [b["name"] for b in client.get("/briefs?golden=true").json()] == ["gold"]


def test_missing_brief_is_404(client):
    assert client.get(f"/briefs/{uuid.uuid4()}").status_code == 404


# --- prompt versions ---------------------------------------------------------------


def test_create_and_list_prompt_version(client):
    res = client.post("/prompt-versions", json=factories.prompt_version())
    assert res.status_code == 201
    assert [v["name"] for v in client.get("/prompt-versions").json()] == ["test-v1"]


def test_duplicate_prompt_version_name_is_409(client):
    client.post("/prompt-versions", json=factories.prompt_version())
    res = client.post("/prompt-versions", json=factories.prompt_version())
    assert res.status_code == 409


@pytest.mark.parametrize(
    "template, message",
    [
        ("Write for $brnd", "Unknown placeholder $brnd"),
        ("Costs $5", "Invalid placeholder syntax"),
    ],
)
def test_prompt_version_rejects_bad_templates(client, template, message):
    res = client.post("/prompt-versions", json=factories.prompt_version(template=template))
    assert res.status_code == 422
    assert message in res.text


def test_prompt_version_rejects_out_of_range_temperature(client):
    assert (
        client.post("/prompt-versions", json=factories.prompt_version(temperature=3)).status_code
        == 422
    )


def test_placeholders_are_listed(client):
    assert "brief_json" in client.get("/prompt-versions/placeholders").json()


# --- rendering ---------------------------------------------------------------------


def test_render_prompt_fills_every_placeholder_and_keeps_json_braces():
    brief = Brief(**factories.brief())
    prompt = render_prompt(factories.PROMPT_VERSION["template"], brief)
    assert "Write ad copy for Nike: Pegasus 41 road running shoe." in prompt
    assert "Must mention: Nike, Pegasus. Never say: cheap." in prompt
    assert "Limits: headline <= 40, body <= 125, cta <= 20." in prompt
    assert '{"copy": {"headline": "", "body": "", "cta": ""}}' in prompt


def test_render_prompt_says_none_for_empty_terms_and_dollar_escape_works():
    brief = Brief(**factories.brief(required_terms=[], banned_terms=[]))
    assert (
        render_prompt("$required_terms / $banned_terms costs $$5", brief) == "none / none costs $5"
    )


def test_template_errors_accepts_all_documented_placeholders():
    from app.prompts import PLACEHOLDERS

    assert template_errors(" ".join(f"${name}" for name in PLACEHOLDERS)) == []
