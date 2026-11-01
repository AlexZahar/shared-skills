# Maintainer notes and troubleshooting

Use this reference when an exercise fails, before live judging, when checking readiness claims or when maintaining the skill. Read the relevant section; learners follow the numbered modules.

## Scope and maintenance

This bundle is the maintained course source. Its eleven modules preserve the reviewed SE Research Assistant sequence, learner-owned work, three questions per module and the 21-hour exercise plus three-hour debugging target. Human timing remains unverified. The earlier standalone guide is a packaging source snapshot; future course edits belong here.

AX is the primary backend and UI. The learner configures their own collector, temporarily compares a full Jaeger branch with AX's plain-filter/remapped branch, then restores AX-only delivery. Manual instrumentation, cross-process propagation, queues, privacy, three recorded evaluation scopes and fresh app experiments remain required. Native project backfill, continuous monitoring and automatic session grouping are separate workflows.

Keep modules as guidance and short seams. Do not ship a completed learner application, historical checkpoint answers, private account IDs or pilot outputs. Preserve small datasets: four decisions, four answers and two full sessions. The inspection dataset and five-row code-test scratch data serve different purposes and do not change that frozen evaluation set.

Select workspace endpoints and approved tool-capable models per learner. Credentials, accounts, CLI profiles, integrations, Docker and browser control are not supplied by this skill. A learner can perform UI steps in their own browser; an agent browser plugin is optional, not a course prerequisite. Check available tools rather than assuming one exists because another skill names it.

Update the relevant module for a demonstrated blocker or misleading instruction. Preserve its evidence and checkpoint intent. Keep historical validation separate from a learner's completion record. Test changed contracts; avoid another full agent pilot or new requirements for wording-only edits.

Before sharing: validate frontmatter, internal links and snippet syntax; confirm all eleven modules and 33 questions remain; keep references/assets inside the folder; inspect the archive for credentials, personal paths and progress files. Zip the complete `arize-fde-course` folder. No separate course repository is required. Each client can install the same folder through its normal skill mechanism.

## Tested runtime baseline

The module pins were checked in the live and browser pilots on 2026-11-01, not promised as universally current versions. Check installed help and source if a version differs rather than silently replacing the exercise.

- Python 3.12; `arize-otel` 0.14.1; `openai-agents` 0.24.0; `openai` 3.37.0.
- OpenInference instrumentation 0.1.72; Agents instrumentor 2.6.0; OTel SDK 1.45.1; dotenv 1.2.4; Tavily 0.8.5; AX CLI 0.39.0.
- Stock collector 0.164.0. Pinned filter-remap source `cacf2d2ecae0fd6db62f92c07a9096dc78b5c5f6` builds components 0.150.0; validate again at the image switch.

## Troubleshooting by symptom

