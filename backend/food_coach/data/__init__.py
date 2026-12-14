"""营养库和营养计算（来自第 1 周的学习稿，不是闭卷重写的内容，直接用）。
对外只暴露：NUTRIENTS、ALIASES、FOODS（食物名 → 每百克营养）、compute。
"""
from pathlib import Path

from .nutrition import ALIASES, NUTRIENTS, compute, load_foods

FOODS = load_foods(Path(__file__).parent / "foods.csv")

__all__ = ["ALIASES", "FOODS", "NUTRIENTS", "compute"]
