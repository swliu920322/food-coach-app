"""营养计算（学习稿拷来的部分）：这一块不是闭卷重写的内容，测试只用来确认拷对了。"""
from food_coach.data import FOODS, compute


def test_basic_total():
    r = compute([{"name": "鸡蛋", "grams": 100}], FOODS)
    assert r["total"]["protein"] == 12.6 and r["total"]["kcal"] == 143


def test_alias_and_portion():
    r = compute([{"name": "西红柿", "grams": 200}, {"name": "鸡蛋", "count": 2, "unit": "个"}], FOODS)
    assert r["total"]["kcal"] == round(200 / 100 * 18 + 100 / 100 * 143, 2)


def test_missing_is_reported_not_zero():
    r = compute([{"name": "木耳", "grams": 30}], FOODS)
    assert r["missing"] == {"iron": ["木耳"]}      # 缺数据要单独报告，不能当 0 悄悄算进去


def test_unknown_food():
    r = compute([{"name": "不存在的菜", "grams": 100}], FOODS)
    assert r["unknown_foods"] == ["不存在的菜"]
