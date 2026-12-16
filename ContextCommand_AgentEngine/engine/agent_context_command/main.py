"""Actual Atlas Agent Engine LangGraph runtime, pinned to SDK 0.11.4."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Literal, NotRequired
from contextlib import contextmanager
from dotenv import load_dotenv
from pymongo import MongoClient
from agent_engine_sdk_langgraph import App
from agent_engine_runner_shared import get_current_user_id, get_current_execution_id
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, AIMessage
from langgraph.graph import MessagesState, StateGraph, START, END
from langgraph.prebuilt import ToolNode
from .context_service import ContextService
from .data import DEMO_DB, SCENARIOS

load_dotenv()
app = App(app_name="context-command")
IDENTITIES = dict(SCENARIOS.values())
PROMPT = Path(__file__).with_name("SKILLS.md").read_text()
PROMPT += """
You are running in Atlas Agent Engine. The caller's demo actor is set in
runtime context, NOT in tool arguments. Never request, guess, or switch identities.
Always use the appropriate tool before answering member-specific information.
For provider lookup plus copay call both find_providers and get_benefits; use
get_consumer_context for preferences or preferred ZIP. Do not present a closed
or denied tool result as success. A workflow checkpoint from get_memory is not
native semantic memory. To explicitly remember a demo notification preference,
call save_notification_preference with email, sms, or phone; to recall that
preference call recall_notification_preference. They are not CP3 updates.
Do not invent tool calls, source data or memory. Clearly label synthetic data.
"""

@contextmanager
def bound_service():
    # user_id is supplied out-of-band by the trusted local demo client.
    # No identity or DB credentials appear in the function schema or model prompt.
    actor = get_current_user_id()
    if actor not in IDENTITIES:
        raise PermissionError("Unrecognized simulated actor.")
    uri = os.getenv("CONTEXT_ATLAS_URI", "").strip()
    if not uri:
        raise RuntimeError("CONTEXT_ATLAS_URI missing in Agent Engine runtime.")
    with MongoClient(uri, serverSelectionTimeoutMS=5000, connectTimeoutMS=5000,
                     timeoutMS=10000, appname="ContextCommand-AgentEngine") as client:
        svc = ContextService(client[DEMO_DB], actor, IDENTITIES[actor])
        if get_current_execution_id():
            svc.run_id = get_current_execution_id()
        yield svc

def dispatch(name, args=None):
    try:
        with bound_service() as svc:
            result = svc.invoke(name,args)
            result["executionId"] = svc.run_id
            return json.dumps(result,default=str)
    except PermissionError:
        return json.dumps({"ok":False,"error":"Proxy did not provide a recognized demo identity."})
    except Exception as exc:
        return json.dumps({"ok":False,"error":"Atlas tool failed; verify runtime Atlas configuration.",
                           "errorType":type(exc).__name__})

@app.tool(is_local=False)
def get_consumer_context() -> str:
    """Retrieve the authorized consumer preferences and identity context (CP3/EIMP simulation)."""
    return dispatch("get_consumer_context")

@app.tool(is_local=False)
def get_benefits() -> str:
    """Retrieve the current payer's synthetic benefit or eligibility data, including copays when available."""
    return dispatch("get_benefits")

@app.tool(is_local=False)
def find_providers(specialty: Literal["cardiology","primary care"], zip: str) -> str:
    """Find in-network providers for the caller's payer and ZIP, honoring preferences; save an allowed Atlas checkpoint."""
    return dispatch("find_providers",{"specialty":specialty,"zip":zip})

@app.tool(is_local=False)
def get_pharmacy() -> str:
    """Retrieve synthetic refill information; the tool enforces live EPMP delegation scope."""
    return dispatch("get_pharmacy")

@app.tool(is_local=False)
def get_memory() -> str:
    """Retrieve the last authorized provider-search workflow checkpoint from Atlas, not from model chat history."""
    return dispatch("get_memory")

