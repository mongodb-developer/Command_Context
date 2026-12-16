"""Streamlit -> local Agent Engine OE. Never calls OpenAI or executes tools locally."""
import json
import uuid
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

DEFAULT_URL="http://127.0.0.1:8100/invoke"

def normalize_response(payload, execution_id=None):
    if not isinstance(payload,dict):
        raise ValueError("Unexpected Agent Engine JSON envelope.")
    status=str(payload.get("status","")).lower()
    execution_id=payload.get("execution_id") or execution_id
    if payload.get("success") is False or status not in ("completed","success","succeeded"):
        return {"completed":False,"text":"","status":status or "unconfirmed","execution_id":execution_id,"raw":payload}
    value=payload.get("response")
    if value is None:
        value=payload.get("result")
    if value is None:
        raise ValueError("Completion returned no answer.")
    if isinstance(value,dict) and "messages" in value:
        msgs=value["messages"]
        value=next((m.get("content") for m in reversed(msgs) if isinstance(m,dict) and m.get("type",m.get("role")) in ("ai","assistant")),value)
    if isinstance(value,list):
        parts=[x.get("text","") for x in value if isinstance(x,dict) and x.get("type") in ("text","output_text")]
        value="".join(parts) if parts else value
    return {"completed":True,"text":value if isinstance(value,str) else json.dumps(value,default=str),
            "status":status,"execution_id":execution_id,"raw":payload}

def invoke_engine(message, actor, endpoint=DEFAULT_URL, timeout=180):
    # This is explicitly a localhost-only synthetic demo. Do not use with PHI.
    url=urlsplit(endpoint)
    if url.scheme!="http" or url.hostname not in ("localhost","127.0.0.1","::1") or url.username or url.password or url.query or url.fragment:
        raise ValueError("Use the local Agent Engine OE HTTP endpoint.")
    # Agent Engine 0.11.4 InvokeRequest schema (OE): out-of-band user_id, new session.
    # No Atlas URI, OpenAI key, or policy identity injected into natural language.
    session_id=str(uuid.uuid4())
    body={"message":message,"user_id":actor,"session_id":session_id,"wait":True}
    req=Request(endpoint,data=json.dumps(body).encode(),headers={"Content-Type":"application/json","Accept":"application/json"},method="POST")
    try:
        with urlopen(req,timeout=timeout) as response:
            payload=json.loads(response.read(2_000_000))
            result=normalize_response(payload,response.headers.get("X-Execution-ID"))
            result["session_id"]=payload.get("session_id") or session_id
            return result
    except HTTPError as exc:
        raise RuntimeError(f"Agent Engine returned HTTP {exc.code}. Check OE status and logs.") from None
    except (URLError,TimeoutError):
        raise RuntimeError("Agent Engine connection failed or timed out. Verify dev status; do not retry until the prior execution is confirmed.") from None
