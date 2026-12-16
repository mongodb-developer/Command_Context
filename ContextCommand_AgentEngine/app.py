import base64
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import streamlit as st
from pymongo import MongoClient
from data import DEMO_DB, SCENARIOS, seed
from context_service import ContextService, set_caregiver_consent
from engine_client import invoke_engine, DEFAULT_URL

st.set_page_config(page_title="ContextCommand", page_icon="🌿", layout="wide")

ASSETS = Path(__file__).parent / "assets"

def data_uri(name, mime):
    content = base64.b64encode((ASSETS / name).read_bytes()).decode()
    return f"data:{mime};base64,{content}"

FONT = data_uri("LexendDeca.ttf", "font/ttf")
st.markdown(f"""
<style>
@font-face {{font-family: Lexend Deca; src: url('{FONT}') format('truetype'); font-weight: 100 900; font-display: swap;}}
html, body, [data-testid="stAppViewContainer"], [data-testid="stHeader"],
[data-testid="stSidebar"], [data-testid="stApp"], .stApp {{
  background: #000!important; color:#fff!important;
}}
html, body, .stApp, h1, h2, h3, h4, h5, h6, p, label, button,
[data-testid="stMarkdownContainer"], [data-testid="stMetricLabel"] {{
  font-family:'Lexend Deca',sans-serif!important;
  font-weight:400!important;
}}
[data-testid="stHeader"] {{background:transparent!important}}
[data-testid="stMainBlockContainer"], .block-container {{padding-top:2.3rem;max-width:1440px}}
[data-testid="stSidebar"] {{border-right:1px solid #252525}}
[data-testid="stSidebar"] [data-testid="stSidebarContent"] {{background:#000}}
h1 {{font-size:1.95rem!important; font-weight:400!important; letter-spacing:-.04em!important; color:#fff!important; margin-bottom:.2rem!important;}}
h2, h3 {{font-size:1.05rem!important; font-weight:400!important; letter-spacing:.005em; color:#fff!important}}
p, label, small, [data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p {{color:#fff!important}}
[data-testid="stMetric"] {{background:#000;border:1px solid #303030;padding:16px;border-radius:8px}}
[data-testid="stMetricValue"], [data-testid="stMetricValue"] * {{color:#00ED64!important; font-size:1.4rem!important;font-weight:400!important}}
[data-testid="stChatMessage"] {{background:#090909;border:1px solid #252525;border-radius:9px}}
[data-testid="stCode"], [data-testid="stCode"] pre, [data-testid="stCode"] code,
[data-testid="stCode"] span, pre, code, [data-testid="stJson"], [data-testid="stJson"] * {{
  background:#0A0A0A!important;color:#00ED64!important;
}}
[data-testid="stCode"] code, [data-testid="stCode"] code *, pre, code {{
  font-family: ui-monospace,SFMono-Regular,Consolas,monospace!important;font-size:.81rem!important;
}}
[data-baseweb="input"],[data-baseweb="select"]>div,[data-baseweb="textarea"] {{
  background:#090909!important; border-color:#353535!important;
}}
input, textarea, [data-baseweb="select"] [role="combobox"] {{color:#fff!important}}
[data-testid="stButton"] button {{border:1px solid #373737;background:#090909;color:#fff;font-weight:400;}}
[data-testid="stButton"] button:hover {{border-color:#00ED64;color:#fff}}
[data-testid="stButton"] button[kind="primary"] {{background:#101A14!important;border-color:#00ED64!important;color:#fff!important;}}
[data-testid="stButton"] button[kind="primary"] p {{color:#fff!important}}
[data-testid="stExpander"] details {{border-color:#303030;background:#000}}
[data-testid="stAlert"] {{border:1px solid #383838;background:#080808;}}
.brand-row {{display:flex;align-items:center;gap:34px;flex-wrap:wrap;padding:3px 0 20px;border-bottom:1px solid #262626;margin-bottom:19px}}
.brand {{display:flex;align-items:center;gap:9px;color:white;font-family:'Lexend Deca',sans-serif;font-size:17px;letter-spacing:-.035em;}}
.brand img {{height:27px;width:27px;object-fit:contain}}
.brand.engine img {{height:29px;width:29px}}
.brand .secondary {{font-size:10px;letter-spacing:0;color:#fff;opacity:.75;margin-left:2px}}
.subtle-label {{font-family:'Lexend Deca',sans-serif;font-size:.78rem;letter-spacing:.025em;color:#fff;opacity:.89}}
</style>
""", unsafe_allow_html=True)