def notification_memory(action, channel=None):
    # Deliberately only an allowlisted nonclinical demo preference.
    # Label includes grant revision, preventing reuse following revocation.
    try:
        with bound_service() as svc:
            grant = svc.grant()
            payer = (svc.member() or {}).get("payer")
            name = "save_notification_preference" if action=="save" else "recall_notification_preference"
            if not grant or "memory" not in grant["scopes"]:
                svc.audit(name,False,"No current memory grant",payer)
                return json.dumps({"ok":False,"error":"Memory access denied"})
            rev=grant["revision"]
            label=f"context-command:{svc.subject}:r{rev}:notification-channel"
            if action=="save":
                if channel not in {"email","sms","phone"}:
                    return json.dumps({"ok":False,"error":"Use email, sms, or phone"})
                saved=app.memory.save_semantic(text=channel,label=label,user_id=svc.actor,
                    visibility="private",upsert=True)
                if not saved.acknowledged:
                    return json.dumps({"ok":False,"error":"Native memory write not acknowledged"})
                result={"notificationPreference":channel,"memoryId":saved.id,"hasEmbedding":saved.has_embedding}
            else:
                fact=app.memory.get_semantic(label,user_id=svc.actor,visibility="private")
                content=(fact.get("text") or fact.get("content")) if isinstance(fact,dict) else getattr(fact,"text",None)
                result={"notificationPreference":content} if content in ("email","sms","phone") else {"status":"No eligible saved preference"}
            latest=svc.grant()
            if not latest or latest["revision"]!=rev or "memory" not in latest["scopes"]:
                svc.audit(name,False,"Consent revision changed",payer,rev)
                return json.dumps({"ok":False,"error":"Memory access denied after consent change"})
            svc.audit(name,True,"Agent Engine native semantic memory operation",payer,rev)
            return json.dumps({"ok":True,"source":"Agent Engine semantic memory","data":result,"executionId":svc.run_id})
    except Exception as exc:
        return json.dumps({"ok":False,"error":"Native semantic memory unavailable; verify Agent Engine memory setup.",
                           "errorType":type(exc).__name__})

@app.tool(is_local=True)
def save_notification_preference(channel: Literal["email","sms","phone"]) -> str:
    """Explicitly remember a synthetic notification preference in Agent Engine native semantic memory, without modifying CP3."""
    return notification_memory("save",channel)

@app.tool(is_local=True)
def recall_notification_preference() -> str:
    """Recall the explicitly saved private notification preference from Agent Engine native semantic memory after a live consent check."""
    return notification_memory("recall")

class ContextState(MessagesState):
    consent_revision: NotRequired[int]

@app.entrypoint
def build_agent():
    key=os.environ.get("LLM_API_KEY")
    if not key:
        raise RuntimeError("Configure LLM_API_KEY in Agent Engine runtime.")
    model=os.environ.get("LLM_MODEL","gpt-5.4-mini")
    runtime_llm=app.llm(ChatOpenAI(model=model,api_key=key,use_responses_api=True,store=False))
    llm=runtime_llm.bind_tools(app.get_tool_schemas())
    def agent_node(state: ContextState):
        # Fail closed at each step before model disclosure, not only in tools.
        # New UI invocation uses a fresh AE session; authoritative lookups remain live.
        try:
            with bound_service() as svc:
                grant=svc.grant()
                if not grant or (state.get("consent_revision") is not None and state["consent_revision"]!=grant["revision"]):
                    svc.audit("request",False,"No active AI/delegation grant",(svc.member() or {}).get("payer"))
                    return {"messages":[AIMessage(content="Access denied by the simulated policy service. No protected context was sent to the model.")]}
        except Exception:
            return {"messages":[AIMessage(content="Context service unavailable or demo identity missing. Request blocked.")]}
        messages=[SystemMessage(content=PROMPT)]+list(state["messages"])
        response=llm.invoke(messages)
        # Do not release final response after the grant changes during inference.
        try:
            with bound_service() as svc:
                latest=svc.grant()
                if not latest or latest["revision"]!=grant["revision"]:
                    return {"messages":[AIMessage(content="Access denied: consent changed during execution.")]}
        except Exception:
            return {"messages":[AIMessage(content="Consent could not be revalidated. Request blocked.")]}
        return {"messages":[response],"consent_revision":grant["revision"]}
    def should_continue(state: MessagesState):
        return "tools" if getattr(state["messages"][-1],"tool_calls",None) else "end"
    builder=StateGraph(ContextState)
    builder.add_node("agent",agent_node)
    builder.add_node("tools",ToolNode(app.get_tools()))
    builder.add_edge(START,"agent")
    builder.add_conditional_edges("agent",should_continue,{"tools":"tools","end":END})
    builder.add_edge("tools","agent")
    return builder.compile(checkpointer=app.checkpointer())

if __name__=="__main__":
    app.run()
