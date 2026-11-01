# 3. Build and instrument the framework-free loop

**Time: 2 hours, including notes.** Outcome: run the same research/save workflow through your own bounded tool-dispatch loop, then compare its trace with framework capture.

## Why now and prerequisites

Keep the SE Research Assistant from [Module 1](01-agent-and-traces.md) and the delegation evidence from [Module 2](02-context-cost-and-failures.md). You have seen the framework run model/tool cycles. Now implement the smallest version of that cycle yourself so you can instrument an unsupported integration.

Create `manual_app.py` beside `app.py`. Reuse the ordinary `web_search`, `save_brief`, `lookup_company` and fictional `NOTES` from `tools.py`. Do not import `app`: importing it could initialize its instrumentor. The manual path has no Agents SDK or automatic instrumentor. Start with fictional replay notes; one short live comparison can follow after the loop works.

Three distinctions matter: the **model** requests tools; your **dispatcher** executes them; **OpenTelemetry/OpenInference** records their execution and meaning. Spans do not execute a tool merely because you name them after it.

## 1. Keep the same behavior and input boundary — 20 minutes

Import `json`, `os`, `uuid`, `OpenAI` from `openai`, `load_dotenv` from `dotenv`, and the ordinary tools. Load configuration first. Construct `client = OpenAI()` and select `os.environ["OPENAI_MODEL"]` explicitly. This chapter uses `chat.completions`; if your selected model does not support that API with function tools, record the compatibility gap and obtain an approved compatible model. Do not compare costs across different models as though only instrumentation changed.

Write `research_once(question, context, history=None) -> str` in this file. Copy the incoming history, add the same brief instructions and user request, then run your manual loop. Validate non-`None` context before the first model call: it must be JSON text containing a string-to-string notes dictionary.

Write two dispatch adapters with the same model-facing names as the framework app:

- `research_company(company)`: with `context is None`, call the shared bounded web search; otherwise return the matching frozen notes. Empty or missing replay notes never trigger online fallback.
- `save_brief(company, markdown)`: call the ordinary writer only in live mode and when the request explicitly asks to save. Replay returns a clear no-write result, including unexpected save calls.

Keep policy and runtime enforcement separate. A prompt asks the model to save only on request; your replay guard prevents writes independently of model behavior.

## 2. Define tools and pair every call with a result — 30 minutes

Write two Chat Completions function schemas. Begin the research schema with:

```python
research_schema = {
    "type": "function",
    "function": {
        "name": "research_company",
        "description": "Return sourced company research or supplied frozen notes.",
        "parameters": {
            "type": "object",
            "properties": {"company": {"type": "string"}},
            "required": ["company"],
            "additionalProperties": False,
        },
    },
}
```

Write the save schema yourself: required string fields `company` and `markdown`, a meaningful description, and no additional properties. Put both in `TOOL_SCHEMAS`. The schema is the interface presented to the model, not the implementation.

Write `dispatch(call, context)` using an explicit allowlist. Parse `call.function.arguments`, require an object, validate the named strings and allowed keys, then execute the matching adapter. Unknown names or malformed arguments must fail clearly. Never use `eval`, dynamic imports or arbitrary function lookup.

Inside a loop capped at six model calls, use this exchange shape:

```python
response = client.chat.completions.create(
    model=os.environ["OPENAI_MODEL"], messages=messages, tools=TOOL_SCHEMAS
)
message = response.choices[0].message
messages.append(message.model_dump(exclude_none=True))
for call in message.tool_calls or []:
    result = dispatch(call, context)
    messages.append({
        "role": "tool", "tool_call_id": call.id, "content": result
    })
```

You write the loop and its stop conditions. Return the final text when there are no tool calls. Raise a clear limit error after six model calls without a final answer. Handle every tool call in a response before making the next model call; one response can request several tools.

If execution fails and you continue, append a safe failure result for that call's ID too. If you abort the request instead, raise without making another model call. Do not continue with an unmatched call. A successful result for one tool cannot stand in for another tool's result.

