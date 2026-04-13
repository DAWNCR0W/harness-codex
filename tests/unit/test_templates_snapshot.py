from pathlib import Path

from harness_codex.generators.templates import default_roles, render_orchestrator_markdown, render_role_markdown


def test_role_template_matches_snapshot() -> None:
    role = default_roles('code review')[0]
    rendered = render_role_markdown(role, 'code review', 'Review the checkout flow.').strip()
    snapshot = Path('tests/snapshots/analyst-role.md').read_text(encoding='utf-8').strip()
    assert rendered == snapshot


def test_orchestrator_template_matches_snapshot() -> None:
    roles = default_roles('code review')
    rendered = render_orchestrator_markdown(
        'code review',
        'Review the checkout flow.',
        roles,
        default_execution_mode='virtual-team',
        patterns=['pipeline', 'producer-reviewer'],
    ).strip()
    snapshot = Path('tests/snapshots/code-review-orchestrator.md').read_text(encoding='utf-8').strip()
    assert rendered == snapshot