| Symptom or misleading signal | Next check | Module |
|---|---|---|
| Root input/output helper raises without a semantic kind | Open the root with the intended OpenInference kind; generic children can use ordinary attributes | [0](00-setup.md), [3](03-manual-instrumentation.md) |
| Delegated tool registration or context is unclear | Give adapters their own descriptions; inspect actual arguments/returned notes, including writer input | [1](01-agent-and-traces.md), [2](02-context-cost-and-failures.md) |
| Session ID present but follow-up forgets earlier turns | Inspect model messages; session grouping is not history or propagation | [1](01-agent-and-traces.md), [4](04-context-propagation.md) |
| Replay searches or writes files unexpectedly | Only `context is None` permits live work; validate JSON text before Runner, including empty mappings | [1](01-agent-and-traces.md), [10](10-experiments-and-handover.md) |
| Manual tool loop gets a protocol error | Pair every proposed call ID with its result before the next model request; preserve loop bounds and safe failures | [3](03-manual-instrumentation.md) |
| Conceptual propagation example uses an unavailable import | Use the public `opentelemetry.propagate.inject/extract` APIs in the checked module | [4](04-context-propagation.md) |
| Local flush succeeds but AX has no trace | Distinguish SDK queue/export, collector acceptance, backend retries and actual targeted AX export | [5](05-collector-and-delivery.md) |
| Fresh disk-queue volume fails at startup | Include `create_directory: true`, a writable lab volume and the documented temporary user; recover the same trace ID | [5](05-collector-and-delivery.md) |
| Mounted collector YAML changes but behavior does not | Validate the whole config and explicitly restart; Compose up alone may retain the old process | [5](05-collector-and-delivery.md), [7](07-fanout-and-parent-remap.md) |
| Custom collector fails after image switch | Its manifest lacks standard `filter` and `file_storage`; configure `health_check` and service reference | [7](07-fanout-and-parent-remap.md) |
| Hiding flag silently has no effect | Correct name is `OPENINFERENCE_HIDE_INPUT_MESSAGES`; check custom copies/events separately | [6](06-privacy-and-filtering.md) |
| CLI export has no Events | Inspect AX Events UI; absence from an incomplete export is not redaction evidence | [6](06-privacy-and-filtering.md), [7](07-fanout-and-parent-remap.md) |
| Retained span has a missing parent | Compare actual IDs before/after plain filtering and remapping; missing propagation and missing ancestry are different problems | [4](04-context-propagation.md), [7](07-fanout-and-parent-remap.md) |
| Dataset bulk export fails despite accessible rows | This tiny course uses bounded REST export with exact 4/4/2 counts and versions; incomplete data is not a pass | [8](08-evaluation-data.md) |
| Exported history reaches the provider as characters | Decode JSON text and validate message objects before copying/passing history | [8](08-evaluation-data.md), [10](10-experiments-and-handover.md) |
| Heading evaluator receives text or duplicate values | Decode serialized lists once, validate their shape and use distinct run metadata/mappings | [9](09-evaluators-and-judges.md), [10](10-experiments-and-handover.md) |
| Scratch JSON has an extra quoting layer | Keep a column's type consistent. Put serialized test values in a consistently string-typed field; repair the fixture instead of repeatedly decoding | [9](09-evaluators-and-judges.md) |
| No arbitrary-input Test button in code editor | Use in Task or dataset Add Evaluator, select real scratch rows, map arguments, then Test Code On Examples | [9](09-evaluators-and-judges.md) |
| Baseline selector missing in comparison table | Select it in the dataset's Experiment Analysis view before opening comparison | [9](09-evaluators-and-judges.md), [10](10-experiments-and-handover.md) |
| Task completed or averages appear, but rows are missing | Join IDs and inspect actual labels/counts; neither task state nor an average establishes a complete denominator | [9](09-evaluators-and-judges.md), [10](10-experiments-and-handover.md) |

## Validation

The technical pilots used fresh agent-written exercise files; the browser pass reused their training data in authenticated AX. These were agent pilots, not proof of a novice's understanding or completion time. Model-path counts are observations, not required counts for another implementation; the four-span collector fixture has exact expected counts.

| Area | Established evidence |
|---|---|
| Application | Live public-company research, follow-up, requested save and replay boundaries; actual automatic, delegated and manual AX traces |
| Propagation and queues | Joined 2 versus separate 1/1 AX roots; SDK exports 3/11 versus 11/11; original disk-queued four-span trace recovered |
| Collector and privacy | Own configured collector; paired full 4/4, plain-filter orphan 2/4 and repaired 2/4; final AX-only trace delivery; masked attributes and three masked Events visible in AX |
| Evaluation | Actual 4/4/2 datasets and ten original recorded judgments; direct-provider A/B with eight AX agreement labels; fresh four-row baseline and candidate with both checks scored |
| Browser | Loaded trace/session/Agent Graph views; two selected answer roots produced two dataset rows matching export; thirteen code previews gave expected results; same four IDs and scores verified in comparison UI |

The measured app change removed a planted heading defect. Format passes changed 2/4 to 4/4; support passes changed 2/4 to 3/4. That small teaching set does not establish production improvement. Reference labels and output reviews were agent-assigned, not independent human ground truth.

### Remaining execution gaps

- The browser Playground A/B made one Run All attempt on four rows per variant. Both experiments existed with null outputs; B showed execution queue timeouts. Successful Target generation, structured label selection and agreement scoring on those outputs remain unverified. Accepting a custom `output.label` mapping is not proof it works. Inspect actual output when a learner's run succeeds.
- The old corrected recorded-answer format rescore later returned four labels. Its four support labels remained absent after `DeadlineExceeded`. This is separate from the ten completed original scope judgments and the scored app comparison; no job was retriggered to force a pass.
- These observations are dated pilot results, not claims that every workspace currently fails. Classify a new failure from its own evidence. Record scope, IDs and missing counts, apply the course blocker threshold and involve the onboarding owner without an open-ended platform investigation.
- Native session grouping/backfill and human timing were not validated. The course's complete-session criterion uses a recorded conversation as one dataset row; do not infer a native feature from that exercise.

No credentials, private training identifiers, raw exports, browser screenshots, completed learner code or checkpoint answers are included in this skill. The local pilot journals remain separate from the distributable course.
