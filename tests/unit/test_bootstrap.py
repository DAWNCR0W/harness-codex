from pathlib import Path

from harness_codex.generators.bootstrap import bootstrap_project
from harness_codex.validators import validate_project


def test_bootstrap_creates_manifest_and_pointer(tmp_path: Path) -> None:
    manifest = bootstrap_project(
        tmp_path,
        domain='research automation',
        goal='Create a reusable research harness.',
        triggers=['build a harness', 'audit this harness'],
    )

    assert manifest['domain'] == 'research automation'
    assert (tmp_path / '.codex-harness' / 'manifest.json').exists()
    assert (tmp_path / '.codex-harness' / 'roles' / 'analyst.md').exists()
    assert (tmp_path / '.codex-harness' / 'skills' / 'domain-analysis' / 'SKILL.md').exists()
    assert (tmp_path / '.codex-harness' / 'orchestrators' / 'research-automation-orchestrator.md').exists()

    agents_text = (tmp_path / 'AGENTS.md').read_text(encoding='utf-8')
    assert '.codex-harness/manifest.json' in agents_text
    assert 'harness-codex' in agents_text

    assert validate_project(tmp_path) == []
