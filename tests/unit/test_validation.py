from pathlib import Path

from harness_codex.generators.bootstrap import bootstrap_project
from harness_codex.validators import validate_project


def test_validation_reports_missing_pointer(tmp_path: Path) -> None:
    bootstrap_project(
        tmp_path,
        domain='qa checks',
        goal='Validate structure.',
        triggers=['audit this harness'],
    )
    (tmp_path / 'AGENTS.md').write_text('# AGENTS\n', encoding='utf-8')

    errors = validate_project(tmp_path)
    assert any('AGENTS.md does not point' in error for error in errors)
