# Register and run a new Atlas Agent Engine app

This workspace is intentionally separate from **pharma-stockout** (including its darkstar workspace, generated environments and project). You do not need to scaffold another template: the `engine/` folder already includes the required manifest and code.

## 1. Prerequisites

- The Agent Engine CLI you used for Pharma Stockout, Docker running, and access to Atlas Agent Engine. The engine package pins SDK 0.11.4, matching that demo.
- Python 3.10 for Streamlit; the pinned Agent Engine Python SDK requires Python 3.11 or newer in its container/runtime.
- A demo Atlas cluster URI with access for the `contextcommand_demo` database and Agent Engine's project-scoped checkpoint, orchestration and memory databases. Use an isolated test project/cluster and appropriate database-user access. Permit network access from both your host and Docker runtime.
- OpenAI API key with access to your chosen model (default `gpt-5.4-mini`).
- Voyage API key for Agent Engine's native memory embeddings.

## 2. Register a fresh app

From the extracted ContextCommand_AgentEngine directory:

```bash
cd engine
agentengine --version
agentengine auth login
python3 configure_runtime.py
agentengine init
```

Choose a **new project/workspace**, name the application `context-command` (manifest uses that name). Do not choose the existing Pharma Stockout workspace. The init command registers this manually supplied workspace and generates its own local files. Keep those in this directory.

The masked setup script explicitly asks permission to create a local private `.env` with these keys, without printing secret values:

```dotenv
MONGODB_URI=<demo Atlas URI for runtime persistence>
CONTEXT_ATLAS_URI=<same demo Atlas URI for context tools>
LLM_API_KEY=<OpenAI key>
LLM_MODEL=gpt-5.4-mini
VOYAGE_API_KEY=<Voyage key for native memory>
```

This is the documented local dev secret mechanism: it **does write a plaintext runtime .env**, permission 0600, and the CLI may generate additional env files. All are excluded from Git/this deliverable; never commit or circulate these files. No secrets are sent in the Streamlit chat requests. If local disk persistence is unacceptable, use your approved Agent Engine secret-injection/deployment setup instead of this local bootstrap. This demo cannot dynamically replace the runtime's LLM credential with a UI input.

## 3. Start the new runtime

```bash
agentengine dev up
agentengine dev status
```

The supplied `dev.yaml` requests separate ports:

| Component | Host port |
| --- | --- |
| Playground | 3100 |
| Orchestration Engine (OE) | 8100 |
| Agent Runtime (AER) | 8101 |
| Tool sandbox | 8102 |
| gRPC | 50151 |

`services.mongodb.local: false` uses the external Atlas URI for runtime data, not an embedded local MongoDB. If another service claims a port or the installed CLI does not honor overrides, inspect actual URLs from startup and adjust `dev.yaml` (and the Streamlit endpoint) or stop the old dev stack **from its own workspace** if desired. Don't delete its files. The CLI may reserve additional ports; check logs for collisions. Default memory database is scoped to the fresh project.

Start the UI as described in README, use the same URI, and seed synthetic data. Choose the local OE endpoint; never send requests to AER's internal execute endpoint.

## 4. Verify actual execution

After seeding, optionally test the local OE directly:

```bash
curl --fail-with-body -X POST http://127.0.0.1:8100/invoke \
  -H 'Content-Type: application/json' \
  -d '{"message":"What is my copay?","user_id":"ACT-100","session_id":"context-demo-smoke-001","wait":true}'
```

The local client expects the SDK 0.11.4 synchronous invocation envelope: `result` (or `response`), `status`, `execution_id` and optionally `session_id`. A completed response is necessary; unknown/failed statuses are not success. Check the engine-reported URLs and logs if your installed CLI's local invocation route differs. In the UI, confirm a real execution ID and a corresponding tool decision in Atlas's `audit_events`.

For native memory, run the remember/recall examples with Member · UHC. Confirm a successful `save_notification_preference` and `recall_notification_preference` audit. A fresh session ID is used each time; the UI doesn't send the prior conversation. Native semantic memory stores a constrained example notification channel and does not update CP3.

## 5. Troubleshoot

- **Model error:** Check the model and runtime key without echoing it. If the prior-generated environment is stale (as happened with Pharma Stockout), stop/rebuild the new stack using the CLI and inspect `engine/.agentengine/` privately before retrying. Never edit the old app.
- **No trace:** Confirm the runtime's `CONTEXT_ATLAS_URI` is the same Atlas database the UI seeded, and verify execution ID/user ID propagation in logs. No local fallback fabricates an answer.
- **Identity denied:** Run with one of the predefined synthetic actor IDs. The UI selector simulates authentication; production would require a genuine identity/gateway.
- **Memory error:** Verify the Voyage key, memory service startup, Atlas permissions and external connectivity. Native semantic memory is not substituted with a simulated memory result.
- **Network failure:** Permit access to Atlas hosts, OpenAI and the memory service's embedding provider in your local runtime. A cloud deployment needs separately reviewed egress and security rules; do not deploy this local demo unchanged.
- **Shutdown:** use the installed CLI's dev shutdown command from the `engine/` directory (check `agentengine dev --help`).

Official references:
- https://www.mongodb.com/docs/agentengine/build/create-project/
- https://www.mongodb.com/docs/agentengine/build/run-local/
- https://www.mongodb.com/docs/agentengine/deploy/invoke-agent/

The CLI/Docker stack was not started in the authoring environment; a live first run on your machine is required.
