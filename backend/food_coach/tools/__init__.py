"""工具：模型能“提议”调用的函数，以及每个工具自己的参数校验。只能导入 data。

目标（逻辑提示见学习仓库 复盘/重写提示.md 的 C1 一节；写之前先别看参考代码）：
  - lookup_food(name, grams)：查一种食材若干克的营养。
  - compute_total(items)：items 是列表，每项恰好有 name 和 grams，合计营养。
  - _check_name(name)、_check_grams(grams)：校验函数，合格返回 None，不合格返回一句固定的短错误（不抄回原始输入）。
  - 每个工具各有 validate(args) -> 错误文字或 None；各有 redact(args)：日志里这个工具的参数怎么脱敏。
  - make_registry()：{工具名: {"fn": 函数, "validate": 校验, "redact": 脱敏}}。
"""
from food_coach.data import ALIASES, FOODS, compute  # noqa: F401  写的时候会用到


def lookup_food(name, grams):
    raise NotImplementedError


def compute_total(items):
    raise NotImplementedError


def _check_name(name):
    raise NotImplementedError


def _check_grams(grams):
    raise NotImplementedError


def make_registry():
    raise NotImplementedError
