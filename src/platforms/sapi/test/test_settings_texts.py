"""The settings dialog's texts, read from the files: English in settings.ps1's $T, Hungarian in settings.hu.txt.

A fork of ssi263-speech's sapi/test_mnemonics.py, which holds one lesson: two controls with one access key, and
Alt and that letter goes to the first of them in the Tab key's order -- there it was Unregister, announced as
Check for updates.

The checks:
  - each access key (the letter after an "&") is its own, in each language, and is a plain ASCII letter;
  - the two languages have the same keys, and a text's {0} and {1} are the same in both;
  - a control with an access key in English has one in Hungarian;
  - settings.ps1 is plain ASCII (Windows PowerShell reads a script without a byte order mark in the system's code
    page), and settings.hu.txt is UTF-8 that Hungarian letters survive;
  - the control: a text given the key of another must be found.

    python -m pytest src/platforms/sapi/test/test_settings_texts.py
"""
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
SAPI = os.path.dirname(HERE)


def english():
    """{key: text} of settings.ps1's $T = @{ ... }."""
    with open(os.path.join(SAPI, "settings.ps1"), "rb") as f:
        raw = f.read()
    assert all(b < 128 for b in raw), "settings.ps1 has a byte outside ASCII"
    block = re.search(r"^\$T = @\{\r?\n(.*?)^\}", raw.decode("ascii"), re.S | re.M).group(1)
    out = {}
    for line in block.splitlines():
        m = re.match(r"\s*([A-Za-z0-9_]+) = '(.*)'\s*$", line)
        assert m, "a line of $T that is not key = 'text': %r" % line
        out[m.group(1)] = m.group(2).replace("''", "'")
    return out


def hungarian():
    """{key: text} of settings.hu.txt, read as settings.ps1's Read-Texts reads it."""
    with open(os.path.join(SAPI, "settings.hu.txt"), "rb") as f:
        raw = f.read()
    assert not raw.startswith(b"\xef\xbb\xbf")
    out = {}
    for line in raw.decode("utf-8").splitlines():
        m = re.match(r"\s*([A-Za-z0-9_]+)\s*=\s?(.*)$", line)
        if m:
            assert m.group(1) not in out, "%s twice" % m.group(1)
            out[m.group(1)] = m.group(2).rstrip()
    return out


def access_keys(texts):
    """{letter: [the keys of the texts that have it]}."""
    out = {}
    for key, text in texts.items():
        m = re.search(r"&(.)", text.replace("&&", ""))
        if m:
            out.setdefault(m.group(1).lower(), []).append(key)
    return out


def twice(texts):
    return {k: v for k, v in access_keys(texts).items() if len(v) > 1}


def test_each_access_key_is_its_own_in_both_languages():
    for texts in (english(), hungarian()):
        keys = access_keys(texts)
        assert len(keys) == 8, keys                              # the list, three buttons, four settings
        assert not twice(texts), twice(texts)
        assert all(re.fullmatch(r"[a-z]", k) for k in keys), "an access key that is not a plain letter: %s" % sorted(keys)


def test_the_two_languages_say_the_same_things():
    en, hu = english(), hungarian()
    assert set(en) == set(hu), (sorted(set(en) - set(hu)), sorted(set(hu) - set(en)))
    for key in en:
        assert hu[key].strip(), key
        assert sorted(re.findall(r"\{\d\}", en[key])) == sorted(re.findall(r"\{\d\}", hu[key])), key
        assert ("&" in en[key]) == ("&" in hu[key]), key
    # the Hungarian is Hungarian: its own letters came through the file
    assert hu["sound_name"] == "Hangzás" and hu["intonation_name"] == "Hanglejtés"
    assert hu["sound_2"] == "Fényes, tükörképekkel (48 kHz, kísérleti)"
    assert sum(1 for k in en if en[k] != hu[k]) >= len(en) - 3   # all but the product's name and a pattern


def test_a_key_given_twice_is_found():
    """The control: Unregister with Register's key."""
    en = english()
    en["unregister"] = "Un&register"
    assert sorted(twice(en)) == ["r"]
    hu = hungarian()
    hu["intonation"] = "&Hanglejtés"
    assert sorted(twice(hu)) == ["h"]
