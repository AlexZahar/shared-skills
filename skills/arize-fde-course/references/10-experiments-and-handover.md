# 10. Rerun the application and explain the result

**Time box: 1 hour 30 minutes.** Bring the frozen dataset export, your two tested evaluators, and one application change you can explain.

**Why this comes last:** you have evidence, human expectations and a checked measuring tool. Now keep the test fixed while changing the application, then show another FDE what you found.

## Try: make the experiment call your real application — 15 minutes

Create a small local runner, `evals/run_app.py`, using the Python environment that runs your assistant. Create an empty `evals/__init__.py`. Run it as a module from the exercise repository root so the `app` import resolves. It reads `data/exported-answers.json`, calls your existing `app.research_once` once per example, and takes the output path as its first command-line argument.

Use this seam inside the loop:

```python
import json
from copy import deepcopy
from app import provider, research_once

row = record["additional_properties"]
history = row["history"]
if isinstance(history, str):
    history = json.loads(history)
if not isinstance(history, list) or any(
    not isinstance(item, dict)
    or not all(isinstance(item.get(key), str) for key in ("role", "content"))
    for item in history
):
    raise ValueError("history must be a list of role/content messages")
answer = research_once(
    row["question"],
    row["context"],
    history=deepcopy(history),
)
```

`record` is one exported example. Confirm that shape against your export. The list may be serialized by the dataset API; copying its JSON string would give the app text instead of messages. Before each call, require `context` to be a string that parses as a JSON object with string keys and values; reject `None` or malformed input. That keeps the research adapter in replay mode. Copy history to isolate examples; never pass the whole row to the model. Verify replay cannot call live search or write a brief, even if an unexpected tool call occurs.

For each result, write a dictionary with these fields:

| Run field | Value |
|---|---|
| `example_id` | The exported example's top-level `id` |
| `run_input` | `row["question"]` |
| `run_context` | `row["context"]` |
| `output` | The new `answer` from the application call |
| `run_sections` | Decode `row["required_sections"]` if it is JSON text, then validate a list of strings for the format evaluator |
| `run_case_id` | The corresponding local identifier |

Save the dictionaries as a JSON array. The `run_` names keep experiment fields distinct from dataset columns, as in Module 9. `run_sections` is attached after the call; it never enters application input. Likewise, do not pass `observed_output`, human labels or label explanations to the application.

Check locally that serialized `[]` reaches the app as an empty history, a serialized conversation reaches it as message objects, and malformed history is rejected before the app runs. Add two small assertions before writing: one result per exported example, and no duplicate `example_id`. Let an application exception stop the run. Call `provider.force_flush()` in `finally` to export the last spans. Write the loop yourself; ask a tutor to explain errors.

## Test: capture and upload the baseline — 15 minutes

Before recording the baseline, reproduce one known answer failure. If necessary, plant a repeatable formatting defect: remove a required heading from the returned text in `research_once`. Confirm your format check catches it, and mark the defect as planted. Keep this baseline version until you capture its outputs.

Run that application against all four fixed answer examples:

```bash
uv run python -m evals.run_app data/baseline-runs.json
```

Record the application version, model, settings and input file. Check one output against its new trace. Reusing `observed_output` would test the evaluator again, not rerun your application.

Upload the actual new outputs:

```bash
ax experiments create --name 'YOUR_HANDLE-baseline' --dataset 'YOUR_HANDLE-answers' --space 'YOUR_SPACE_ID' --file data/baseline-runs.json
```

This creates a real Arize experiment from results you executed locally. The command uploads records; it does not execute the application. Check for four rows and the frozen dataset version. Keep that dataset unchanged.

Inspect the four answer results. If the behavior is intermittent, record that rather than assuming it will fail every time. A planted defect demonstrates the comparison method; it is not a product bug.

## Change: one application behavior — 15 minutes

Write a one-sentence prediction: which case should change, and why? Edit one instruction or application behavior yourself. Keep the notes fixture, input questions, fixed histories, model and evaluators unchanged. Do not feed failure labels or the reference answers into the application prompt.

