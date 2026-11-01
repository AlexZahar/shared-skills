# Shared scenario: the SE Research Assistant

Build the first use case from the onboarding challenge: an assistant that researches a company and prepares an SE for a call. Keep this application throughout the course. The learner writes the tools, orchestration, instrumentation and checks; the guide supplies small examples and observable goals.

## The application you will build

A user names a company. The assistant researches it, returns a short pre-call brief, handles a follow-up and saves the brief only when requested. Use four brief sections: Overview, Recent developments, Potential pain points, and Questions to ask. Separate sourced facts from hypotheses; a plausible pain point is not a verified customer requirement.

The core tool boundaries are:

- `research_company`: obtains bounded web results in the live exercise, or returns recorded notes in a replay.
- `save_brief`: writes an explicitly requested brief into the exercise's own `briefs/` directory.

In Module 1, one top-level agent coordinates retrieval, synthesis and saving. In Module 2, put research behind a small researcher agent exposed as a tool. Inspect what it receives and what returns to the orchestrator. Add a writer agent as a tool too, and inspect the research notes it receives before it drafts the brief.

## Live research and controlled replay

These are two modes of the same assistant, not two course projects:

| Mode | `research_once` context | Source of evidence | What it demonstrates |
|---|---|---|---|
| Live | `None` | Actual web search results with URLs | Real research, follow-ups and one requested save |
| Replay | JSON string mapping normalized company names to frozen notes | Recorded research notes or clearly labeled fictional fixtures | Repeatable failure tests and application comparisons |

Start with one live company request and one follow-up. Do not turn onboarding into a research benchmark. Capture the exact research notes returned to the application, source URLs and capture time. Those become a fixed input for later comparisons. Search snippets are evidence of what the tool supplied, not proof that every source claim is correct.

Fictional company notes remain useful for deliberate faults and privacy tests. Label them as synthetic; do not present them as real web research. In replay, do not send new search requests or write files. This makes it possible to change one application behavior without the web changing underneath the test.

## Stable application interface

Keep `research_once(question, context, history=None) -> str` callable by both the terminal loop and experiment runner. `None` selects live research; a JSON string selects replay. Copy the incoming history and never pass human labels or expected answers to the app.

The live CLI uses one session ID across its turns. The experiment runner supplies fixed history per example and uses the same task function. A replay experiment tests behavior on frozen research inputs. It does not prove that retrieval or the complete live web workflow improved.

## Completion

Show one live research result with sources, one follow-up, a requested saved brief, and a delegated research trace. Then use frozen notes to inspect instrumentation, delivery, privacy, evaluators and experiments.

The full route includes required context propagation, a configured collector, SDK queue saturation, privacy, parent remapping and three recorded evaluation scopes. AX is the main workspace. Module 7 temporarily adds a second backend as the full reference for filtering and remapping; return to AX-only delivery afterward. Plan 21 exercise hours plus three hours of troubleshooting across four focused days. Validate that estimate with a newcomer pilot.
