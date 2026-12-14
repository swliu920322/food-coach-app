"""测试用的小工具：按剧本回话的假模型。"""
import json


def call(name, args, cid="c1"):
    """模型回复：请求调用一个工具。"""
    a = args if isinstance(args, str) else json.dumps(args, ensure_ascii=False)
    return {"role": "assistant", "content": None,
            "tool_calls": [{"id": cid, "type": "function", "function": {"name": name, "arguments": a}}]}


def say(text):
    """模型回复：直接给出最终回答。"""
    return {"role": "assistant", "content": text}


class Fake:
    """按剧本依次回复的假模型；记下每次收到的消息，用来检查回传了什么。"""

    def __init__(self, script):
        self.script, self.seen = list(script), []

    def __call__(self, messages):
        self.seen.append(json.loads(json.dumps(messages, default=str)))
        return self.script.pop(0)


def probe(fn=None):
    """一个会数“被真正执行了几次”的假工具；用来证明被拒的调用没有执行。"""
    box = {"n": 0}

    def f(**kw):
        box["n"] += 1
        return fn(**kw) if fn else {"ok": True}

    registry = {"probe": {"fn": f, "validate": lambda a: None if set(a) == {"x"} else "参数必须恰好是 x"}}
    return registry, box