## 3. Put spans around the actual work — 30 minutes

Add `register` from `arize.otel`, `using_attributes` and `get_llm_attributes` from `openinference.instrumentation`, and `Status`/`StatusCode` from `opentelemetry.trace`. Register `project_name="fde-manual"` and get your tracer after configuration loads. Add no auto instrumentor.

Reuse the request-boundary pattern from Module 1: one AGENT `chat_turn` around the loop, one session UUID per terminal conversation, and `using_attributes(session_id=..., metadata={"app_version": "manual-loop", "environment": "training"}, tags=["se-research"])`. Give the root input/output values. Business metadata is separate from the model's `messages` list.

Within each loop iteration, open a CHAIN `turn`. Inside it, wrap the model request in an LLM `llm_call`; wrap each dispatch execution in a TOOL span named for the tool. Record inputs before the operation and outputs afterward. The kinds enable the `set_input`/`set_output` helpers. An untyped OTel span can instead use ordinary `set_attribute("input.value", text)` and `set_attribute("output.value", text)`.

Inside the LLM span, after the response arrives:

```python
llm_span.set_attributes(get_llm_attributes(
    system="openai",
    model_name=response.model,
    input_messages=messages,
    output_messages=[message.model_dump(exclude_none=True)],
))
```

Capture this call's input messages before appending its response/tool results. Add prompt, completion and total counts from `response.usage` when present; leave unavailable usage absent. Record tool schemas in the LLM attributes when available. On each TOOL span, set `tool.name`, `tool.description` and `tool.parameters` to its schema's parameter definition. Put the actual arguments in its input and actual result in its output.

## 4. Run, compare and break one exchange — 20 minutes

Write the terminal loop yourself, retaining user/assistant history between turns. Within a request retain all assistant/tool exchanges. Flush the provider in `finally` and shut it down when the process exits.

Run `uv run python manual_app.py` with `context=json.dumps(NOTES)`. Ask for a Cedar Robotics brief and a follow-up. Print the root trace ID. In Arize AX, find `fde-manual` and compare with the framework project using the same question, notes and model.

Look for `chat_turn > turn > llm_call` plus the tools actually executed beneath that turn. A later model call belongs to the next turn. Compare model messages, source notes, tool arguments/results, root I/O, session grouping and usage. Exact span counts need not match framework wrappers.

This simpler loop synthesizes its brief instead of running a separate writer agent. Compare visible work; the architecture also differs, so these timings do not isolate instrumentation overhead.

Temporarily omit one tool result before the next model call. Observe the protocol failure, then restore pairing. Next force a synthetic lookup exception inside its TOOL span. Record its exception event and ERROR status, return an approved failure message if continuing, and verify that message has the correct `tool_call_id`. Do not send raw exception details to the model. Restore the working app.

## Three checkpoint questions — 20 minutes

1. Why must every requested tool call receive its own result before the next model call, and what bounds this loop?
2. Which parts of your trace came from OpenTelemetry, and which attributes supplied OpenInference meaning or application context?
3. What did automatic capture add or omit compared with your manual trace, and which evidence informs your instrumentation recommendation?

## What to note

Keep one auto/manual trace pair, your expected tree, one paired call/result example, model/usage comparison, session/metadata evidence and the forced failure. State any API compatibility difference.

## Done evidence

Show an actual bounded manual tool cycle, meaningful LLM and TOOL attributes, a multi-turn session and a recorded failure in AX. Local scripted tests are useful preparation, but do not count them as live model or Arize evidence. Continue to [context propagation](04-context-propagation.md).

## Primary sources

- [OpenAI: function calling](https://developers.openai.com/api/docs/guides/function-calling).
- [OpenTelemetry: Python instrumentation](https://opentelemetry.io/docs/languages/python/instrumentation/).
- [OpenInference: semantic conventions](https://github.com/Arize-ai/openinference/blob/main/spec/semantic_conventions.md).
