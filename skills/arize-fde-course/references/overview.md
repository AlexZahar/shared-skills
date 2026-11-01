# Arize FDE foundations: build an SE Research Assistant

Build the [SE Research Assistant](SCENARIO.md) from the first example in the original challenge: research a company, draft a sourced pre-call brief, handle follow-ups and save the brief on request. Keep that application while you inspect traces, route telemetry, test privacy, evaluate answers and compare one change. You write the code and run the exercises.

Plan for **four focused days**, with a target of 21 exercise hours plus three hours of troubleshooting. You need working Python and the access listed in [setup](00-setup.md). The route follows the completed research, instrumentation, collector and evaluation exercises; production deployment and large benchmarks can follow real customer needs.

Use AX UI and exports throughout. Chapter 7 temporarily adds Jaeger to compare a full reference with AX's filtered pipeline; later chapters continue with AX-only delivery.

This skill packages the reviewed course for a tutor and learner. Human time boxes remain provisional. [Maintainer notes](maintainer-notes.md) record verification, known execution gaps and update rules.

## The sequence

Every chapter follows the same loop: predict, write the smallest change, run it yourself, inspect evidence, explain the result, and record a short note. Its three questions test your explanation rather than your memory of commands.

| Chapter | What you do and why it comes here | Budget |
|---|---|---|
| [0. Setup](00-setup.md) | Prove account, endpoint, and export access with synthetic spans before spending model calls on debugging. | 1 h |
| [1. Agent and traces](01-agent-and-traces.md) | Build the SE Research Assistant with research and save tools. Connect live sources, model output, root I/O and sessions. | 2.5 h |
| [2. Delegation, cost, and failures](02-context-cost-and-failures.md) | Delegate research and writing, inspect the context boundaries, exercise a limit and separate execution failures from unsupported answers. | 2 h |
| [3. Manual instrumentation](03-manual-instrumentation.md) | Write the bounded tool loop, pair calls with results and instrument it. Compare against framework capture. | 2 h |
| [4. Context propagation](04-context-propagation.md) | Join two processes into one trace, then omit the header. Parent relationships must exist before a collector can preserve them. | 1 h |
| [5. Collector and delivery](05-collector-and-delivery.md) | Fill and fix the SDK queue, configure your collector, break a hop and verify AX delivery. | 2.5 h |
| [6. Privacy controls](06-privacy-and-filtering.md) | Check fake fields, events, hiding and synthetic-ID hashing before adding destinations. | 1.5 h |
| [7. Fan-out and parent remapping](07-fanout-and-parent-remap.md) | Use a temporary full-reference pipeline to prove AX's plain-filter orphan and repaired parent, then resume AX-only delivery. | 2.5 h |
| [8. Evaluation data](08-evaluation-data.md) | Inspect UI/export and Skills results; label four decisions, four answers and two full conversations. | 2.5 h |
| [9. Evaluators and judges](09-evaluators-and-judges.md) | Create judges through the CLI, score all three scopes, then compare Playground prompts against human labels. | 2 h |
| [10. Experiments and handover](10-experiments-and-handover.md) | Rerun the app on the four fixed answer cases and demonstrate the full evidence trail. | 1.5 h |

The chapters total **21 hours**, plus three hours reserved for debugging, access problems and consolidation: **24 focused hours**. A practical four-day split is 0–2; 3–5; 6–7; then 8–10. Adjust around access and build delays; do not hide extra work in an uncounted evening. Notes and checkpoints are inside chapter budgets. These are estimates until a new FDE completes the live route.

If blocked for 15 minutes, record the problem and ask your tutor or onboarding owner. Use the debugging reserve. Keep total work within 24 focused hours. Use the remaining time to finish evidence before choosing an extension. The time target needs a newcomer pilot.

## Keep the evidence small

Keep private progress in `.fde-course/notes.md` in your exercise workspace, using the [notes template](../assets/notes-template.md). Keep one entry per chapter. A trace link, a changed field, a prediction versus observation, and a limitation usually say more than a transcript of commands.

Use approved public-company information for live research. Use fabricated data for privacy and planted-failure tests. Keep credentials, private customer information and raw exports out of Git. Record model and package versions when they affect a result. A synthetic fixture can have an exact count; a live model can take a different path.

The same app has live and replay modes. Live research proves the web path works. Recorded source notes freeze retrieval inputs for later evaluations and experiments; you still generate new model answers. Those comparisons measure behavior over fixed research, not live-search freshness or completeness.

The core executes **decision, whole-answer and complete-session judgments** using recorded-output datasets and experiments. Native project backfill, continuous monitoring and automatic dataset session grouping are separate product paths; the original session did not validate them. Keep that distinction when presenting results.

## Small glossary

- **OpenTelemetry (OTel):** the machinery for creating and exporting telemetry.
- **OpenInference:** shared attribute names and kinds that describe AI work on OTel spans.
- **Span:** one recorded operation, such as a lookup or model call.
- **Trace:** related spans for one request, connected by parents.
- **Session:** traces grouped by a shared conversation identifier.
- **Propagation:** carrying the active trace context across a boundary so the receiver can create the right child.
- **Fan-out:** delivering the same received telemetry to multiple backends.
- **Parent remapping:** reconnecting a retained span to a known retained ancestor after filtering removes its original parent.
- **Evaluation:** an assessment of behavior or output against a criterion.
- **Evaluator:** the rule, code, or model prompt that performs that assessment.
- **Dataset:** fixed example rows used for repeatable comparisons.
- **Experiment:** outputs from running a task on a dataset, with evaluation results attached.

## Install and start

Share the complete `arize-fde-course` folder; a separate repository is optional. Copy it into the client's skill directory: `~/.agents/skills/arize-fde-course` for this Codex setup, or `~/.claude/skills/arize-fde-course` for Claude Code. Keep the nested references and assets intact, then start a new chat.

Invoke `$arize-fde-course` in Codex or `/arize-fde-course` in Claude Code. A plain request also works: “Use arize-fde-course to start or resume my Arize FDE foundations course.”

Choose your own exercise folder outside the installed skill. The tutor guides one action at a time and records your progress; you write the code, configuration, labels and commands. On resume, provide that workspace so the tutor can read `.fde-course/notes.md`. Account access, tools and credentials belong to each learner; installing a skill supplies none of them.

## Finish with a 15-minute handover

Show the sourced brief, follow-up, requested save, manual loop, propagated trace, collector/privacy evidence, saved Chapter 7 paired exports, orphan/remap comparison, three scored scopes, judge A/B and one app change. Explain a customer recommendation, its evidence, one limitation and your next check. This handover is included in Chapter 10. The [pilot review](maintainer-notes.md#validation) records validation and remaining release checks.
