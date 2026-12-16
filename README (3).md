<p align="center">
  <img src="ContextCommand_AgentEngine/assets/openai.svg" alt="OpenAI" height="26" align="middle"/> &nbsp; OpenAI &nbsp;&nbsp;&nbsp;
  <img src="ContextCommand_AgentEngine/assets/mongodb.svg" alt="MongoDB" height="26" align="middle"/> &nbsp; MongoDB &nbsp;&nbsp;&nbsp;
  <img src="ContextCommand_AgentEngine/assets/agent-engine.svg" alt="Atlas Agent Engine — pink leaf" height="26" align="middle"/> &nbsp; Agent Engine
</p>

<h1 align="center">ContextCommand</h1>

<p align="center">
  <strong>Governed context. Durable agent memory. Real-time consent.</strong>
</p>

<p align="center">
  <img alt="Atlas Agent Engine SDK 0.11.4" src="https://img.shields.io/badge/Agent_Engine_SDK-0.11.4-FF5CA8?style=flat-square&labelColor=101010"/>
  <img alt="Agent Engine CLI 0.1.115" src="https://img.shields.io/badge/CLI-0.1.115-FF5CA8?style=flat-square&labelColor=101010"/>
  <img alt="MongoDB Atlas" src="https://img.shields.io/badge/MongoDB-Atlas-00ED64?style=flat-square&logo=mongodb&logoColor=00ED64&labelColor=101010"/>
  <img alt="LangGraph" src="https://img.shields.io/badge/Framework-LangGraph-00ED64?style=flat-square&labelColor=101010"/>
  <img alt="Python 3.10 UI" src="https://img.shields.io/badge/Streamlit-Python_3.10-FFFFFF?style=flat-square&labelColor=101010"/>
</p>

---

ContextCommand demonstrates how MongoDB Atlas and Atlas Agent Engine provide governed, durable agent memory. A caregiver can ask a question, have the agent retain the relevant context, and retrieve it in a new conversation. Once consent is revoked, the agent can no longer retrieve that information through the governed workflow, even though the memory may still exist in MongoDB.

This demonstrates how enterprise AI can maintain context across sessions while enforcing live authorization, delegation, and consent policies.

<p align="center">
  <img src="contextcommand-consent-denied.webp" alt="ContextCommand live demonstration: revoked caregiver consent blocks access to previously remembered context, with Agent Engine execution ID and MongoDB audit trace" width="100%"/>
</p>

*Live demo: consent has been revoked. Agent Engine completes the request with an authorization denial, the context inspector withholds protected data, and the audit trace records the denied request. A completed execution is not the same thing as granted access.*

## Why ContextCommand?

Frontier models can reason over instructions and call tools, but an enterprise context layer must answer a different set of questions:

- Who is making the request, and on whose behalf?
- What capabilities can this person or agent access?
- Which member, payer, and delegation relationship apply?
- What context should survive a conversation?
- What happens when permission changes after memory has been saved?

ContextCommand separates the agent's reasoning from persistent context and policy enforcement. A skills file tells the model which tools to use; the trusted application logic determines what each tool is allowed to return. The model cannot choose an identity or authorize its own access.

## Architecture

```mermaid
flowchart TB
    UI["Streamlit<br/>Member or caregiver experience"]
    OE["Atlas Agent Engine<br/>Orchestration Engine"]
    AER["LangGraph Agent Runtime<br/>Skills + durable workflow"]
    LLM["OpenAI<br/>GPT-5.4-mini"]
    POLICY["Live identity, consent<br/>and scope checks"]
    TOOLS["Registered capability tools<br/>Context · Benefits · Providers · Pharmacy"]
    MEMORY["Native Agent Engine<br/>Semantic Memory"]
    ATLAS[("MongoDB Atlas<br/>Context · Delegation · Payer configuration<br/>Workflow checkpoints · Audit events")]
    VOYAGE["Voyage-4-large<br/>1,024-dimensional embeddings"]
    UI -->|"POST /invoke + user_id"| OE
    OE --> AER
    AER --> POLICY
    POLICY -->|"Authorized request"| LLM
    LLM -->|"Tool calls"| AER
    AER --> TOOLS
    AER --> MEMORY
    POLICY <--> ATLAS
    TOOLS <--> ATLAS
    MEMORY <--> ATLAS
    MEMORY --> VOYAGE
    AER -->|"Checkpoint"| ATLAS
    classDef engine fill:#24121e,stroke:#FF5CA8,color:#FFFFFF,stroke-width:2px
    classDef mongo fill:#09291A,stroke:#00ED64,color:#FFFFFF,stroke-width:2px
    classDef neutral fill:#171717,stroke:#666666,color:#FFFFFF
    class OE,AER,MEMORY engine
    class ATLAS,POLICY mongo
    class UI,LLM,TOOLS,VOYAGE neutral
```

