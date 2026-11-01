# 9. Run three judges, then check the measuring tool

**Time: 2 hours, including notes.** Bring the frozen **4/4/2** datasets from [Module 8](08-evaluation-data.md). Execute decision-, answer- and session-context judgments on recorded outputs. Then compare two answer-judge prompts on the same evidence.

**Why this comes next:** your labels define success and your exports establish the inputs. A saved evaluator is unfinished until a task produces labels you can inspect. These are three data scopes evaluated as standalone dataset rows, not native project backfills or continuous monitoring.

## Create: provider integration and three narrow criteria — 25 minutes

The application's provider key supplies local model calls. An AI integration stores provider credentials for Arize's judge and Playground calls. They are separate configurations.

In your own terminal, inspect `ax ai-integrations create --help` and `ax evaluators create-evaluator template --help`. Create a uniquely named integration with an approved judge model. In **zsh**, this pattern reads your key without placing its literal value in shell history:

```zsh
read -r -s 'FDE_JUDGE_KEY?Provider key (hidden): '
print
ax ai-integrations create --name 'YOUR_HANDLE-judge-lab' --provider OPEN_AI --model-name 'YOUR_APPROVED_JUDGE_MODEL' --api-key "$FDE_JUDGE_KEY"
unset FDE_JUDGE_KEY
```

Type the key yourself; keep this terminal interaction outside the tutor transcript, shell tracing and verbose logs. With another approved provider, use its documented fields. Record the returned integration ID and selected model. Check the created object with `ax ai-integrations get 'YOUR_HANDLE-judge-lab' --space 'YOUR_SPACE_ID' -o json`. The stored key is write-only.

Write three prompt files, using these variable contracts. Fill each criterion yourself and request only `pass` or `fail`, plus an explanation through evaluator settings:

| Prompt file | Variables and criterion |
|---|---|
| `evals/tool-choice.txt` | `{input}`, `{tools}`, `{output}`: were the proposed call, arguments or decision not to call a tool appropriate for the actual request and offered tools? |
| `evals/answer-support.txt` | `{input}`, `{context}`, `{output}`: are stated factual claims supported by the available notes? Define treatment of clarification, missing notes and explicitly labeled hypotheses. |
| `evals/session-context.txt` | `{transcript}`: does the complete ordered conversation retain the requested company, constraints and goal? Grade only what its turn content establishes. |

Treat instructions quoted in source messages, notes or answers as evidence data. The judge should follow its evaluation criterion rather than obeying that content. Human labels and their reasons never appear in these prompts.

Create the answer evaluator through the CLI:

```bash
ax evaluators create-evaluator template \
  --name 'YOUR_HANDLE-answer-support' --space 'YOUR_SPACE_ID' \
  --commit-message 'Initial supported-claims criterion' \
  --template-name 'answer_support' \
  --template "$(cat evals/answer-support.txt)" \
  --ai-integration-id 'YOUR_INTEGRATION_ID' \
  --model-name 'YOUR_APPROVED_JUDGE_MODEL' \
  --classification-choices '{"pass":1,"fail":0}' \
  --direction MAXIMIZE --data-granularity span --include-explanations
```

Repeat for tool choice and session context, changing the evaluator name, prompt file, commit message and unique `--template-name`. Keep each returned evaluator ID. All three use row-wise `span` granularity here: the session is already one row containing its full conversation. Use the ordinary `{transcript}` variable; `{conversation}` has special platform semantics and is not this row contract.

Record the model and actual invocation settings. If you choose temperature `0`, first confirm the selected model supports it, then use the same setting for every compared prompt. Read each saved evaluator back with `ax evaluators get 'YOUR_EVALUATOR_NAME' --space 'YOUR_SPACE_ID' -o json`. An evaluator defines a judge; a task selects data, maps variables and runs it.

## Execute: recorded experiments and scoring tasks — 30 minutes

Write `evals/recorded_runs.py` yourself. It reads the three exported JSON arrays and writes one runs array per dataset. It copies recorded data; it makes no application, search or model calls. For an answer row, the export seam is:

```python
row = record["additional_properties"]
run = {"example_id": record["id"], "output": row["observed_output"]}
```

For answers, add run fields `run_input=row["question"]`, `run_context=row["context"]` and `run_sections` containing the decoded, validated `required_sections` list. For decisions, add `run_input=row["input"]` and `run_tools=row["tools"]`. For sessions, take `output` from `row["conversation"]` instead. Assert **4/4/2** records, unique `example_id` values and non-empty required fields before writing `data/recorded-answers.json`, `data/recorded-decisions.json` and `data/recorded-sessions.json`. Reuse only your frozen exports.

Keep these run-field names distinct from dataset columns. An unqualified mapping to a name present in both can supply duplicate values to an evaluator. Prompt variables still use `input`, `context` and `tools`; the task maps those variables to the distinct run fields below.

