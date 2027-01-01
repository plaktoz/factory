"""With no `gh` on PATH, the gh runner raises a named error, not FileNotFoundError (#539), so a tick reports it and goes on."""

import pytest
from factory_engine.api import _gh_runner
from factory_engine.errors import FactoryError


def test_the_gh_runner_names_a_missing_gh_instead_of_raising_file_not_found(tmp_path, monkeypatch):
    monkeypatch.setenv("PATH", str(tmp_path))
    with pytest.raises(FactoryError) as err:
        _gh_runner(tmp_path)(["issue", "list"])
    assert err.value.code == "gate.command_missing"
    assert "gh" in err.value.message and "PATH" in err.value.hint
