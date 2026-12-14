"""工具调用循环：不认识任何食材，只认识“注册表”。不导入包内别的模块。

run(question, call_model, registry, *, max_steps=6, tool_timeout_s=1.0, identity=None, log=None) -> dict
  call_model(messages) -> 一条回复：{"role": "assistant", "content": ..., "tool_calls": [...]（可选）}
  registry：{工具名: {"fn", "validate", "redact"}}（见 food_coach.tools.make_registry）
  返回：{"answer", "stop_reason", "steps", "trace", "facts"}
  stop_reason 取值：final、max_steps、duplicate_call、tool_timeout

要做到的事（对应闸门要讲的三件事）：模型提议什么、代码负责什么；非法参数在哪拦；超时后谁停止。
逻辑提示见学习仓库 复盘/重写提示.md 的 C1 一节。
"""
import json
import concurrent.futures as cf


# 处理参数，对数字类的处理
def convert_to_float_recursive(value):
    # bool 是 int 的子类，先排除布尔
    if isinstance(value, bool):
        return value
    # 数字：int → float
    if isinstance(value, (int, float)):
        return float(value)
    # 列表：逐项递归
    elif isinstance(value, list):
        return [convert_to_float_recursive(item) for item in value]
    # 字典：递归每一个值，key 保留原样
    elif isinstance(value, dict):
        return {k: convert_to_float_recursive(v) for k, v in value.items()}
    # 其余（字符串、None 等）原样返回
    else:
        return value


def _done(answer, stop_reason, steps, trace, facts):
    return {
        "answer": answer, "stop_reason": stop_reason,
        "steps": steps, "trace": trace, "facts": facts,
    }


def _entry(name, args, identity, outcome, summary):
    """日志里的一条：只记通过校验的字段。"""
    if outcome == 'rejected':
        summary = "参数未通过校验"
    return {"tool": name, "args": args, "identity": identity, "outcome": outcome,
            "summary": str(summary)[:120]}


def _check_tool_info(registry, call):
    # 防止拿不到内容
    func_info = call.get("function", {})
    _name = func_info.get("name", "")
    _args = func_info.get("arguments", "{}")
    # 不在列表的参数移除
    redact = lambda x: {}
    # 在工具列表的，增加参数校验
    if _name in registry:
        redact = registry[_name].get("redact", lambda x: {})
    # 代表原来设置了，但不是函数
    if not callable(redact):
        redact = lambda x: {}
    name_is_valid = _name in registry
    return (_name if name_is_valid else f'未知工具{str(_name)[:100]}',
            _args, redact, name_is_valid)


class ToolTimeout(Exception):
    pass


def _call_with_timeout(fn, args, timeout_s):
    def safe():  # 在线程里先把 fn 自己的异常接住，当作返回值带出来
        try:
            return True, fn(**args)
        except Exception as e:
            return False, e
    
    pool = cf.ThreadPoolExecutor(max_workers=1)
    try:
        ok, value = pool.submit(safe).result(timeout=timeout_s)
    # 工具超时
    except cf.TimeoutError:
        raise ToolTimeout("工具调用超时")
    finally:
        pool.shutdown(wait=False)
    # 没超时，失败了
    if not ok:
        raise value
    # 没超时，成功了
    return value


def run(question, call_model, registry, *, max_steps=6, tool_timeout_s=1.0, identity=None, log=None):
    # 调用方传了一个假值（`0`、`""`），`log or …` 也会替换
    log = log if log is not None else lambda _: None
    message = [{"role": "user", "content": question}]
    # trace是一个列表，记录每一步的工具调用情况；
    # facts是一个列表，记录每个工具调用的结果。
    trace, facts = [], []
    seen = set()  # 执行过的（工具名, 参数）
    for step in range(1, max_steps + 1):
        # 调用模型获得回复
        reply = call_model(message)
        message.append(reply)
        calls = reply.get("tool_calls") or []
        if not isinstance(calls, list):
            calls = []
        # 等价判断的是：`bool(calls) is False`，`if not calls:`
        # Python 假值（`None`、`""`、`0`、`{}`）， 都会成立
        if not calls:
            return _done(reply.get("content"), "final", step, trace, facts)
        
        for call in calls:
            # 1 处理模型提议
            name, _args, redact, valid = _check_tool_info(registry, call)
            try:
                # `loads` 成功只代表：这一段是合法 JSON，**不代表它是对象**。
                args = json.loads(_args)
            # 不只是坏 JSON：超长数字、嵌套太深也会让解析抛异常
            except (ValueError, TypeError, RecursionError):
                args = None
            trace.append({"phase": "propose", "tool": name})
            # 2 代码校验
            if not valid:
                err = f"{name} 不存在"
            elif not isinstance(args, dict):
                err = "参数不是合法的 JSON 对象"
            else:
                check = registry[name]["validate"]
                err = check(args)
            trace.append({"phase": "validate", "tool": name, "ok": err is None})
            
            # 3 校验通过才执行；不通过就把错误当作工具结果
            def record(outcome, summary):
                try:
                    payload = redact(args)
                except Exception:
                    payload = {}
                try:
                    log(_entry(name, payload, identity, outcome, summary))
                except Exception:
                    pass  # 日志的问题不能影响主流程
            
            if err is not None:
                result = {"error": err}
                record("rejected", err)
            else:
                key = (name, json.dumps(convert_to_float_recursive(args), sort_keys=True, ensure_ascii=False))
                if key in seen:
                    record("duplicate_call", "重复调用")
                    return _done(f"重复调用工具{name}", "duplicate_call", step, trace, facts)
                seen.add(key)
                try:
                    result = _call_with_timeout(registry[name]["fn"], args, tool_timeout_s)
                    facts.append(result)
                    trace.append({"phase": "execute", "tool": name, "ok": True})
                    record("ok", json.dumps(result, ensure_ascii=False))
                except ToolTimeout as e:
                    trace.append({"phase": "execute", "tool": name, "ok": False})
                    record("timeout", str(e))
                    return _done(None, "tool_timeout", step, trace, facts)
                except Exception as e:
                    err_name = type(e).__name__
                    result = {"error": f"工具执行失败：{err_name}"}
                    trace.append({"phase": "execute", "tool": name, "ok": False})
                    record("error", err_name)
                    # 4 处理结束，把结果交给模型
            message.append({
                "role": "tool", "tool_call_id": call.get("id", "unknown-id"),
                "content": json.dumps(result, ensure_ascii=False)
            })
            trace.append({"phase": "return", "tool": name})
    return _done(None, "max_steps", max_steps, trace, facts)


__all__ = ["run"]
