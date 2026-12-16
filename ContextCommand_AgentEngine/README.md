# ContextCommand

MongoDB Atlas + Atlas Agent Engine + OpenAI | UHG frontier AI context-layer demonstration

This is a **new Agent Engine application**, not the standalone OpenAI demo. The Streamlit app is a thin local demo client. Actual LangGraph agent execution, tool registration, model calls, durable checkpointer and semantic memory use Atlas Agent Engine SDK 0.11.4. No fallback to direct OpenAI calls is provided.

## Start here

1. Read [AGENT_ENGINE_SETUP.md](AGENT_ENGINE_SETUP.md) and register the separate `context-command` workspace. Start its local engine.
2. From this directory, set up the UI:

```bash
python3.10 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
streamlit run app.py --server.address 127.0.0.1
```

3. Paste the same demo Atlas URI supplied to the runtime in the masked sidebar field. Connect, then seed.
4. Verify the Agent Engine endpoint (default `http://127.0.0.1:8100/invoke`). Select an identity and run an example.

The OpenAI API key is configured **in Agent Engine**, not in Streamlit or the agent prompt. Native memory additionally requires a Voyage API key. The UI only retains its Atlas credential in its current session; the local runtime uses a private, gitignored `engine/.env` as described in the setup guide. The ZIP contains no credentials. Use synthetic data exclusively.

## Architecture

```text
Streamlit (Python 3.10)           Agent Engine context-command
   identity selector ─── /invoke ──> Orchestration Engine
   chat + execution ID                │
                                      ▼
                              Agent Runtime (LangGraph)
                              app.llm(OpenAI)
                              SKILLS.md + checkpointer
                                      │
                 ┌────────────────────┴───────────────────┐
                 ▼                                        ▼
         Tool sandbox                              Native memory
         governed context service                  app.memory
                 │                                        │
                 └────────────────────┬───────────────────┘
                                      ▼
                                MongoDB Atlas
               CP3 / EPMP / EIMP / payer / agent state / audit
```

CP3, EPMP, EIMP, UHG domain APIs, payer routing, and identity are **simulated** using Atlas collections; there are no real UHG integrations. The context tools are actual Agent Engine registered Python tools, not deployed MCP servers. Skills are instructional text, not authorization. Consent is checked in the runtime and each tool. User IDs are supplied by a trusted local demo selector, not real authentication. This is not production authorization or a PHI-safe application.

## Live demo sequence

| Step | Identity | Prompt or action | Show |
| --- | --- | --- | --- |
| 1 | Member · UHC | Find an in-network cardiologist accepting new patients and tell me my copay. | Actual agent execution ID; context, benefit and provider tool audits; Atlas workflow checkpoint. |
| 2 | Same member | Start new conversation, then ask what specialty and ZIP you searched for earlier. | Fresh engine session, result from durable Atlas data rather than the old conversation. |
| 3 | Same member | Remember my notification preference is email. | Native Agent Engine semantic memory call and audit (requires memory service + Voyage). |
| 4 | Same member | Start new conversation, then ask what notification preference you asked to remember. | New session, native semantic memory lookup. |
| 5 | Caregiver | Ask for pharmacy refill information. | Scope denied, despite identity relationship. |
| 6 | Caregiver | Ask for benefits; then revoke caregiver consent and ask again. | Active grant allows benefits; revoked grant blocks future requests; no protected context goes to model on preflight denial. |
| 7 | Member · other payer | Repeat cardiology question. | Same skills, different payer-specific route and data. |
| 8 | Member · eligibility-only payer | Ask for benefits or provider search. | X12 eligibility simulation; unsupported provider search denied. |

The audit trace is looked up by the real returned execution ID, never generated from guessed tool calls. An empty trace is reported explicitly. The engine's native memory and conversation/checkpoint logs may retain synthetic history; revision-scoped explicit memory retrieval does not constitute deletion upon revocation. Do not expose the local OE or Streamlit to untrusted callers.

## Collections

- `eimp_members`: canonical member mapping
- `cp3_preferences`: consumer topics and preferences
- `epmp_grants`: actor–member relationship, delegation scopes, revision, expiry
- `payer_config`: capability and route per payer
- `benefits`, `providers`, `pharmacy`: simulated domain services
- `agent_memory`: minimal workflow checkpoint, actor/member/payer/revision-scoped, 7-day TTL
- `audit_events`: tool decision + execution correlation, 30-day TTL

Agent Engine additionally manages its own checkpoint, orchestration and memory collections, scoped through a fresh project/workspace. Do not delete them or use the Pharma Stockout project.

## Files

- `app.py`, `engine_client.py`: Streamlit + OE invocation client.
- `engine/agent.yaml`, `engine/dev.yaml`, `engine/pyproject.toml`: independent Agent Engine workspace.
- `engine/agent_context_command/main.py`: actual SDK App, registered tools, graph, native memory.
- `engine/agent_context_command/SKILLS.md`: bundled capability instructions.
- `data.py`, `context_service.py`: UI fixture/inspection logic shared with runtime copy.
- `tests/`: mocked client transport and deterministic consent/payer/memory tests.

```bash
python -m unittest discover -s tests -v
```

No real runtime, credentials, or Atlas connection was available to the author for end-to-end validation. The setup uses the documented local dev configuration and pinned SDK request/tool interfaces. Verify the actual service URLs and make the first live run before presenting.

### Verification performed

- Nine local consent, payer, checkpoint, and invocation-client tests passed.
- Streamlit test client opened, connected to a mocked MongoDB, seeded fixtures, and displayed a mocked engine response without exceptions.
- Installed the actual pinned Agent Engine SDK 0.11.4 and confirmed registration of all seven tools; compiled the LangGraph via the SDK entrypoint lifecycle using an in-memory test checkpointer and a dummy key. No external LLM call or memory operation was performed.