st.markdown(f"""
<div class="brand-row">
  <div class="brand"><img src="{data_uri('openai.svg','image/svg+xml')}" alt="OpenAI">OpenAI</div>
  <div class="brand"><img src="{data_uri('mongodb.svg','image/svg+xml')}" alt="MongoDB">MongoDB</div>
  <div class="brand engine"><img src="{data_uri('agent-engine.svg','image/svg+xml')}" alt="Pink leaf">Agent Engine</div>
</div>
""",unsafe_allow_html=True)

st.title("ContextCommand")
st.caption("Enterprise context, consent & memory · MongoDB Atlas + Agent Engine + OpenAI")
st.caption("Synthetic data only. Simulated identity and payer capabilities.")

def json_data(value):
    st.code(json.dumps(value,ensure_ascii=False,indent=2,default=str),language=None)

def clear_connection():
    client=st.session_state.pop("atlas_client",None)
    if client is not None:
        client.close()
    for key in ("connection_digest","binding","chat","trace","engine_result"):
        st.session_state.pop(key,None)

def clear_credentials():
    clear_connection()
    st.session_state["atlas_uri"]=""

# No shared application cache, local secrets file, environment-variable credentials,
# or database persistence for credentials. Widget and client state live in the
# current Streamlit session's memory only.
with st.sidebar:
    st.header("Connections")
    uri=st.text_input("MongoDB Atlas URI",type="password",key="atlas_uri",placeholder="mongodb+srv://")
    endpoint=st.text_input("Agent Engine endpoint",value=DEFAULT_URL)
    st.caption("Atlas URI stays in this UI session. OpenAI and Voyage keys are configured in the separate engine runtime (see setup guide).")
    digest=hashlib.sha256(uri.encode()).hexdigest() if uri else None
    if st.session_state.get("connection_digest") and st.session_state["connection_digest"]!=digest:
        clear_connection()
    if st.button("Connect to Atlas",use_container_width=True,disabled=not uri):
        clear_connection()
        candidate=None
        try:
            candidate=MongoClient(uri,serverSelectionTimeoutMS=8000)
            candidate.admin.command("ping")
            st.session_state["atlas_client"]=candidate
            st.session_state["connection_digest"]=digest
        except Exception:
            if candidate is not None:
                candidate.close()
            st.error("Atlas connection failed. Check credentials and network access.")
    st.button("Clear credentials",use_container_width=True,on_click=clear_credentials)
    connected=st.session_state.get("atlas_client") is not None and st.session_state.get("connection_digest")==digest
    st.caption("Database: "+DEMO_DB)
    if connected:
        st.success("Atlas connected")
        db=st.session_state["atlas_client"][DEMO_DB]
        if st.button("Seed synthetic demo data",use_container_width=True):
            p=st.progress(0,text="Seeding")
            try:
                seed(db,lambda ratio,label:p.progress(ratio,text=label))
                st.success("Fixtures and indexes ready.")
            except Exception:
                st.error("Seed failed. Verify write and index permissions.")
        st.divider()
        st.subheader("Identity & delegation")
        scenario=st.selectbox("Simulated authenticated identity",list(SCENARIOS))
        actor,subject=SCENARIOS[scenario]
        service=ContextService(db,actor,subject)
        if service.member():
            caregiver=db.epmp_grants.find_one({"_id":"ACT-200:EID-100"})
            if caregiver:
                if caregiver["active"]:
                    if st.button("Revoke caregiver consent",use_container_width=True):
                        set_caregiver_consent(db,False)
                        st.rerun()
                else:
                    if st.button("Restore caregiver consent",use_container_width=True):
                        set_caregiver_consent(db,True)
                        st.rerun()
            if st.button("Start new conversation",use_container_width=True):
                st.session_state.pop("chat",None)
                st.session_state.pop("trace",None)
                st.session_state.pop("engine_result",None)
                st.rerun()
            st.caption("New chat clears the transcript; eligible Atlas memory survives.")

if not connected:
    st.info("Start context-command using the setup guide, then connect to Atlas and seed the synthetic data.")
    st.markdown("### Runtime architecture")
    a,b,c=st.columns(3)
    a.metric("Frontier model","OpenAI")
    b.metric("Context & memory","MongoDB Atlas")
    c.metric("Target runtime","Agent Engine")
    st.caption("Every assistant request goes through the separate context-command runtime. No direct model or local tool fallback.")
    st.stop()
if not service.member():
    st.info("Click Seed synthetic demo data in the sidebar to initialize the isolated demo database.")
    st.stop()

