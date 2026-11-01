# 0. Set up and prove the telemetry path

**Time: 1 hour, including notes.** Outcome: send two synthetic spans to your own Arize project, find the trace, and export the same trace by ID.

## Why now and prerequisites

Separate access and routing problems from model behavior. This exercise makes no model call. Complete account invitations before the first learning day when possible.

You need Python 3.12, `uv`, Git, your own working folder, an Arize space you may use, an approved LLM provider key and a Tavily search key. Ask the onboarding owner which endpoint belongs to your workspace. Docker must work before [Chapter 5](05-collector-and-delivery.md); install or request it now if needed.

## Three things to understand

- **Project and space:** a space contains projects; the project name in your telemetry selects where this exercise's spans appear.
- **Separate credentials:** your app's LLM key calls the model. Your Arize key sends or reads telemetry. An Arize AI integration stores provider credentials for platform features such as judges.
- **Endpoint and profile:** Python export uses its configured endpoint. CLI requests use an authentication profile. They must reach the intended workspace; setting one does not configure the other.

## Try it

### 1. Create your workspace — 15 minutes

Choose a new folder. Keep this course's source separate from your exercise repo. In your own terminal:

```bash
mkdir fde-foundations
cd fde-foundations
uv init --app --python 3.12
uv add arize-otel==0.14.1 openai-agents==0.24.0 openai==3.37.0
uv add openinference-instrumentation==0.1.72 openinference-instrumentation-openai-agents==2.6.0
uv add opentelemetry-sdk==1.45.1 python-dotenv==1.2.4
uv add tavily-python==0.8.5
source .venv/bin/activate
python --version
```

These pins match the environment used to check the snippets. Keep `pyproject.toml` and `uv.lock` so your own setup is reproducible. If `uv` did not initialize a Git repo, run `git init`. You do not need the Arize Python SDK or pandas for this path.

Write `.gitignore` before adding credentials:

```text
.env
.fde-course/
.venv/
__pycache__/
.arize-tmp-traces/
exports/
smoke-trace.json
data/exported-*.json
data/scored-*.json
data/*-runs.json
collector/queue/
briefs/
```

**Look for:** Python 3.12 and an environment you control. Existing account or tooling problems belong in the daily debugging reserve.

### 2. Enter your configuration — 10 minutes

Create `.env` yourself, away from your tutor conversation. Replace every placeholder using your workspace instructions:

```text
ARIZE_SPACE_ID=YOUR_SPACE_ID
ARIZE_API_KEY=YOUR_ARIZE_API_KEY
ARIZE_COLLECTOR_ENDPOINT=YOUR_WORKSPACE_OTLP_GRPC_ENDPOINT
OPENAI_API_KEY=YOUR_APPROVED_PROVIDER_KEY
OPENAI_MODEL=YOUR_AVAILABLE_TOOL_CAPABLE_MODEL
TAVILY_API_KEY=YOUR_APPROVED_SEARCH_KEY
```

Ask for the workspace's OTLP gRPC endpoint: this edition uses the SDK's default gRPC transport. Keep the full endpoint form supplied by your workspace. Select a model your provider account can call and that supports function tools. You will verify that path in Chapter 1. No fixed model name or historical price is required.

Check `.env` is ignored with `git check-ignore .env`. Never paste keys, the file, or screenshots containing secrets into a tutor chat. Your Python programs call `load_dotenv()` before reading configuration. That loads values into that Python process; it does not set variables in your parent shell.

Ask the onboarding owner to confirm an approved Arize AI integration will be available for [Chapter 9](09-evaluators-and-judges.md). An app key in `.env` does not create that integration. Record any access blocker now.

### 3. Confirm CLI access — 10 minutes

Run `ax --version`. Reuse an existing working installation and profile. If the CLI is absent, install the reviewed version:

```bash
uv tool install arize-ax-cli==0.39.0
```

If you need a profile, run `ax profiles create` yourself. Select the workspace's authentication and routing settings. Then run:

```bash
ax spaces list -l 100
ax spans export --help
```

Confirm the intended space is accessible and note its ID. A CLI profile stores authentication separately from `.env`; the two can drift. If names or flags differ on an existing newer CLI, consult its help and record the version instead of silently changing commands.

**Look for:** the correct space and an export command that supports a trace ID. Do not infer a key is correct merely because its value is present.

### 4. Write a two-span smoke test — 20 minutes

Create `smoke.py`. Begin with these imports and initialization:

```python
from dotenv import load_dotenv
from arize.otel import register

load_dotenv()
provider = register(project_name="fde-auto")
tracer = provider.get_tracer(__name__)
```

Write the remaining test yourself. Open the root with `tracer.start_as_current_span("smoke_request", openinference_span_kind="chain")`. This kind enables the OpenInference input/output helpers; it does not make a model call. Inside it, open one child named `local_work`. Give the root a fictional input and output using `set_input` and `set_output`. Set one simple child attribute, such as `exercise.stage="setup"`. No LLM or framework instrumentor is needed.

Print the root's ID with `f"{root.get_span_context().trace_id:032x}"`. Use `provider.force_flush()` followed by `provider.shutdown()` in a `finally` block after the spans close. Run `python smoke.py` and check the registration banner's project and endpoint.

Find that trace in Arize. Export it by its printed ID, replacing both placeholders:

```bash
ax spans export fde-auto --space YOUR_SPACE_ID --trace-id YOUR_TRACE_ID --stdout > smoke-trace.json
```

Inspect the JSON yourself. It should contain the two spans, a shared trace ID, and a child parent ID matching the root span ID. Keep the export ignored by Git. If delivery is absent, inspect configuration, authentication, flushing, and destination before changing application logic.

## Three checkpoint questions

1. Which configuration controls your Python exporter, and which controls your CLI requests?
2. How do the IDs prove your exported child belongs to the trace you found in the UI?
3. Which credential or integration does each of the app, telemetry export, and platform judge need?

## What to note

Record package/CLI versions, project, endpoint description without credentials, trace ID, observed span count, and any access blocker. Use the [notes template](../assets/notes-template.md).

## Done evidence

Show the matching two-span trace in UI and export, and explain the parent relationship. Confirm your ignored `.env` and planned judge integration access. Continue to [Chapter 1](01-agent-and-traces.md).

## Optional

Check `docker info` before Chapter 5. A Docker client without a running engine does not complete that prerequisite.

## Primary sources

- [Arize: observe your agent and find workspace setup](https://arize.com/docs/ax/get-started/get-started-tracing)
- [Arize: manual instrumentation](https://arize.com/docs/ax/instrument/manual-instrumentation)
- [Arize: AX CLI overview](https://arize.com/docs/api-clients/cli/overview)
