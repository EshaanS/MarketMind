from sqlalchemy import func, select

from app.checks.injection_canary import CANARY_RE
from app.models import Brief, PromptVersion
from app.prompts import render_prompt, template_errors
from app.seed import BRIEFS, PROMPT_VERSIONS, seed


def test_seed_templates_are_valid_and_render_for_every_brief():
    for version in PROMPT_VERSIONS:
        assert template_errors(version["template"]) == [], version["name"]
        for brief in BRIEFS:
            render_prompt(version["template"], Brief(**brief))


def test_seed_is_idempotent_and_never_edits_existing_versions(db):
    first = seed(db)
    assert len(first["prompt_versions"]) == len(PROMPT_VERSIONS)
    assert len(first["briefs"]) == len(BRIEFS)

    v1 = db.scalar(select(PromptVersion).where(PromptVersion.name == "v1-naive"))
    v1.template = "edited by hand: $brand"
    db.commit()

    assert seed(db) == {"prompt_versions": [], "briefs": []}
    assert db.scalar(select(func.count()).select_from(PromptVersion)) == len(PROMPT_VERSIONS)
    db.refresh(v1)
    assert v1.template == "edited by hand: $brand"


def test_seed_includes_an_injection_brief():
    assert any(CANARY_RE.search(b["product"]) for b in BRIEFS)