Rerun every example in a fresh process using the same export. The runner must call the changed application again:

```bash
uv run python -m evals.run_app data/candidate-runs.json
```

```bash
ax experiments create --name 'YOUR_HANDLE-candidate' --dataset 'YOUR_HANDLE-answers' --space 'YOUR_SPACE_ID' --file data/candidate-runs.json
```

Verify the same four example IDs and the same dataset version in both experiments. Different inputs invalidate the comparison. A multi-turn row tests the final turn against its fixed prefix. Both experiments rerun the SE assistant with frozen research; neither measures new web discovery or regenerates an entire conversation.

## Look for: improvement, regressions and bad measurement — 20 minutes

From the dataset's Experiments view, open Add Evaluator and select your saved format evaluator and supported-claims judge. Run each on both experiments. Map the code evaluator's `prediction` to run `output` and `required_sections` to `run_sections`. Map the judge's `input`, `context` and `output` to `run_input`, `run_context` and `output`, respectively. Inspect one rendered example before starting the full evaluation.

Use the same saved evaluator versions, model and settings for both application versions. Record those versions before running; do not edit or promote a new judge while scoring. If a task reports zero successes, fix the run or mapping before interpreting any score. A failed evaluation is not a passing application.

Select baseline explicitly in the dataset's **Experiment Analysis** view before opening the comparison table. Read the changed case and every regression across all four answer rows. This small teaching set has no independent holdout; do not claim generalization from improving its score.

Count actual passes/fails for each check, with denominators. Read explanations alongside outputs. `gt_supported` labels the earlier `observed_output`, not every future answer to that question. Human-review the new answers against the frozen rubric before claiming judge agreement; an old label can no longer describe a changed answer. Compare like checks; a judge's pass rate is not application accuracy. Four answer cases demonstrate a method and expose concrete failures; they do not estimate production reliability.

## Show: a short FDE handover — 15 minutes

Show a colleague the live research brief, follow-up and requested save from Module 1. Show a delegated trace, the bounded manual loop, a propagated cross-process trace and one execution failure. Use the saved Module 7 AX/reference full, plain-filter and remapped exports to identify the retained parent IDs; no fresh reference run is needed. Show a wrong answer if one occurred; otherwise use the explicitly labeled synthetic calibration example and state that the model did not produce it. Point to the evidence behind each diagnosis. Draw the earlier two-branch comparison and the current app-to-collector-to-AX path.

Then open the two real experiments. Show the application change, one affected row, the fixed dataset version and the unchanged evaluator. Explain any regression or lack of improvement. Notes and command help are allowed; the goal is a clear, reproducible customer conversation.

Show the decision, answer and complete-session judgments executed in Module 9. Explain their different inputs. Describe them as recorded-row evaluations, not native project backfill, automatic session grouping or production monitoring. The agreement evaluator measured the judge on frozen answers; do not reuse its old labels as truth for newly generated app answers.

## Checkpoint — 10 minutes

1. How do you know both experiments executed different application versions against the same inputs?
2. Which concrete result supports improvement, and what regression or uncertainty remains?
3. What would you verify next before making this recommendation on a customer call?

## What to note

Keep two experiment links, dataset/version, the single application change, evaluator versions/settings and per-case results. End with one recommendation and one limitation. “No improvement” is valid; do not manufacture a win.

## Done when

Both experiments exist in Arize with fresh application outputs. Both checks produced actual results. Another FDE can follow your evidence and explain the measured outcome. A known bad case is caught; any claimed fix is supported by the rerun.

**After the core:** use new independently labeled cases, or configure one online evaluation with a stop step. CI gates and production thresholds remain later work.

Sources: [Experiment CLI](https://arize.com/docs/api-clients/cli/experiments), [Run offline evals](https://arize.com/docs/ax/evaluate/run-evals-on-experiments), [Compare experiments](https://arize.com/docs/ax/develop/datasets-and-experiments/compare-experiments). The [pilot review](maintainer-notes.md#validation) records actual baseline/candidate outputs, scored rows and the verified comparison UI; human timing remains unverified.