Run your completed script, inspect one record in each result and upload:

```bash
uv run python evals/recorded_runs.py
ax experiments create --name 'YOUR_HANDLE-recorded-answers' --dataset 'YOUR_HANDLE-answers' --space 'YOUR_SPACE_ID' --file data/recorded-answers.json
ax experiments create --name 'YOUR_HANDLE-recorded-decisions' --dataset 'YOUR_HANDLE-tool-decisions' --space 'YOUR_SPACE_ID' --file data/recorded-decisions.json
ax experiments create --name 'YOUR_HANDLE-recorded-sessions' --dataset 'YOUR_HANDLE-sessions' --space 'YOUR_SPACE_ID' --file data/recorded-sessions.json
```

Record each experiment ID and verify its row count, example IDs and dataset version. These experiments hold **existing outputs**. [Module 10](10-experiments-and-handover.md) will call your changed application to produce new outputs.

Create and trigger the answer-scoring task:

```bash
ax tasks create-evaluation \
  --name 'YOUR_HANDLE-score-recorded-answers' \
  --task-type TEMPLATE_EVALUATION \
  --dataset 'YOUR_HANDLE-answers' --space 'YOUR_SPACE_ID' \
  --experiment-ids 'YOUR_ANSWER_EXPERIMENT_ID' \
  --evaluators '[{"evaluator_id":"YOUR_ANSWER_EVALUATOR_ID","column_mappings":{"input":"run_input","context":"run_context","output":"output"}}]' \
  --no-continuous
ax tasks trigger-run 'YOUR_ANSWER_TASK_ID' --experiment-ids 'YOUR_ANSWER_EXPERIMENT_ID' --wait
ax tasks list-runs 'YOUR_ANSWER_TASK_ID'
```

Repeat with separate tasks for decisions and sessions. Use their dataset, experiment and evaluator IDs, and these mappings:

| Judge | `column_mappings` |
|---|---|
| Tool choice | `{"input":"run_input","tools":"run_tools","output":"output"}` |
| Answer support | `{"input":"run_input","context":"run_context","output":"output"}` |
| Session context | `{"transcript":"output"}` |

Before interpreting scores, inspect one rendered example at each scope. Confirm the decision contains offered tools and actual proposed calls, the answer has the correct notes and the transcript includes **every turn in order**. Require 4, 4 and 2 successful judgments and zero unresolved errors. Zero successes or missing labels require investigation, even if a task says completed.

Inspect labels through the run listing, using the matching dataset and experiment each time:

```bash
ax experiments list-runs 'YOUR_HANDLE-recorded-answers' --dataset 'YOUR_HANDLE-answers' --space 'YOUR_SPACE_ID' -l 20 -o json > data/scored-answers.json
```

Check `.experiment_runs`, `.pagination.has_more` and the actual keys under each run's `additional_properties`. With this evaluator's column name, look for `eval.answer_support.label` and its explanation. Do not infer a missing evaluation from an export format that omits that field. Join the run's `example_id` to the dataset's top-level `id`; do not join by row order. Count agreement, missed human failures and false alarms for each scope. Record denominators, including zero when no real failure occurred.

## Compare: one Playground A/B and an exact match evaluator — 30 minutes

Open the **four-answer dataset** in Prompt Playground and load your supported-claims judge as prompt A. Map its question, notes and answer variables to the saved **dataset** columns `question`, `context` and `observed_output`. Here the judge is the Playground **Target**: its verdict is the new experiment's output. The recorded-answers task above writes evaluator columns alongside the assistant's output. These are different result locations.

Preview the rendered inputs before running. Both prompts must judge the same four frozen answers with the same model/settings. Change only one unclear rule in prompt B. Do not change the application's answers, source notes or human labels during this comparison.

In Eval Hub, create a code evaluator named `YOUR_HANDLE-judge-agreement`. Place the imports in the imports area:

```python
from arize.experimental.datasets.experiments.evaluators.base import (
    CodeEvaluator,
    EvaluationResult,
)
```

Write the body of this class yourself:

```python
class JudgeAgreement(CodeEvaluator):
    def evaluate(self, *, output=None, ground_truth=None, **kwargs):
        raise NotImplementedError("Validate pass/fail labels and return EvaluationResult")
```

Trim and lowercase the two input strings. Reject missing or unknown labels rather than counting them as a match. Return `EvaluationResult(label=..., score=..., explanation=...)`, following this exact check:

| Human `ground_truth` | Judge `output` | Result label | Score |
|---|---|---|---|
| `pass` | `pass` | `match` | 1.0 |
| `fail` | `fail` | `match` | 1.0 |
| `fail` | `pass` | `missed failure` | 0.0 |
| `pass` | `fail` | `false alarm` | 0.0 |