Every assistant request is executed by **Atlas Agent Engine** through its Orchestration Engine. The Streamlit client never calls OpenAI directly and does not fall back to an alternate local tool loop when the runtime fails.

The demo uses actual Agent Engine registered tools, LangGraph durable workflows, MongoDB reads and writes, and an optional explicit native semantic-memory experiment. Identity, CP3-style consumer preferences, EPMP-style consent/delegation, EIMP-style member mapping, and healthcare domain services are simulated with synthetic data. Payer paths illustrate native MCP, connector/EDI, and eligibility-only integrations; they are not live MCP or payer endpoints.

## What the demo proves

### 01 — Context across sessions

A caregiver with an active delegation asks for an in-network cardiologist accepting new patients and the associated specialist copay.

Agent Engine orchestrates the context, benefits, and provider-search tools. MongoDB stores a minimal workflow checkpoint containing the specialty, ZIP, actor, member, payer, and consent revision. A fresh Agent Engine session can retrieve the checkpoint without replaying the previous conversation.

### 02 — Memory is not permission

The same caregiver asks what they searched for earlier. With an active grant, the checkpoint is available.

Revoke the caregiver's consent and repeat the question. The runtime checks the current grant before invoking the LLM or retrieving protected context. Access is denied and the decision is persisted in Atlas.

> Durable memory is valuable only when the application can determine who is authorized to retrieve it.

Revocation is not deletion: previously stored checkpoints become ineligible under the current grant. Restoring a grant increments its revision; prior revision-scoped checkpoints do not automatically become accessible again.

### 03 — Same agent, different payer capabilities

The same capability tools can produce different results based on payer configuration. The synthetic full-service payer supports benefits, providers, and pharmacy; the other payer supports benefits and providers; the eligibility-only integration exposes a limited eligibility response.

There is no need to maintain a separate model for every payer.

### 04 — Observable agent execution

Each request exposes the actual Agent Engine execution ID and session ID. Tool decisions are recorded in `audit_events` and correlated with that execution ID, including the actor, member, payer, authorization outcome, reason, consent revision, and timestamp.

## Technology stack

| Component | Implementation |
| --- | --- |
| Agent orchestration | Atlas Agent Engine CLI `0.1.115` (demo-tested version) |
| Agent runtime SDK | `agent-engine-sdk-langgraph==0.11.4` |
| Framework | LangGraph with `app.checkpointer()` |
| Frontier model | OpenAI `gpt-5.4-mini` via the Responses API |
| Native memory embeddings | Voyage `voyage-4-large` · 1,024 dimensions |
| Persistent context | MongoDB Atlas via PyMongo |
| Application | Streamlit · Python 3.10 |
| Runtime | Agent Engine Docker development stack · Python 3.11+ |

The SDK is pinned in `engine/pyproject.toml`; the runtime is independent from the UI's Python installation.

## Getting started

### Prerequisites

- An Atlas cluster and database user for synthetic demo data and the Agent Engine runtime's project-scoped storage.
- Python 3.10, Streamlit and PyMongo.
- The Atlas Agent Engine CLI, Docker Desktop, and an Atlas project where you can register a workspace.
- An OpenAI API key and a Voyage API key for native memory embeddings.

### 1. Register and run the Agent Engine workspace

From the repository root:

```bash
cd ContextCommand_AgentEngine/engine
agentengine --version
python3.10 configure_runtime.py
agentengine init
agentengine dev up
```

Select an authorized Atlas organization and project, then register the **new `context-command` workspace**. Do not overwrite an existing agent workspace. The CLI will authenticate when needed. A separate project is recommended for isolation; a distinct workspace was used in the live demo.

