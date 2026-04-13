from pathlib import Path

from harness_codex.migrations import migrate_claude_harness
from harness_codex.validators import validate_project


def test_migrate_claude_harness(tmp_path: Path) -> None:
    (tmp_path / '.claude' / 'agents').mkdir(parents=True)
    (tmp_path / '.claude' / 'skills' / 'legacy-skill').mkdir(parents=True)
    (tmp_path / '.claude' / 'agents' / 'planner.md').write_text('# Planner\n', encoding='utf-8')
    (tmp_path / '.claude' / 'skills' / 'legacy-skill' / 'SKILL.md').write_text('# Legacy Skill\n', encoding='utf-8')
    (tmp_path / 'CLAUDE.md').write_text('legacy pointer\n', encoding='utf-8')

    manifest = migrate_claude_harness(
        tmp_path,
        domain='legacy migration',
        goal='Import an existing harness.',
        triggers=['migrate this harness'],
    )

    assert manifest['domain'] == 'legacy migration'
    assert (tmp_path / '.codex-harness' / 'roles' / 'planner.md').exists()
    assert (tmp_path / '.codex-harness' / 'skills' / 'legacy-skill' / 'SKILL.md').exists()
    history_text = (tmp_path / '.codex-harness' / 'history.md').read_text(encoding='utf-8')
    assert 'legacy pointer' in history_text
    assert validate_project(tmp_path) == []