grant=service.grant()
route=service.route()
# A changed connection, actor, subject or consent revision starts a fresh local transcript.
binding=(digest,actor,subject,grant["revision"] if grant else None,endpoint)
if st.session_state.get("binding")!=binding:
    st.session_state["binding"]=binding
    st.session_state["chat"]=[]
    st.session_state["trace"]=[]
    st.session_state.pop("engine_result",None)
st.session_state.setdefault("chat",[])
st.session_state.setdefault("trace",[])

cols=st.columns(3)
cols[0].metric("Consent","Active" if grant else "Denied")
cols[1].metric("Payer",route["name"].replace(" (synthetic)","") if route and grant else "Restricted")
cols[2].metric("Route",route["path"].split(" — ")[0] if route and grant else "Restricted")
st.divider()
left,right=st.columns([1.55,1],gap="large")
with left:
    st.subheader("Member experience")
    samples=["Find an in-network cardiologist accepting new patients and tell me my copay.",
             "Can I see my pharmacy refill information?",
             "What specialty and ZIP did I search for earlier?",
             "How do I prefer to receive communications?",
             "Remember my notification preference is email.",
             "What notification preference did I ask you to remember?"]
    question=st.selectbox("Demo prompts",samples)
    launch=st.button("Run example",type="primary",disabled=not endpoint,use_container_width=True)
    for message in st.session_state.chat:
        with st.chat_message(message["role"]):
            st.write(message["content"])
    typed=st.chat_input("Ask about your synthetic healthcare context",disabled=not endpoint)
    prompt=question if launch else typed
    if prompt:
        with st.chat_message("user"):
            st.write(prompt)
        st.session_state.chat.append({"role":"user","content":prompt})
        with st.chat_message("assistant"):
            with st.spinner("Invoking context-command in Agent Engine…"):
                st.session_state["trace"]=[]
                st.session_state.pop("engine_result",None)
                try:
                    result=invoke_engine(prompt,actor,endpoint)
                    st.session_state["engine_result"]=result
                    if result["completed"]:
                        answer=result["text"]
                    else:
                        answer=f'Agent Engine did not confirm completion ({result["status"]}). Inspect the runtime logs.'
                    if result["execution_id"]:
                        st.session_state["trace"]=list(db.audit_events.find(
                            {"runId":result["execution_id"],"actor":actor,"subject":subject},
                            {"_id":0,"expiresAt":0}).sort("at",1))
                except Exception as exc:
                    answer=f"Engine request failed ({type(exc).__name__}). Check runtime status and Atlas configuration. No fallback was used."
            st.write(answer)
        st.session_state.chat.append({"role":"assistant","content":answer})
    if st.session_state.get("engine_result"):
        result=st.session_state["engine_result"]
        with st.expander("Agent Engine execution",expanded=True):
            json_data({k:result.get(k) for k in ("status","execution_id","session_id")})
with right:
    st.subheader("Atlas context inspector")
    st.caption("Operator view · synthetic data, not exposed wholesale to the model")
    if grant:
        json_data({"relationship":grant["relationship"],"consentRevision":grant["revision"],"scopes":grant["scopes"]})
        mem=db.agent_memory.find_one({"actor":actor,"subject":subject,"payer":service.member()["payer"],
            "consentRevision":grant["revision"],"expiresAt":{"$gt":datetime.now(timezone.utc)}},
            {"_id":0,"lastSpecialty":1,"lastZip":1}) if "memory" in grant["scopes"] else None
        with st.expander("Atlas workflow checkpoint",expanded=True):
            json_data(mem or {"status":"No eligible checkpoint"})
    else:
        st.error("No active grant. Protected context withheld.")
    st.subheader("Tool execution trace")
    if st.session_state.trace:
        for event in st.session_state.trace:
            (st.success if event["allowed"] else st.error)(f'{event["tool"]} · {event["reason"]}')
        with st.expander("Trace JSON",expanded=True):
            json_data(st.session_state.trace)
    else:
        st.caption("No correlated audit events found for this execution. Check the engine runtime URI and execution logs." if st.session_state.get("engine_result") else "Run a prompt to see server-side decisions.")
    with st.expander("MongoDB collections"):
        json_data({name:db[name].count_documents({}) for name in sorted(db.list_collection_names())})
    with st.expander("Persistent audit events"):
        events=list(db.audit_events.find({"actor":actor,"subject":subject},
            {"_id":0,"tool":1,"allowed":1,"reason":1,"payer":1,"at":1}).sort("at",-1).limit(10))
        json_data(events)
