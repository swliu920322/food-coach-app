"""工具调用循环：不认识任何食材，只认识“注册表”。不导入包内别的模块。

run(question, call_model, registry, *, max_steps=6, tool_timeout_s=1.0, identity=None, log=None) -> dict
  call_model(messages) -> 一条回复：{"role": "assistant", "content": ..., "tool_calls": [...]（可选）}
  registry：{工具名: {"fn", "validate", "redact"}}（见 food_coach.tools.make_registry）
  返回：{"answer", "stop_reason", "steps", "trace", "facts"}
  stop_reason 取值：final、max_steps、duplicate_call、tool_timeout

要做到的事（对应闸门要讲的三件事）：模型提议什么、代码负责什么；非法参数在哪拦；超时后谁停止。
逻辑提示见学习仓库 复盘/重写提示.md 的 C1 一节。
"""


def _done(answer, stop_reason, steps, trace, facts):
    raise NotImplementedError


def _entry(name, args, identity, outcome, summary):
    """日志里的一条：只记通过校验的字段。"""
    raise NotImplementedError


def run(question, call_model, registry, *, max_steps=6, tool_timeout_s=1.0, identity=None, log=None):
    raise NotImplementedError
