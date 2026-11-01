# 2. Delegate research, inspect cost and expose failures

**Time: 2 hours, including notes.** Outcome: show delegated research, distinguish execution failure from unsupported output, and explain a run's cost from evidence.

## Why now and prerequisites

Use the SE Research Assistant from [Module 1](01-agent-and-traces.md). Start with its frozen company-note context, so experiments do not depend on today's search results. Keep the same model. Run a small live comparison afterward only if it resolves a remaining question.

Three distinctions matter: model-visible messages differ from application runtime context; span status differs from answer quality; and token count differs from cost.

## Try it

### 1. Put research behind an agent tool — 25 minutes

Create a small `researcher` agent in `app.py`, above the top-level `agent` construction. Set `model=os.environ["OPENAI_MODEL"]` explicitly so it uses the same selected model. It uses the retrieval adapter, registered with `name_override="retrieve_research"`. Its instructions retrieve company notes, keep sources and return a concise factual summary. It should not write the final brief or save a file.

Replace the orchestrator's direct research function tool with:

```python
research_tool = researcher.as_tool(
    tool_name="research_company",
    tool_description="Research the named company and return sourced notes for the brief.",
    max_turns=3,
)
```

Keep the save adapter. Add a small writer agent using the selected model, the four scenario headings and only research supplied in its input. Expose it with `writer.as_tool(tool_name="write_brief", tool_description="Turn supplied sourced notes into a pre-call brief.", max_turns=2)`. The orchestrator now coordinates research, writing and requested saving. Write the writer's instructions and update the tool list yourself.

Keep `research_once` unchanged. The researcher receives runtime context for retrieval, but not the parent's conversation messages. The writer must receive actual returned notes and focus in its model-visible tool input; a span relationship does not pass those facts.

Run one frozen-note request. Find the orchestrator's call arguments, nested researcher input, retrieval result and returned research summary. Compare those with what the orchestrator uses to draft the brief. Locate the original source of a factual claim through both boundaries.

**Look for:** what is delegated, what the parent actually passes, and what comes back. If no delegation occurred, do not count the test as passed; request one explicit research step and inspect again. The research agent receives generated input; it does not automatically inherit the conversation.

### 2. Explain one run's cost — 20 minutes

For this same request, make one row per LLM span: model, input tokens, output tokens, cached input if reported, and cost if available. Do not add inclusive parent totals to child totals. Missing cost is unavailable evidence, not zero.

Compare root wall time with nested operations too. A parent's duration includes its children; summing every span's duration double-counts elapsed time and does not measure provider inference alone.

Compare with your earlier single-agent trace using the same notes and model. The architecture added model work; explain whether your particular run used more calls or context. Do not claim a reliable cost saving from a single comparison. Input, cached input and output can carry different prices, so total tokens alone cannot explain a bill.

### 3. Exercise the limits — 15 minutes

Temporarily change the outer Runner's cap from 5 to 1 and ask it to delegate research. If the model calls the research tool, inspect what happens when the parent needs another model turn. Catch `MaxTurnsExceeded` from `agents.exceptions` outside `chat_turn` if you want a clean terminal message. Restore the cap to 5.

The nested researcher's cap of 3 is separate. Explain why a parent turn limit does not directly equal the total number of LLM calls across nested agents. A turn cap also does not replace timeouts or a spend budget. If the model answered without a tool, the intended limit path was not tested; refine once rather than running repeatedly.

### 4. Return an error, then raise it — 25 minutes

At the start of your `research_company` retrieval adapter, before either source branch, add a temporary `LOOKUP_MODE` fault. Import `os` in `app.py` if needed:

```python
if os.environ.get("LOOKUP_MODE") == "returned-error":
    return "Research unavailable. Tell the user the brief is incomplete."
if os.environ.get("LOOKUP_MODE") == "raised-error":
    raise RuntimeError("Synthetic research outage")
```

Run the two modes against frozen notes and a request that actually retrieves. Inspect the inner tool span, nested agent, outer agent tool, next model input and final answer. Record actual status and messages; one red tool does not imply every parent becomes ERROR.

Returning an error-shaped string completes that Python function normally. Raising activates the SDK's tool-error path; its model-facing text may omit the original cause. In `app.py`, write a short `failure_error_function` for the inner retrieval function tool that tells the model research is unavailable and not to retry. Use only the synthetic reason, not raw exception details. Rerun once, then remove fault branches.

**Look for:** an execution signal versus the recovery message the model receives. Repeated calls are a finding to explain, not a retry-rate estimate from one run.

### 5. Inspect a green but unsupported answer — 15 minutes

Use fictional notes that omit a revenue figure. Add a temporary bad instruction requesting an invented revenue claim, then inspect the answer against the notes and its trace status. If the model refuses, use a clearly labeled corrupted answer solely as a judge-calibration example. Do not call that a real application failure.

Identify the unsupported claim and define a future evaluation question that would catch it. Restore the real instructions. Facts from the web may also be wrong or stale; successful execution and a URL are not proof of factual correctness.

## Three checkpoint questions — 20 minutes

1. What context reached the researcher, what returned to the orchestrator, and where could facts be lost or altered?
2. How did returned error text and a raised exception differ in the trace and the model-visible recovery?
3. Which fields explain your cost comparison, and why do parent limits or total tokens alone not settle it?

## What to note

Keep one delegated trace, the actual input/output at each boundary, token/cost breakdown, limit observation and two failure-mode results. Add an unsupported-claim example and evaluation criterion. Record which results used replay and which used live search.

## Done evidence

Show research and writer delegation, requested saving and their actual inputs/outputs. Compare the raw trace tree with AX's Agent Graph: graph edges can depend on semantic graph attributes as well as execution spans. Diagnose those attributes before applying a historical workaround. Collector parent remapping changes exported trace parent IDs, a separate mechanism. Explain one execution failure separately from an answer-quality problem and restore the working app before [manual instrumentation](03-manual-instrumentation.md).

## Optional

A custom Agent Graph processor and deeper retry matrices are version-specific investigations after the required graph/trace comparison. Do not apply a workaround when the observed graph is already correct.

## Primary sources

- [OpenAI Agents SDK: agents as tools and error handling](https://openai.github.io/openai-agents-python/tools/).
- [OpenAI Agents SDK: running agents and limits](https://openai.github.io/openai-agents-python/running_agents/).
- [OpenAI Agents SDK: usage](https://openai.github.io/openai-agents-python/usage/).
