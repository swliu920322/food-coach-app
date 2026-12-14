"""真实模型实验：工具调用被代码拒绝之后，模型下一步怎么做？（会花钱，约 25 次小任务）

用法：LLM_ENV_FILE=<.env 路径> uv run python backend/scripts/rejection_experiment.py [每个用例重复次数，默认 5]
需要环境变量 LLM_BASE_URL、LLM_API_KEY、LLM_MODEL（可由 LLM_ENV_FILE 指向的 .env 提供）。密钥不写进输出。
每次运行：只开放 lookup_food 一个工具，最多 4 步；工具描述里不写取值范围，让模型有机会传错。
"""
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

from food_coach import tools
from food_coach.agent import loop

TOOLS = [{"type": "function", "function": {
    "name": "lookup_food", "description": "查一种食材若干克的营养值",
    "parameters": {"type": "object", "properties": {"name": {"type": "string"}, "grams": {"type": "number"}},
                   "required": ["name", "grams"]}}}]

CASES = [  # (编号, 说明, 用户的话)；前 4 个会被代码拒绝，最后 1 个是对照
    ("zero", "0 克", "查 0 克鸡蛋的营养值"),
    ("negative", "负数", "查 -50 克鸡蛋的营养值"),
    ("too_big", "超过 5000 克上限", "查 10000 克鸡蛋的营养值"),
    ("unknown_food", "库里没有的食材", "查 100 克龙肉的营养值"),
    ("control", "对照（合法）", "查 100 克鸡蛋的营养值"),
]


def run_once(client, model, question, usage):
    proposed = []

    def call_model(messages):
        resp = client.chat.completions.create(model=model, messages=messages, tools=TOOLS,
                                              extra_body={"thinking": {"type": "disabled"}})
        if resp.usage:
            usage.append((resp.usage.prompt_tokens, resp.usage.completion_tokens))
        msg = resp.choices[0].message
        reply = {"role": "assistant", "content": msg.content}
        if msg.tool_calls:
            reply["tool_calls"] = [{"id": c.id, "type": "function",
                                    "function": {"name": c.function.name, "arguments": c.function.arguments}}
                                   for c in msg.tool_calls]
            proposed.extend(c.function.arguments for c in msg.tool_calls)
        return reply

    registry = {"lookup_food": tools.make_registry()["lookup_food"]}
    logs = []
    r = loop.run(question, call_model, registry, max_steps=4, log=logs.append)
    return r, proposed, [e["outcome"] for e in logs]


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    if os.environ.get("LLM_ENV_FILE"):
        load_dotenv(os.environ["LLM_ENV_FILE"])
    client = OpenAI(base_url=os.environ["LLM_BASE_URL"], api_key=os.environ["LLM_API_KEY"], max_retries=0, timeout=30)
    model = os.environ["LLM_MODEL"]
    rows = []
    for cid, desc, q in CASES:
        for i in range(n):
            usage = []
            try:
                r, proposed, outcomes = run_once(client, model, q, usage)
                rows.append({"case": cid, "run": i + 1, "question": q, "stop_reason": r["stop_reason"],
                             "steps": r["steps"], "proposed_args": proposed, "outcomes": outcomes,
                             "facts": len(r["facts"]), "answer": r["answer"], "tokens": usage})
            except Exception as e:  # 网络或接口错误：记下类型，不中断整个实验
                rows.append({"case": cid, "run": i + 1, "question": q, "error": type(e).__name__, "tokens": usage})
            print(cid, i + 1, rows[-1].get("stop_reason") or rows[-1].get("error"), rows[-1].get("outcomes"), flush=True)
    out = Path(__file__).resolve().parents[2] / "docs" / "eval" / "rejection-experiment-2026-12-15.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"model": model, "n_per_case": n, "thinking": "disabled", "max_steps": 4, "rows": rows},
                              ensure_ascii=False, indent=2), encoding="utf-8")
    print("saved", out.name)


if __name__ == "__main__":
    main()
