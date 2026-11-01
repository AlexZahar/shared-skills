# 1. Build the SE Research Assistant and read its traces

**Time: 2 hours 30 minutes, including notes.** Outcome: research a company, handle a follow-up, save a brief on request, and explain that work from traces.

## Why now and prerequisites

Finish [setup](00-setup.md). Read the [shared scenario](SCENARIO.md). This is the original challenge's SE Research Assistant, kept small enough to leave time for observability and evaluation.

Use `tavily-python==0.8.5` and the approved `TAVILY_API_KEY` configured in setup. You enter credentials and run live requests yourself. Keep the tool-capable model selected there.

Three distinctions matter: an agent chooses work, ordinary Python tools perform work, and traces show what actually happened. Session IDs group turns; history supplies their previous conversation to the model.

## Try it

### 1. Write the research and save tools — 45 minutes

Create `tools.py`. Import `os`, `json`, `re`, `Path` and `TavilyClient` as needed. Define these interfaces and implement their bodies yourself:

```python
def web_search(query: str) -> str:
    raise NotImplementedError("Return bounded results with title, URL and content")

def save_brief(company: str, markdown: str) -> str:
    raise NotImplementedError("Write a new Markdown file inside briefs/ and return its path")
```

The live request inside `web_search` uses this API shape:

```python
from tavily import TavilyClient

client = TavilyClient(api_key=os.environ["TAVILY_API_KEY"])
response = client.search(query=query, max_results=3, include_answer=False, timeout=15)
```

Extract each result's `title`, `url` and `content`. Return a readable string, retaining URLs and an explicit empty-result message. Reject empty input. These are snippets supplied by search, not full articles or a verified answer. Keep queries focused.

For `save_brief`, reduce the model-supplied company name to a safe filename under a fixed local `briefs/` directory. Never accept an arbitrary path. Avoid overwriting an existing brief: choose a new filename or fail clearly. Reject empty content. Write two local assertions: an attempted traversal stays inside the exercise directory; empty content fails.

Add this small fictional fixture in `tools.py`:

```python
NOTES = {
    "cedar robotics": "Fictional warehouse robot maker. Pilot priority: reliable retrieval. No revenue figure provided.",
    "harbor health": "Fictional appointment software maker. Pilot priority: protect patient information. No launch date provided.",
}
```

Write a plain `lookup_company(company, notes)` function. Normalize names for exact lookup and return an explicit no-notes result. This is your controlled replay seam, not live research. Check a known and unknown name locally.

### 2. Coordinate the tools — 35 minutes

Create `app.py`. Import `os`, `json`, `uuid`, `Agent`, `Runner`, `RunContextWrapper`, `function_tool`, `load_dotenv`, and your tool functions. Load configuration before constructing clients or reading environment values.

Write a `research_company` adapter with a runtime context:

```python
def research_company(ctx: RunContextWrapper[str | None], company: str) -> str:
    """Return sourced company research, or report that supplied notes are missing."""
    if ctx.context is None:
        return web_search(f"{company} recent developments products company news")
    return lookup_company(company, json.loads(ctx.context))
```

Write a `save_requested_brief` adapter with the same context type. When context is not `None`, return an explicit replay-mode message without writing a file. Otherwise call your ordinary `save_brief`. This guard must also handle an unexpected save call during a replay.

Give that adapter a docstring describing its save boundary. The SDK exposes the registered adapter's description, not the ordinary function's docstring. Inspect both registered tool names, descriptions and argument schemas before running the app.

Only `context is None` enables live research. An empty JSON mapping is still replay: missing notes must not fall back to the web. Invalid JSON should fail clearly. Check this locally by replacing search with a stub that raises if called during replay.

Create the top-level agent after configuration loads:

```python
agent = Agent(
    name="SE Research Orchestrator",
    model=os.environ["OPENAI_MODEL"],
    instructions=INSTRUCTIONS,
    tools=[
        function_tool(research_company),
        function_tool(save_requested_brief, name_override="save_brief"),
    ],
)
```

