# 6. Test a privacy boundary before trusting it

**Time:** 1 hour 30 minutes, including notes. **Outcome:** verify one redaction rule on ordinary attributes and span events, then explain its coverage and cost to debugging.

## Why now and prerequisites

Your [collector route](05-collector-and-delivery.md) works. Now make a change at that boundary and inspect what leaves it. Keep the same collector image and `fde-auto` project. This exercise uses fabricated strings emitted directly to the local collector. Never place real personal data in the fixture, send it to a model/search tool, or enable payload/debug logging.

Three concepts:

- **Redaction:** replaces selected content while keeping the field.
- **Hiding:** removes a category of captured information, such as inputs.
- **Filtering:** removes telemetry records, which can change the trace tree.

These solve different problems. A masked email preserves surrounding text. A hidden input removes evidence an evaluator might need. Dropping a parent span can leave its children pointing at a missing record.

## Try it

### 1. Mark the boundary — 10 minutes

On your drawing, mark every place raw content exists before the collector: application memory, any application logs, the SDK queue and the local OTLP receiver. This synthetic fixture makes no provider calls. In the real agent, a prompt may already have reached the LLM or a tool before its span is redacted. Changing telemetry cannot undo those requests.

Predict whether a rule against span attributes also changes event attributes. Record the prediction before reading output.

### 2. Add separate span and event rules — 15 minutes

Under `processors:` in `collector/collector.yaml`, add:

```yaml
  transform/pii:
    error_mode: propagate
    trace_statements:
      - context: span
        statements:
          - 'replace_all_patterns(span.attributes, "value", "[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\\.[A-Za-z]{2,}", "[EMAIL]")'
          - 'replace_all_patterns(span.attributes, "value", "[0-9]{4}[ -]?[0-9]{4}[ -]?[0-9]{4}[ -]?[0-9]{4}", "[CARD]")'
      - context: spanevent
        statements:
          - 'replace_all_patterns(spanevent.attributes, "value", "[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\\.[A-Za-z]{2,}", "[EMAIL]")'
          - 'replace_all_patterns(spanevent.attributes, "value", "[0-9]{4}[ -]?[0-9]{4}[ -]?[0-9]{4}[ -]?[0-9]{4}", "[CARD]")'
```

Change the trace pipeline's order to:

```yaml
processors: [memory_limiter, transform/pii, batch]
```

