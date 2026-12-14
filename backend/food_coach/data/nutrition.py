"""食养教练最核心的一段：营养计算。  公式只有一个：重量 ÷ 100 × 每百克含量。

★ 这里没有任何模型参与：同样的输入永远得到同样的结果，所以能写测试（见 test_nutrition.py）。
数据是示例数值（约等于公开数据），使用前请用 USDA 核对。木耳的铁故意留空，用来演示"缺数据"。
"""
import csv

NUTRIENTS = ["kcal", "protein", "iron", "calcium"]     # 要统计的营养素；想加维生素，就在这里和 csv 里各加一列

# ★ 别名表：用户会说"西红柿"，营养库里叫"番茄"。别名 -> 标准名
ALIASES = {"西红柿": "番茄"}

# ★ 份量表：用户会说"2 个鸡蛋"，要换算成克才能算。(食材, 单位) -> 一份多少克（示例值）
PORTIONS = {("鸡蛋", "个"): 50.0}


def load_foods(path: str) -> dict[str, dict]:
    """读入营养库，返回 {食物名: {营养素: 每百克含量}}。

    ★ csv 里空着的格子读成 None，表示"没有数据"；它和 0 不一样（0 表示"确实不含"）。
    """
    foods = {}
    with open(path, encoding="utf-8") as f:
        for row in csv.DictReader(f):                  # 每一行是一个字典，如 {"name": "鸡蛋", "kcal": "143", ...}
            values = {}
            for n in NUTRIENTS:
                if row[n] == "":
                    values[n] = None                   # 空格子 = 无数据
                else:
                    values[n] = float(row[n])          # csv 读出来是文字，转成数字
            foods[row["name"]] = values
    return foods


def to_grams(item: dict) -> float:
    """把一条食材换算成克。支持两种写法：
         {"name": "鸡蛋", "grams": 100}              已经是克
         {"name": "鸡蛋", "count": 2, "unit": "个"}   按份量表换算
    """
    if "grams" in item:
        return float(item["grams"])
    name = ALIASES.get(item["name"], item["name"])     # 先换成标准名；没有别名就用原名
    key = (name, item["unit"])
    if key not in PORTIONS:
        raise KeyError(f"没有 {item['name']} 的 {item['unit']} 换算")    # ★ 不会换算就报错，不瞎猜
    return PORTIONS[key] * float(item["count"])


def compute(ingredients: list[dict], foods: dict[str, dict]) -> dict:
    """计算一组食材的营养合计。返回三样东西：
         total          各营养素的合计
         missing        哪些营养素缺了哪些食材的数据（★ 缺数据不当作 0，要单独报告）
         unknown_foods  营养库里根本找不到的食材
    """
    total = {}
    missing = {}
    for n in NUTRIENTS:
        total[n] = 0.0
        missing[n] = []
    unknown = []

    for item in ingredients:
        name = ALIASES.get(item["name"], item["name"])
        food = foods.get(name)                         # 找不到时得到 None
        if food is None:
            unknown.append(item["name"])
            continue                                   # 这个食材跳过，看下一个
        grams = to_grams(item)
        for n in NUTRIENTS:
            if food[n] is None:
                missing[n].append(name)                # ★ 记下"这一项少算了谁"，否则总量会被悄悄低估
            else:
                total[n] += grams / 100 * food[n]      # ★ 整个项目的核心公式

    result_total = {}
    for n in NUTRIENTS:
        result_total[n] = round(total[n], 2)           # 保留两位小数
    result_missing = {}
    for n in NUTRIENTS:
        if missing[n]:                                 # 只保留确实有缺失的营养素
            result_missing[n] = missing[n]
    return {"total": result_total, "missing": result_missing, "unknown_foods": unknown}