The configuration script prompts for the Atlas URI, OpenAI key, Voyage key, and model. It creates a private, gitignored runtime `.env` (mode 0600); the local runtime does need these credentials on disk. Do not commit it or generated runtime secrets.

The supplied `dev.yaml` requests a separate Orchestration Engine on **8100** and Playground on **3100**, and configures external MongoDB persistence using the runtime's `MONGODB_URI`.

Wait for the memory server and Orchestration Engine to report healthy. Keep Docker running.

For a detailed walkthrough, see [Agent Engine setup](ContextCommand_AgentEngine/AGENT_ENGINE_SETUP.md).

### 2. Launch Streamlit

Open a second terminal in the repository root. If Streamlit and PyMongo are already installed, you can skip the dependency installation command.

```bash
cd ContextCommand_AgentEngine
python3.10 -m pip install -r requirements.txt
python3.10 -m streamlit run app.py --server.address 127.0.0.1
```

No separate Python virtual environment is required for this demo.

### 3. Connect and seed

In the Streamlit sidebar:

1. Paste the same demo Atlas URI used by the Agent Engine runtime.
2. Verify the endpoint is `http://127.0.0.1:8100/invoke`.
3. Click **Connect to Atlas**.
4. Click **Seed synthetic demo data**.
5. Select a simulated identity and run an example.

The masked Atlas URI stays in the Streamlit session. The OpenAI and Voyage keys remain in the Agent Engine configuration and are not passed through the chat interface. Seeding is idempotent and does not overwrite existing consent decisions.

## Live demo walkthrough

Select **Caregiver · UHC (limited delegation)**. Restore caregiver consent if the current grant is revoked.

**Step 1 · Build context**

```text
Find an in-network cardiologist accepting new patients and tell me my copay.
```

Expected: synthetic cardiology provider in ZIP `60601`, specialist copay `$35`, and successful `get_consumer_context`, `get_benefits`, and `find_providers` decisions.

**Step 2 · Start a new conversation**

Click **Start new conversation** and ask:

```text
What specialty and ZIP did I search for earlier?
```

Expected: cardiology, ZIP `60601`, retrieved by the authorized `get_memory` tool from MongoDB. The UI creates a fresh Agent Engine session for each invocation.

**Step 3 · Revoke access**

Click **Revoke caregiver consent** and repeat the exact same question:

```text
What specialty and ZIP did I search for earlier?
```

Expected:

```text
Access denied by the simulated policy service.
No protected context was sent to the model.
```

Inspect the denied request in **Tool execution trace** and **Trace JSON**. The engine returns a completed execution envelope, but the policy outcome is `allowed: false`. This is the central demo.

### Additional prompts

- As the caregiver with an active grant: `Can I see my pharmacy refill information?` — denied because the grant lacks the pharmacy scope.
- As **Member · other payer**: repeat the cardiology question to see a different synthetic provider and copay.
- As **Member · eligibility-only payer**: ask about benefits, then provider search to see the limitations of the simulated eligibility integration.
- As **Unapproved delegate · UHC**: ask about benefits; the runtime blocks the request.

### Native Agent Engine semantic memory

The live provider-search recall is an explicit application-managed workflow checkpoint in Atlas. A second, separate experiment exercises the SDK's native memory APIs.

Select **Member · UHC**, ask:

```text
Remember my notification preference is email.
```

Start another conversation and ask:

```text
What notification preference did I ask you to remember?
```

The native memory tools use `app.memory.save_semantic()` and `app.memory.get_semantic()`. The fact is private to the actor and labeled with the subject and consent revision; it is separate from the simulated CP3 record. Confirm the native tool result and matching audit event in your run. The memory server uses Voyage embeddings; a queued automatic memory write in the engine logs alone does not prove that a specific memory was persisted or recalled.

## MongoDB as the enterprise context layer

The demo database is `contextcommand_demo`.

| Collection | Purpose |
| --- | --- |
| `eimp_members` | Canonical identity and payer mapping |
| `cp3_preferences` | Consumer preferences and context |
| `epmp_grants` | Actor–member relationship, scope, active status, consent revision, optional expiry |
| `payer_config` | Payer-specific capability and routing configuration |
| `providers` | Synthetic payer-specific provider search |
| `benefits` | Synthetic plan eligibility and copay data |
| `pharmacy` | Synthetic refill information |
| `agent_memory` | Minimal actor/member/payer/revision-scoped workflow checkpoint, with a 7-day TTL |
| `audit_events` | Correlated allow/deny decision events, with a 30-day TTL |