Explain why redaction belongs before batching/export. The separate contexts make span processing independent of whether a span has events. `propagate` makes statement errors fail processing rather than silently continuing; it cannot detect an incomplete pattern. These rules inspect attribute values, not every possible field or nested representation. See the tagged [transform configuration](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/v0.164.1/processor/transformprocessor/README.md) and [replacement function](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/v0.164.1/pkg/ottl/ottlfuncs/README.md#replace_all_patterns).

Validate before restarting:

```bash
docker compose run --rm --no-deps otel-collector validate --config=/etc/otelcol-contrib/config.yaml
docker compose restart otel-collector
```

Look for startup errors. A running process proves neither coverage nor successful masking. Keep payload logging disabled; only inspect the deliberately fabricated fixture in the next step.

### 3. Emit a local synthetic trace — 15 minutes

Create `privacy_fixture.py` beside `app.py`. This small probe isolates telemetry from the agent's LLM and web calls:

```python
from arize.otel import register
from dotenv import load_dotenv

load_dotenv()
provider = register(
    project_name="fde-auto",
    endpoint="http://localhost:14317",
)
app_tracer = provider.get_tracer(__name__)
fake = "student@example.com; 4111 1111 1111 1111"

with app_tracer.start_as_current_span(
    "privacy_test", openinference_span_kind="agent"
) as root:
    root.set_attribute("input.value", fake)
    root.set_attribute("user.id", "training-user")
    for name, kind, event_count in [("without_event", "chain", 0), ("with_event", "llm", 1), ("two_events", "tool", 2)]:
        with app_tracer.start_as_current_span(
            name, openinference_span_kind=kind
        ) as span:
            span.set_attribute("input.value", fake)
            span.set_attribute("sample.copy", fake)
            span.set_attribute("user.id", "training-user")
            for _ in range(event_count):
                span.add_event("synthetic", {"sample.text": fake})
    print(f"trace_id={root.get_span_context().trace_id:032x}")

flushed = provider.force_flush()
provider.shutdown()
assert flushed, "The local exporter did not flush"
```

Run `uv run python privacy_fixture.py`. The endpoint is explicit, so this fixture cannot bypass the collector because of a different app environment value. The `llm` kind is synthetic; it does not imply a model ran. Four spans should reach the collector. Only their transformed fake content goes to the configured backend.

### 4. Inspect every tested copy — 15 minutes

Find the printed trace ID. Inspect the root's Input/Attributes, all children's Attributes, and both event-bearing spans' Events. Look for both placeholders on all tested surfaces. A rule that works only on spans with events is incomplete.

If an export omits events, it cannot prove event redaction. Open Events in the UI or use an export format you have confirmed includes them. An empty search of an incomplete export is not a passing test.

Record raw/masked/absent for each tested field. A failure is useful evidence: fix the relevant rule and send a new trace. Do not infer that an older trace changed. Also name one untested surface, such as resource attributes, span names, status descriptions or content inside arrays. Pattern matching on these strings is not a complete sensitive-data detector.

### 5. Observe one hiding trade-off — 15 minutes

First run a nonsensitive request with `OPENINFERENCE_HIDE_INPUT_MESSAGES=true`. Compare LLM message fields with `input.value`, root I/O and tool arguments. Hiding one representation need not hide every copy. Then compare with the broader switches below:

Run one ordinary, nonsensitive request in your app with:

```bash
OPENINFERENCE_HIDE_INPUTS=true OPENINFERENCE_HIDE_OUTPUTS=true ARIZE_COLLECTOR_ENDPOINT=http://localhost:14317 uv run python app.py
```

Inspect what disappeared and what remained. Do not assume a hiding flag covers custom attributes or events; verify the fields your own code creates. Explain which judgment in [evaluation data](08-evaluation-data.md) would become impossible without its inputs or context. Keep the change temporary, then return to the normal app command.

### 6. Preserve a synthetic identifier without readable text — 10 minutes

Generate one random hex salt yourself and add it once as `USER_ID_SALT` in ignored `.env`. Expose that variable to the collector service. Add this to the existing `span` statement group, keeping event rules separate:

```yaml
- 'set(span.attributes["user.id"], SHA256(Concat([span.attributes["user.id"], "${env:USER_ID_SALT}"], ""))) where span.attributes["user.id"] != nil'
```

Recreate the service after changing Compose environment; restart after changing the mounted processor configuration. Send a new fixture. Verify every `training-user` became the same digest, then repeat with a different fake ID and check the digest changes. The salt stays private and stable across the lab. Hashing preserves linkability; it is not encryption or proof that the whole payload is anonymous.

## Answer these three questions

1. Which systems saw raw content before this redaction point, and which did the synthetic fixture avoid?
2. Which attributes and events did your test cover, and what evidence proves both were masked?
3. How do redaction, hiding and filtering change your ability to debug a failure or evaluate an answer?

## What to note

Keep the trace ID, tested field/surface matrix, rule version, updated boundary drawing and one uncovered case. Record the hiding trade-off as a concrete lost debugging or evaluation input.

**Done:** show masked values on the checked attributes and event, explain upstream exposure, and state the rule's limits without claiming general coverage.

Continue to the required [fan-out and parent-remapping exercise](07-fanout-and-parent-remap.md). Compare AX's filtered tree with a temporary full reference, repair the retained child's parent and restore AX-only delivery.

Primary docs: [Arize masking controls](https://arize.com/docs/ax/observe/tracing/configure/masking-span-attributes), [arize-otel endpoint configuration](https://github.com/Arize-ai/arize-otel-python). Source/config validation and a successful synthetic check do not establish behavior on arbitrary application data.
