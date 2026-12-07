"""check_stage.py held to what it is for, on copies of the development stage: the stage as built passes; one that
lists a furcsa or bright form as a voice, or lacks a file of the settings dialog, does not.

    python -m pytest src/platforms/sapi/test/test_check_stage.py
"""
import os
import shutil

import pytest

import check_stage
from harness import STAGE, need_stage


@pytest.fixture
def copy(tmp_path):
    need_stage()
    if os.path.isfile(os.path.join(STAGE, "x64", check_stage.PLUGIN_DLL)):
        pytest.skip("this stage has a plug-in: check_stage.py is run on it with --plugin")
    d = str(tmp_path / "stage")
    shutil.copytree(STAGE, d)
    return d


def test_the_stage_as_built_passes(copy, capsys):
    assert check_stage.main([copy]) == 0
    assert "WRONG" not in capsys.readouterr().out


@pytest.mark.parametrize("form", check_stage.FORMS)
def test_a_form_listed_as_a_voice_is_wrong(copy, form, capsys):
    with open(os.path.join(copy, "voices.txt"), "a", encoding="utf-8", newline="\n") as f:
        f.write("%s\tA form\thu\tEgy forma\t10000\t0\t1\t1\n" % form)
    assert check_stage.main([copy]) == 1
    assert "voices.txt lists %s: a form" % form in capsys.readouterr().out


@pytest.mark.parametrize("name", check_stage.SETTINGS)
def test_a_missing_file_of_the_dialog_is_wrong(copy, name, capsys):
    os.remove(os.path.join(copy, name))
    assert check_stage.main([copy]) == 1
    assert "%s is missing" % name in capsys.readouterr().out
