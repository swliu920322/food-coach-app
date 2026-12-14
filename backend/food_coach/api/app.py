"""食养教练的 HTTP 入口（C1：从学习稿拷来，不要求闭卷重写）。
现在只有三个接口：GET /health、GET /v1/records/{id}（身份检查，别人的和不存在的都回 404）、GET /v1/lookup（用写死剧本的假模型走一遍工具循环）。
启动：uv run uvicorn food_coach.api.app:app --reload，然后打开 http://127.0.0.1:8000/docs 点着试。
数据都在内存里；令牌 token-a、token-b 是写死的测试值。
"""
import json
from fastapi import Depends, FastAPI, Header, HTTPException
from typing import Any, Callable, TypedDict
from food_coach import tools
from food_coach.agent import loop

app = FastAPI(title="食养教练（示例）")

TOKENS = {"token-a": "A", "token-b": "B"}  # 令牌 -> 身份


def current_identity(authorization: str | None = Header(default=None)):
  if not authorization or not authorization.startswith('Bearer '):
    raise HTTPException(401, "缺少令牌")
  identity = TOKENS.get(authorization.removeprefix("Bearer "))
  if identity is None:
    raise HTTPException(status_code=401, detail="令牌无效")
  return identity


class Content(TypedDict):
  owner: str
  text: str


RECORDS: dict[str, Content] = {}  # 记录 id -> {"owner": 身份, "text": 内容}


@app.get("/health")
def health():
  return {"ok": True}


#
def get_record_for(identity, record_id):
  rec = RECORDS.get(record_id)
  if rec is None or rec["owner"] != identity:
    return None
  return rec["text"]

@app.get("/v1/records/{record_id}")
def get_record(record_id: str, identity: str = Depends(current_identity)):
  text = get_record_for(identity, record_id)
  if text is None:
    raise HTTPException(404, "没有这条记录")
  return {"id": record_id, "text": text}

UNITS = {"kcal": "千卡", "protein": "克", "iron": "毫克", "calcium": "毫克"}

# 查询食材跟重量?name, grams
@app.get("/v1/lookup")
def lookup(name: str, grams: str, identity = Depends(current_identity)):
  try:
    g = json.loads(grams)
  except (ValueError, RecursionError):
    g = grams # 不是数字就原样交给校验去拒绝
  arguments=json.dumps({"name": name, "grams": g}, ensure_ascii=False)
  script = [{
    "role": "assistant", "content": None,
     "tool_calls": [{
       "id": "c1", "type": "function", "function": {
         "name": "lookup_food", "arguments": arguments
       }
     }],
    },
    { "role": "assistant", "content": '已查询'}
  ]
  r = loop.run(f"查{name} {grams} 克", lambda _: script.pop(0), tools.make_registry(), identity=identity)
  return {**r, "units": UNITS, "basis": f"数值按 {grams} 克食材计算(营养库按每 100 克存储)" if r["facts"] else "没有计算"}
