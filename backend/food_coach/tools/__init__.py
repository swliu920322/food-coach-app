"""工具：模型能“提议”调用的函数，以及每个工具自己的参数校验。只能导入 data。

目标（逻辑提示见学习仓库 复盘/重写提示.md 的 C1 一节；写之前先别看参考代码）：
  - lookup_food(name, grams)：查一种食材若干克的营养。
  - compute_total(items)：items 是列表，每项恰好有 name 和 grams，合计营养。
  - _check_name(name)、_check_grams(grams)：校验函数，合格返回 None，不合格返回一句固定的短错误（不抄回原始输入）。
  - 每个工具各有 validate(args) -> 错误文字或 None；各有 redact(args)：日志里这个工具的参数怎么脱敏。
  - make_registry()：{工具名: {"fn": 函数, "validate": 校验, "redact": 脱敏}}。
"""
from food_coach.data import ALIASES, FOODS, compute  # noqa: F401  写的时候会用到
import math


def lookup_food(name, grams):
    r = compute([{"name": name, "grams": grams}], FOODS)
    return {"name": name, "grams": grams, **r["total"], "missing": r["missing"]}


def compute_total(items):
    r = compute(items, FOODS)
    return dict(r["total"], missing=r["missing"])


def _check_name(name):
    if not isinstance(name, str):
        return "食材名称必须是字符串"
    if ALIASES.get(name, name) not in FOODS:
        return f"营养库里没有这个食材：{name!r}"
    return None


def _check_grams(grams):
    if isinstance(grams, bool) or not isinstance(grams, (int, float)):
        return "食材重量 grams 必须是数字"
    if not math.isfinite(grams):
        return "食材重量 grams 必须是有限有效的数字"
    if grams <= 0 or grams > 5000:
        return "食材重量 grams 必须大于 0 且不超过 5000"
    return None


def _validate_lookup(args):
    if set(args) != {"name", "grams"}:
        return "参数必须恰好是 name 和 grams"
    errs = [
        _check_name(args["name"]),
        _check_grams(args["grams"]),
    ]
    errs = [e for e in errs if e is not None]
    return "；".join(errs) if errs else None


def _validate_total(args):
    if set(args) != {"items"} or not isinstance(args["items"], list) or not args["items"]:
        return "items 必须是非空列表"
    for item in args["items"]:
        if not isinstance(item, dict) or set(item) != {"name", "grams"}:
            return "items 中的每个元素都必须是包含 name 和 grams 的字典"
        err = _check_name(item["name"]) or _check_grams(item["grams"])
        if err:
            return err
    return None


def make_registry():
    return {
        "lookup_food": {"fn": lookup_food, "validate": _validate_lookup, "redact": redact},
        "compute_total": {"fn": compute_total, "validate": _validate_total, "redact": redact},
    }


# 校验每一项
def _safe_item(item):
    if not isinstance(item, dict):
        return "<invalid>"
    return {
        "name": item.get("name") if _check_name(item.get("name")) is None else "<invalid>",
        "grams": item.get("grams") if _check_grams(item.get("grams")) is None else "<invalid>",
    }


# 校验，可以同时校验单个和多个
def redact(args):
    if not isinstance(args, dict):  # 坏 JSON 时 args 是 None
        return {}
    out = {}
    if "name" in args:
        out["name"] = args["name"] if _check_name(args["name"]) is None else "<invalid>"
    if "grams" in args:
        out["grams"] = args["grams"] if _check_grams(args["grams"]) is None else "<invalid>"
    if "items" in args:
        out["items"] = [_safe_item(i) for i in args["items"]] if isinstance(args["items"], list) else "<invalid>"
    return out


__all__ = ["make_registry"]
