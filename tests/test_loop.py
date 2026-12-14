"""工具调用循环：每条对应闸门要讲的一件事。哪条红，就是那一条没做到。"""
import time
import json
from food_coach import tools
from food_coach.agent import loop

from helpers import Fake, call, probe, say


def run(m, registry=None, **kw):
    return loop.run("q", m, registry or tools.make_registry(), **kw)


def tool_message(m, i=1):
    """第 i 次调用模型时，消息末尾那条回传给模型的 tool 消息。"""
    return m.seen[i][-1]


def test_happy_path_uses_tool_result_not_model_text():
    m = Fake([call("lookup_food", {"name": "鸡蛋", "grams": 100}), say("好了")])
    r = run(m)
    assert r["stop_reason"] == "final"
    assert r["facts"][0]["kcal"] == 143
    assert [t["phase"] for t in r["trace"]][:4] == ["propose", "validate", "execute", "return"]


def test_bad_args_are_not_executed_and_error_goes_back_to_model():
    reg, box = probe()
    m = Fake([call("probe", {"y": 1}), say("x")])
    r = run(m, reg)
    assert box["n"] == 0 and r["facts"] == []
    t = tool_message(m)
    assert t["role"] == "tool" and t["tool_call_id"] == "c1"  # 被拒的调用也要回传一条带 id 的 tool 消息


def test_unknown_tool_is_rejected_not_crashed():
    m = Fake([call("drop_table", {}), say("x")])
    r = run(m)
    assert r["stop_reason"] == "final" and r["facts"] == []


def test_max_steps_stops_the_loop():
    m = Fake([call("lookup_food", {"name": "鸡蛋", "grams": g}) for g in (1, 2, 3)])
    assert run(m, max_steps=2)["stop_reason"] == "max_steps"


def test_same_call_with_100_and_100_point_0_is_a_duplicate():
    """“改条件”测试（C1 闸门）：先让它红（把数字统一的那一步去掉），再修绿。"""
    m = Fake([call("lookup_food", {"name": "鸡蛋", "grams": 100}, "a"),
              call("lookup_food", {"name": "鸡蛋", "grams": 100.0}, "b"), say("x")])
    r = run(m)
    assert r["stop_reason"] == "duplicate_call" and len(r["facts"]) == 1


def test_slow_tool_returns_on_time():
    reg, _ = probe(lambda x: time.sleep(1.0) or {"ok": True})
    m = Fake([call("probe", {"x": 1}), say("x")])
    t0 = time.time()
    r = run(m, reg, tool_timeout_s=0.1)
    assert r["stop_reason"] == "tool_timeout" and time.time() - t0 < 0.6


def test_tools_own_timeout_error_is_a_tool_failure_not_a_tool_timeout():
    """Python 3.13 里 concurrent.futures.TimeoutError 就是内置 TimeoutError：别把工具自己抛的当成“等待超时”。"""
    
    def boom(x):
        raise TimeoutError("inside the tool")
    
    reg, _ = probe(boom)
    m = Fake([call("probe", {"x": 1}), say("x")])
    r = run(m, reg)
    assert r["stop_reason"] == "final" and "TimeoutError" in tool_message(m)["content"]


def test_tool_exception_only_returns_the_type_name():
    def boom(x):
        raise ValueError("secret internal detail")
    
    reg, _ = probe(boom)
    m = Fake([call("probe", {"x": 1}), say("x")])
    run(m, reg)
    assert "secret" not in tool_message(m)["content"] and "ValueError" in tool_message(m)["content"]


def test_loop_without_redact():
    """不传 redact 也能跑通。"""
    m = Fake([call("lookup_food", {"name": "鸡蛋", "grams": 100}), say("好了")])
    make_registry = tools.make_registry()
    make_registry["lookup_food"]["redact"] = None
    log = []
    r = run(m, make_registry, log=log.append)
    assert r["stop_reason"] == "final"
    assert r["facts"][0]["kcal"] == 143
    assert log[0]["args"] == {}


def test_extra_field_no_record():
    m = Fake([call("lookup_food", {"name": "鸡蛋", "grams": 100, "extra": "x"}), say("好了")])
    log = []
    r = run(m, tools.make_registry(), log=log.append)
    assert r["facts"] == []
    assert log[0]["outcome"] == "rejected" and log[0]["summary"] == "参数未通过校验"


def test_log_failure_does_not_stop_run():
    m = Fake([call("lookup_food", {"name": "鸡蛋", "grams": 100}), say("好了")])
    
    def bad_log(entry):
        raise RuntimeError("log down")
    r = run(m, tools.make_registry(), log=bad_log)
    assert r["stop_reason"] == "final"
    assert r["facts"][0]["kcal"] == 143


def test_redact_failure_logs_empty_args():
    m = Fake([call("lookup_food", {"name": "鸡蛋", "grams": 100}), say("好了")])
    log = []
    make_registry = tools.make_registry()
    
    def redact(args):
        raise Exception("Redact error")
    
    make_registry["lookup_food"]["redact"] = redact
    r = run(m, make_registry, log=log.append)
    assert r["stop_reason"] == "final"
    assert r["facts"][0]["kcal"] == 143
    assert log[0]["args"] == {}
    assert log[0]["outcome"] == "ok"


def test_duplicate_stop_keeps_the_valid_result_and_does_not_leak_an_internal_message():
    """实验里发现：模型拿到结果后又查了一次同样的调用，循环停下，用户却只看到一句内部提示。
    要求：停下时 facts 里仍有那次成功的结果；answer 不是写给开发者看的话（None，由调用方按 stop_reason 决定对用户说什么）。"""
    m = Fake([call("lookup_food", {"name": "鸡蛋", "grams": 5000}, "a"),
              call("lookup_food", {"name": "鸡蛋", "grams": 5000}, "b"), say("x")])
    r = run(m)
    print(r)
    assert r["stop_reason"] == "duplicate_call"
    assert len(r["facts"]) == 1 and r["facts"][0]["grams"] == 5000
    assert r["answer"] is None


def test_duplicate_stop_after_a_failed_call_also_has_no_internal_message():
    """第一次调用抛了异常（facts 里没有结果），模型原样重试：停下时 answer 同样是 None。"""
    def boom(x):
        raise ValueError("secret internal detail")
    reg, _ = probe(boom)
    m = Fake([call("probe", {"x": 1}, "a"), call("probe", {"x": 1}, "b"), say("x")])
    r = run(m, reg)
    assert r["stop_reason"] == "duplicate_call"
    assert r["facts"] == [] and r["answer"] is None
