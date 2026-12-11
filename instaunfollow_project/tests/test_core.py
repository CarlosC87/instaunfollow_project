from instaunfollow.core.analyzer import find_non_followers, is_incomplete
from instaunfollow.core.parsing import parse_count


def test_non_followers_case_insensitive_and_sorted():
    following = {"Ana", "bob", "Carla", "dave"}
    followers = {"ana", "CARLA"}
    assert find_non_followers(following, followers) == ["bob", "dave"]


def test_non_followers_empty():
    assert find_non_followers([], ["x"]) == []


def test_is_incomplete():
    assert is_incomplete(50, 100, 0.85) is True
    assert is_incomplete(90, 100, 0.85) is False
    assert is_incomplete(10, None) is False


def test_parse_count():
    assert parse_count("1.234 seguidores") == 1234
    assert parse_count("1,234 followers") == 1234
    assert parse_count("12.5K followers") == 12500
    assert parse_count("12,5 mil seguidores") == 12500
    assert parse_count("2M seguidores") == 2_000_000
    assert parse_count("350 seguidos") == 350
    assert parse_count("sin números") is None