Agent Engine manages additional project-scoped persistence for orchestration, workflow checkpointing, traces, and native memory.

### Seven registered agent tools

| Tool | Responsibility |
| --- | --- |
| `get_consumer_context` | Read permitted member preferences and relationship |
| `get_benefits` | Read authorized payer benefits or eligibility |
| `find_providers` | Find eligible providers and persist the permitted workflow checkpoint |
| `get_pharmacy` | Enforce delegated scope before returning refill data |
| `get_memory` | Retrieve the current grant's eligible workflow checkpoint |
| `save_notification_preference` | Write explicitly requested native semantic memory |
| `recall_notification_preference` | Retrieve that revision-scoped native preference |

The first five execute through the Agent Engine tool runner. The two explicit native memory tools execute within the agent runtime. The skills file guides tool selection; authorization is enforced in application code rather than relying on model instructions.

## Project structure

```text
Command_Context/
├── README.md
├── contextcommand-consent-denied.webp
└── ContextCommand_AgentEngine/
    ├── app.py
    ├── engine_client.py
    ├── context_service.py
    ├── data.py
    ├── SKILLS.md
    ├── AGENT_ENGINE_SETUP.md
    ├── requirements.txt
    ├── assets/
    │   ├── openai.svg
    │   ├── mongodb.svg
    │   ├── agent-engine.svg
    │   └── LexendDeca.ttf
    ├── engine/
    │   ├── agent.yaml
    │   ├── dev.yaml
    │   ├── pyproject.toml
    │   ├── configure_runtime.py
    │   └── agent_context_command/
    │       ├── main.py
    │       ├── context_service.py
    │       ├── data.py
    │       └── SKILLS.md
    └── tests/
```

## Verification and troubleshooting

The live demo successfully executed the provider-search workflow inside Agent Engine, retrieved the prior search across sessions, and blocked recall after caregiver consent was revoked. Correlated Atlas audit events and live execution IDs were verified in the UI. The original local test suite also passed nine automated policy and invocation-client tests.

```bash
cd ContextCommand_AgentEngine
python3.10 -m unittest discover -s tests -v
```

From the `ContextCommand_AgentEngine/engine/` directory:

```bash
agentengine dev logs
agentengine dev restart
agentengine dev stop
```

- **Memory server unhealthy:** inspect its logs. Verify the Atlas URI, write concern (e.g. `w=majority`), Voyage key, database permissions, and container connectivity.
- **No engine response:** confirm the runtime is healthy and the OE port matches the endpoint in Streamlit.
- **No correlated trace:** check that runtime and UI are using the same Atlas database and inspect the execution ID in the engine logs.
- **A2A registration warning:** agent-to-agent communication is not configured or required for this single-agent demo.

See [Agent Engine setup](ContextCommand_AgentEngine/AGENT_ENGINE_SETUP.md) for additional runtime troubleshooting.

## Scope and guardrails

This is a synthetic-data, local development demonstration, not a production identity, authorization, or healthcare system. The authenticated identity selector deliberately simulates trusted actor identity; an exposed endpoint would require real authentication, authorization, tenant isolation, and a reviewed consent service. Do not enter real patient data or expose the local services to untrusted users.

Authorization checks protect the demonstrated tool and workflow retrieval paths. They do not automatically remove old data, revoke already-disclosed information, or guarantee atomic authorization across all in-flight operations. Native automatic memory capture, traces, checkpoint retention, deletion, and revocation semantics require additional production review. No API keys or Atlas URIs should be committed to the repository.

---

<p align="center">
  <img src="ContextCommand_AgentEngine/assets/mongodb.svg" alt="MongoDB" height="20" align="middle"/> &nbsp;
  <img src="ContextCommand_AgentEngine/assets/agent-engine.svg" alt="Agent Engine" height="20" align="middle"/>
  &nbsp; <strong>Built on MongoDB Atlas and Atlas Agent Engine.</strong>
</p>
