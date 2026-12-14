"""工具参数校验：合格返回 None，不合格返回一句错误。先让这些变绿，再写循环。"""
import pytest

from food_coach import tools

BAD_GRAMS = ["100", None, True, -1, 0, float("nan"), float("inf"), 10**9]   # 前两种会让程序崩，后六种会被悄悄算出数字


def validate(args):
    return tools.make_registry()["lookup_food"]["validate"](args)


@pytest.mark.parametrize("g", BAD_GRAMS)
def test_bad_grams_are_rejected_before_running(g):
    assert validate({"name": "鸡蛋", "grams": g}) is not None


@pytest.mark.parametrize("g", [100, 100.0, 0.5])
def test_good_grams_pass(g):
    assert validate({"name": "鸡蛋", "grams": g}) is None


def test_unknown_food_and_wrong_keys_are_rejected():
    assert validate({"name": "不存在的菜", "grams": 100}) is not None
    assert validate({"name": "鸡蛋", "grams": 100, "extra": 1}) is not None
    assert validate({"name": "鸡蛋"}) is not None
