from instaunfollow.storage.history import History
from instaunfollow.storage.whitelist import Whitelist


def test_whitelist_persists_and_is_case_insensitive(tmp_path):
    path = tmp_path / "wl.json"
    wl = Whitelist(path)
    wl.add(["Ana", "BOB"])
    assert "ana" in wl and "Bob" in wl
    assert Whitelist(path).all() == ["ana", "bob"]
    wl.remove(["ANA"])
    assert Whitelist(path).all() == ["bob"]


def test_history_writes_header_once(tmp_path):
    path = tmp_path / "h.csv"
    h = History(path)
    h.record("yo", "a")
    h.record("yo", "b")
    lines = path.read_text(encoding="utf-8").splitlines()
    assert lines[0].startswith("fecha") and len(lines) == 3