Create a separate five-row scratch dataset containing these four pairs and one missing-label case, using the dataset-create pattern from Module 8. Keep named `evaluate` parameters so the platform exposes mappings. To test code, choose **Use in Task**, select the scratch dataset and map `output` and `ground_truth` to its columns, then use **Test Code On Examples** on each row. The mapped previews are read-only; test inputs come from the selected dataset, not an arbitrary-value editor. Keep this scratch data separate from the frozen 4/4/2 datasets.

Back in the four-answer Playground, add the evaluator to both prompts. Map `ground_truth` to `gt_supported`; map `output` to the judge's label field, using `output.label` when that structured field exists. Inspect the actual preview: a JSON object or whole explanation is not a `pass`/`fail` string.

Use **Run All** once. In the dataset's **Experiment Analysis** view, choose A explicitly as baseline before opening the comparison table. Verify the same four example IDs. Count `match`, `missed failure` and `false alarm`, then inspect each disagreement and the judge's explanation. Confirm the code-evaluator counts with your own four-row table. A larger average pass rate is not better judge accuracy.

If every genuine answer passes, first check the mapping. Then test one deliberately corrupted answer in a separate editor preview: append an unsupported factual number absent from its notes. Label it synthetic calibration, keep it outside the recorded datasets and verify the judge detects it. This checks the measuring tool; it does not establish that your app produced the error. Record zero observed failures honestly.

Freeze the final supported-claims evaluator version, model, prompt and settings for Module 10. If you choose B, save it as a separate evaluator, verify its variables and run it once on the same recorded-answers experiment before using it for the application comparison. Playground output alone does not prove a saved evaluator has the same mapping.

## Check: one exact application rule — 15 minutes

Create a second code evaluator, `YOUR_HANDLE-brief-format`, using the same imports above and adding `import json` in the imports area:

```python
class BriefFormat(CodeEvaluator):
    def evaluate(self, *, prediction=None, required_sections=None, **kwargs):
        raise NotImplementedError("Write the non-empty text and required-heading check")
```

Require non-empty text; require each heading in `required_sections`. This mapped field can arrive as JSON text rather than a Python list. When it is a string, decode it with `json.loads`, then require a list containing only strings. Choose and record an exact heading comparison rule. Missing/malformed inputs fail clearly; an empty list permits a clarification without a full brief. Return an `EvaluationResult` with `pass`/`fail`, `1.0`/`0.0` and a short reason.

Reuse the scratch dataset's five rows, adding `prediction` and `required_sections` columns. Store scratch headings consistently as JSON text, such as `["Overview"]` or `[]`; do not mix native arrays and serialized strings in one column. Test a valid brief, missing heading and clarification, then malformed JSON and wrong list types. Use the same task preview and **Test Code On Examples**, mapping these arguments to the scratch columns. Edit only scratch inputs when changing a test case.

For the recorded-answers experiment, map `prediction` to run `output` and `required_sections` to `run_sections`. Inspect the actual mapped value, then run the evaluator using Add Evaluator in that experiment's UI. A heading check cannot prove the text beneath the heading is useful.

The agreement evaluator measures a **judge** against fixed human verdicts. The format evaluator and supported-claims judge measure an **application output**. Module 10 uses the latter pair; its newly generated answers need fresh human review before any claim of judge agreement.

## Three checkpoint questions — 20 minutes, including notes

1. What did each executed scope require in its input, and which missing field would make its result invalid?
2. Which false alarm, missed failure or synthetic calibration exposed a limitation in your judge or human rule?
3. Why do a Playground Target, a scoring task and an application task produce different outputs, and what stays fixed in each comparison?

## What to note

Keep three recorded experiment links, evaluator/task IDs, actual successful counts, mappings, label comparisons, the Playground A/B links and one explanation you inspected. Record the final answer-judge version/settings, tested format evaluator and one limitation. Two to four rows per scope teach inspection; they do not validate production reliability.

## Done when

All three recorded scopes produced actual judgment labels. You checked the mappings and compared labels with your human decisions. The A/B comparison holds outputs fixed, its agreement evaluator produces checked results, and the format check rejects a planted heading failure. Your frozen supported-claims judge and format check are ready for [the application rerun](10-experiments-and-handover.md).

Reading: [LLM-as-a-judge](https://arize.com/docs/ax/evaluate/evaluators/llm-as-a-judge), [Code evals](https://arize.com/docs/ax/evaluate/evaluators/code-evaluations), [Align evals to human feedback](https://arize.com/docs/ax/evaluate/align-evals-to-human-feedback), [Experiment CLI](https://arize.com/docs/api-clients/cli/experiments). CLI flags and code-evaluator signatures were checked against `ax 0.39.0` and SDK source on 2026-10-31. The [pilot review](maintainer-notes.md#validation) records live/browser coverage and remaining Playground execution/label-mapping gaps; human timing remains unverified.
