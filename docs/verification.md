# 验收记录

每个闸门在学习仓库里跑的验收命令、通过数和日期。**陌生人不能复跑这些命令**（验收套件在学习仓库里），所以这里只是记录，不是证明；能复跑的是 `tests/`。

| 日期 | 块 | 命令 | 结果 | 备注 |
|---|---|---|---|---|
| 2026-12-15 | C1（data / tools / agent） | `PYTHONPATH=food-coach-app/backend WEEK2_DIR=$PWD/起点代码/adapters python -m pytest -q 起点代码/week2_acceptance`（在学习仓库根目录） | 29 passed | 重写时看过参考实现，闸门按“能讲、能改变体”判断；app 自己的 `uv run pytest -q` 是 31 passed；GitHub CI 在 `a2260f2` 成功 |
