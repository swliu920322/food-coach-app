# food-coach

做饭记录和营养问答的后端：一句话进来，模型只提议，代码校验，用户确认之后才写库。

**状态（2026-12-12）：刚初始化，只有模块骨架，还没有功能。** 每块功能在学习阶段通过验收之后，才在这里闭卷重写进来；README 里的每一项都以“真实 / 仿真 / 未验证”标注，没做的就写没做。

## 真实 / 仿真 / 未验证

| 仿真（替身，不是真的） | 真实（真的跑过） | 未验证（还不知道） |
|---|---|---|
| 目前没有可运行的功能 | 暂无 | 真实模型在口语输入下的表现；线上部署、回滚、真实用户和流量 |

## 复跑

```bash
uv sync                # 按 uv.lock 建 .venv，并把项目装成可编辑模式（相当于 pip install -e .）
uv run pytest -q       # 不用设 PYTHONPATH
# 没有 uv 也行：python -m venv .venv && . .venv/bin/activate && pip install -e . pytest && pytest -q
```

## 结构

```
pyproject.toml / uv.lock   依赖和打包（两个都要提交；锁文件让别人装出同样的版本）
backend/food_coach/   data · tools · agent · rag · evals · models · parsing · confirm · api
backend/scripts/      命令行脚本
backend/migrations/   数据库迁移
tests/                你自己写的测试（CI 跑的就是它）
docs/                 验收记录、评测、决策记录、失败案例、周报链接
                      design.md：产品与设计说明（场景、六步流程、数据取舍、接口、现状对照）；docs/archive/ 是 2026-11-29 的原始需求和设计文档（md）
```

## 来源与署名

学习阶段使用了一份学习计划提供的起点代码和验收测试（不在本仓库里）。本仓库里的代码是每块通过验收之后凭记忆重写的；写完一块，会在 `docs/verification.md` 记下当时的验收命令和通过数。

## English summary

Backend for a cooking-log and nutrition Q&A app. The model only proposes; code validates and executes; a write requires explicit user confirmation. Work in progress, not yet functional. Each module is rewritten here from memory after passing its acceptance gate in a separate learning repo; what is real, simulated or unverified is stated explicitly.