Write `INSTRUCTIONS` yourself: research company facts, use the four scenario headings, keep URLs, distinguish pain-point hypotheses, ask about missing facts, and save only after an explicit request. Start with one live company request and one follow-up. Request at most two research calls in the prompt, then inspect the actual count. A prompt request is not a hard spend limit.

Write the shared task seam:

```python
def research_once(question: str, context: str | None, history: list[dict[str, str]] | None = None) -> str:
    raise NotImplementedError("Copy history, run the orchestrator, and return final output")
```

At the start of `research_once`, validate every non-`None` context before calling Runner: require JSON text that parses as a dictionary with string keys and values. Reject malformed text or a wrong shape clearly. Tool-only parsing is insufficient because the SDK can turn a tool exception into recoverable text. Write a local check that invalid replay input stops before Runner executes.

Use `Runner.run_sync(agent, input_items, context=context, max_turns=5)`. Copy incoming history, append the question and return `str(result.final_output)`. In `main()`, use `context=None` for the live exercise. Append user and assistant text messages after each call. Guard execution with `if __name__ == "__main__":` so the experiment runner can import the function later.

### 3. Add tracing and a request boundary — 35 minutes

Import `register` from `arize.otel`, `OpenAIAgentsInstrumentor` from `openinference.instrumentation.openai_agents`, and `using_attributes` from `openinference.instrumentation`. After configuration loads and before running the agent:

```python
provider = register(project_name="fde-auto")
OpenAIAgentsInstrumentor().instrument(tracer_provider=provider)
app_tracer = provider.get_tracer(__name__)
```

Create and print one UUID `session_id` inside `main()`. Wrap each task call with `using_attributes(session_id=session_id, metadata={"app_version": "se-baseline"})`.

Inside `research_once`, wrap the Runner call with:

```python
with app_tracer.start_as_current_span("chat_turn", openinference_span_kind="agent") as span:
    span.set_input(question)
    ...
```

Record `span.set_output(result.final_output)` before returning. Print the trace ID with `f"{span.get_span_context().trace_id:032x}"`. Flush the provider in `finally` around the input loop.

Run `uv run python app.py`. Ask for a brief on one company you select, ask a follow-up, then explicitly ask to save it. Inspect the resulting file. In Arize, identify model input, research arguments, returned sources, final brief and save invocation. Check root I/O and session grouping. Record actual counts, not an assumed tree.

### 4. Freeze evidence and test memory — 20 minutes

Copy the exact returned research notes into a JSON company-to-notes mapping, keeping URLs and capture time. Reuse that JSON string as `context` for a controlled replay. Confirm the replay makes no search request and its save adapter creates no file. You still generate a new answer; replay freezes retrieval inputs, not model output.

For one two-turn replay, stop passing history while keeping the session ID. Inspect the second model input, then restore history. A correct guess is not proof of memory.

## Three checkpoint questions — 15 minutes

1. Which component chose research or saving, which executed it, and what evidence proves both tools ran?
2. What changed when history disappeared despite the same session ID?
3. Which claims can your live run support, and which claims can a frozen-note replay support?

## What to note

Keep a live trace/session link, sources and capture time, saved-file evidence, one replay check and the history comparison. Record model/version and one unsupported claim or uncertainty. Do not copy keys or a complete conversation log.

## Done evidence

Show a sourced live brief, follow-up, requested save and trace I/O. Show that replay reads supplied notes and prevents search/file writes. If live access is blocked, record that part as unfinished; a fictional fixture does not count as completed web research.

Continue to [delegation, cost and failures](02-context-cost-and-failures.md).

## Primary sources

- [Tavily Search API](https://docs.tavily.com/documentation/api-reference/endpoint/search).
- [OpenAI Agents SDK: tools](https://openai.github.io/openai-agents-python/tools/).
- [OpenInference: OpenAI Agents instrumentation](https://github.com/Arize-ai/openinference/blob/main/python/instrumentation/openinference-instrumentation-openai-agents/README.md).
