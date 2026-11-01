# 4. Keep one request connected across boundaries

**Time: 1 hour, including notes.** Outcome: join two processes into one trace, deliberately break propagation, and prove the difference in Arize AX and an export.

## Why now and prerequisites

You can create useful spans after [manual instrumentation](03-manual-instrumentation.md). Before changing delivery through a collector, learn why separately recorded operations belong to the same request. A collector cannot infer a missing remote parent from a company name or session ID.

Keep your workspace's current direct export configuration. Both processes below use `project_name="fde-auto"`; this avoids splitting the demonstration between projects. The exercise uses synthetic text and makes no model or search call. You write the small programs yourself. Use your existing Python environment and two terminals.

## Three contexts to distinguish

- **Trace context:** identifies the current trace and span. New spans normally use the active span as parent. A remote caller must carry that relationship across the network.
- **Application context:** research notes, session IDs and business metadata. These have their own meaning. Giving two spans the same session ID does not create a parent relationship.
- **Model context:** the messages and notes supplied to an LLM. Injecting a tracing header does not provide conversation memory or research facts to the model.

**Baggage** carries selected metadata alongside trace context. It does not automatically become span attributes. Copy only approved fields deliberately; never place credentials or sensitive content in baggage.

## 1. Predict local behavior — 5 minutes

Predict the parent of a nested function call, a child `asyncio` task created while a parent is active, a raw `ThreadPoolExecutor` task, and a request to another process.

Synchronous nesting and ordinary `asyncio` context usually follow Python context variables. A raw executor or remote service needs an explicit bridge unless instrumentation already supplies it. Avoid the rule that every async boundary loses context. This lab uses uninstrumented standard-library HTTP so you can observe the bridge yourself.

## 2. Write the receiver — 20 minutes

Create `propagation_receiver.py`. Use `HTTPServer` and `BaseHTTPRequestHandler` from `http.server`; import `json`, `load_dotenv` from `dotenv`, `register` from `arize.otel`, and `extract` from `opentelemetry.propagate`.

Load `.env`, call `register(project_name="fde-auto")`, and obtain `tracer` from that provider, as in setup. Create a handler's `do_GET()` method. Inside that method, use this boundary:

```python
carrier = {key.lower(): value for key, value in self.headers.items()}
remote_context = extract(carrier)
with tracer.start_as_current_span(
    "research_http", context=remote_context, openinference_span_kind="chain"
) as span:
    span.set_input("Synthetic company research request")
    span.set_output("Synthetic source notes")
```

The header normalization matters: HTTP header names ignore case, but an ordinary Python dictionary does not. Extract per request; do not save one request's context globally for the next request.

Inside the span, collect its IDs into a result dictionary. Format trace IDs with `:032x` and span IDs with `:016x`. Include `trace_id`, `span_id`, and `parent_id`; use `None` when `span.parent` is absent.

Finish the handler yourself: after the span ends, flush the provider, return that dictionary as JSON with HTTP status 200, set Content-Type and Content-Length, end headers, and write encoded bytes to `self.wfile`. Run the server on `127.0.0.1:8001` in its guarded main block. Choose another free port if needed and change the caller too. On shutdown, close the server and flush/shut down the provider.

## 3. Write the caller and propagate — 10 minutes

Create `propagation_caller.py`. Use the same provider setup and project. Import `json`, `Request`/`urlopen` from `urllib.request`, and `inject` from `opentelemetry.propagate`.

Place the network call inside an active parent:

```python
with tracer.start_as_current_span(
    "research_call", openinference_span_kind="chain"
) as parent:
    headers = {}
    inject(headers)
    request = Request("http://127.0.0.1:8001/research", headers=headers)
    with urlopen(request, timeout=5) as response:
        result = json.load(response)
```

Inspect `headers`: `traceparent` should be present. Print the caller's trace/span IDs and the receiver's result. Assert that the receiver's trace ID equals the caller's and its parent ID equals the caller's span ID. Flush and shut down the caller provider after its span closes.

In terminal one run `uv run python propagation_receiver.py`. In terminal two run `uv run python propagation_caller.py`. A successful HTTP response alone is not the propagation check; the ID comparisons are.

## 4. Break the bridge and verify in AX — 15 minutes

Temporarily omit `inject(headers)`, keeping the parent span and request. Predict the result, then run again. The receiver should create a new root with a different trace ID. Restore injection after recording this result.

Open `fde-auto` in Arize AX. Find the joined trace using the printed ID. Confirm `research_http` appears beneath `research_call`. For the broken run, find the separate caller and receiver traces. Different operation names or timestamps are insufficient evidence; inspect their IDs.

Export the joined trace:

```bash
mkdir -p exports
ax spans export fde-auto --space 'YOUR_SPACE_ID' \
  --trace-id 'YOUR_JOINED_TRACE_ID' --stdout > exports/context-joined.json
```

Repeat for each printed trace ID in the broken run. Check the returned count and actual JSON shape. The joined fixture should contain two spans, one trace ID and the matching parent ID. Each broken trace has one root. Keep raw exports ignored by Git. If ingestion is not visible, check flushing, routing, credentials and query selection; do not count the terminal assertions as proof of Arize delivery.

## Three checkpoint questions — 10 minutes

1. What does the tracing header carry, and what did it not supply to the model, session grouping or business attributes?
2. Which exact IDs prove propagation worked, and what changed when the header was absent?
3. If a customer sees disconnected spans, where would you inspect injection, extraction, header forwarding and the active parent first?

## What to note

Keep your prediction table, injected header names, the joined and broken ID comparisons, AX trace links, export counts and one unresolved limitation. Header names and synthetic IDs are enough; do not record secrets.

## Done evidence

Show the same connected pair in the AX UI and exported spans. Show that missing propagation produced separate roots. Explain why a session ID, a payload containing notes, or a collector transformation cannot replace the missing request context. Continue to [collector and delivery](05-collector-and-delivery.md).

**Optional:** capture `get_current()` before submitting one raw executor task. Inside the task, use `token = attach(captured)` and `detach(token)` in `finally`, importing these from `opentelemetry.context`. Compare the worker's parent with and without this bridge. Capturing inside an already disconnected worker is too late.

## Primary sources

- [Arize: context propagation](https://arize.com/docs/ax/concepts/otel-openinference/context-propagation).
- [OpenTelemetry: Python propagation](https://opentelemetry.io/docs/languages/python/propagation/). The public `inject`/`extract` APIs above were checked with this course's installed pins.
- [Python: HTTP request handlers](https://docs.python.org/3.12/library/http.server.html). The local server is an exercise, not a production deployment.
