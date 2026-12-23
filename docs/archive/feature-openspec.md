# Proposal: feature workflow on OpenSpec

**Status:** the owner accepted the design on 2026-12-03. Its rules are folded into the `Decisions` tables of modules 3, 4, 5, 6, 8, 10, 11 and 13 and of section 18, under the id `2026-12-03-feature-workflow-on-openspec`, which supersedes `2026-11-24-the-feature-workflow-stage-list`. Built so far (checked against the code on 2026-12-03): E1, E2, E3, E4, E6, E7, E8, E9, E10, E11, E12, E13, the `spec` and `archive` stages, `plan`, `doubt`, `review-security` and `review-spec`, the router (E14 to E17, G2 to G8, checked 2026-12-03; G1 wired on 2026-12-20, issue #396), the archived-spec Purpose, lint scoped to the files a task changed (#248), and the profile `root` folder (Q50, with the test wrapper). Item 12 (the security check at load) and item 14 (a rejected plan keeps its branches) are built in PR #320. Built: E5 (the workflow's `policy.checks` denies the repo's check script and test config, per the owner's choice). Built and tested: G8 (a real join conflict routes through `on_conflict`; parallel tracks cannot overlap, so the partial-rerun conflict is limited to shared files). This file stays as the evidence the rows cite, until the build is done.

**Why a file first:** the design takes several sessions. A fresh session continues from this file alone (vision P4).

## How to read this file

A session that starts on `main` needs only this file and the repo. Read in this order.

1. **Repo files this file leans on.** `AGENTS.md` (stop triggers and working rules), `docs/vision.md` (principles P1 to P4), `openspec/specs/shared-contracts/spec.md` (shared contracts), and `openspec/specs/workflows-and-plugins/spec.md` (the workflow format). Every `factory/` and `docs/` path cited below is a path in this repo on `main`.
2. **Section 10A** lists everything still open, with the files and the commands that settle each item.
3. **Section 3** is the table of settled answers. Q is a question the owner answered, E is an engine change, and G is a router gap. Section 11 is what the ADR must carry.
4. **Labels.** Sections are numbered (4B.4) or lettered when the Markdown has no number (a plain `###` heading under 5G is 5G.a, 5G.b and so on, in file order). A figure is `D` for a diagram, `T` for a table and `C` for a file sample, then the section, then its position: `T4B.4-1` is the first table in 4B.4. A row of a decision table has its own id, such as `Q16`.
5. **What is evidence and what is not.** A claim with a file and a line, a command or a date was checked on that date. A claim marked "not tested" or "I expect" was not. OpenSpec results are from a run of the CLI, and the version is named each time.
6. **The review page** that earlier sessions used is not part of this repo. Read this file directly.

## Session log

- **2026-11-30, round 1.** Q1 to Q4 answered (section 3). Open questions moved to section 10.
- **2026-11-30, round 2.** Q5 (feature only, first), Q7 (use the OpenSpec CLI) and E1 (change the engine) answered. Q6 and Q8 stayed open.
- **2026-11-30, round 3.** Q6, Q8, Q9 and Q10 accepted at the recommendation. The owner added to Q6: the plan is multi-track (contract first, then frontend and backend in parallel, each with its own skills), and an orchestrator picks the tracks, each of which can be a runbook. Section 5A holds the draft.
- **2026-11-30, round 4.** Q16 = A (the engine orchestrates from the approved plan). Q17 accepted. The owner's answer to Q18 then required a test gate for each track (section 5B). The owner named Super Board (https://erictechpro.github.io/super-board/) as the model, and wants the factory to do more than development (section 14).
- **2026-11-30, round 5.** Q19 = B (a request with no runbook is one-shot). Q24 accepted. Q25 accepted, with the deck and document fit in section 5C. Q26 accepted.
- **Round 6** is in section 10. Q28 asks how to resolve a conflict between Q16 and Q19. Q29 orders the ADRs.
- **2026-12-01, comparison.** This repo was compared with two other public factory designs (zazencodes v1 and v2, named here as the owner's label for them). Q30 to Q32 came from it. Nothing else in this file depends on that comparison, and its notes were not kept.
- **2026-12-01, round 7.** Q30 and Q31 accepted. Q32 was investigated (section 5D). The owner asked whether a feature should split by language and how to make a runbook composable. Section 5E holds the assessment. Round 8 questions were asked in section 10.
- **2026-12-01, round 8.** Q28 to Q36 accepted at the recommendation. The owner then asked how an ADR works with OpenSpec. Section 5F answers it, and round 9 in section 10 holds the new questions.
- **2026-12-01, round 9.** Q39 to Q42 accepted at the recommendation. The owner asked how ADRs, `openspec/specs/` and OpenSpec relate and how to manage all three. Section 5G answers it.
- **2026-12-01, round 10.** Q11 to Q43 accepted in one answer. Where a question had no written recommendation, the answer below is mine, and the owner accepted it with the rest. Section 11 is now the build list for the ADR.
- **2026-12-01, round 11.** The owner asked for two edits. Section 4 is now two parts, split at "Merged to main" (4A finalizes the spec, 4B is the implementation). Section 11 gets a task that pins OpenSpec to 2.2.0 and re-runs the nine tests. Q46 (the migration ADR) has no answer, and this file does not record it as settled.
- **2026-12-02, round 12.** Part 4B got the feature workflow file, the answers to five questions, a doubt agent and the error paths. The owner asked for one flow on the OpenSpec model, and that draft was reverted: section 5G keeps the Decisions row and the accepted-ADR path. The owner chose option B (the router) for 4B.4. The reverted draft is not kept. The OpenSpec sample is section 5G, under "Sample: one capability in the customized format".
- **2026-12-02, round 13.** The owner asked how one `feature.yaml` serves a full-stack app and a backend-only app, and what happens when no task is configured. Section 4B.8 answers both. It found that languages are detected only at the repo root, and that a change with only `REMOVED` requirements gives an empty plan that passes every gate.
- **2026-12-02, round 14.** On the router gaps (T4B.4-1), the owner accepted G2, G6 and G8, and changed G5 to a schema change. The owner asked about G1, G3, G4 and G7. Section 4B.4.a answers them. The recommendations for G1, G4 and G7 changed, and G3's value is now `owning-tracks`.
- **2026-12-02, round 15.** The owner agreed to teach OpenSpec's shipped skills the factory's format through config, not through the factory's own copies (row `T5G.g-1.r1`). It is Q47 in section 3. It depends on test 10, which is new in the pin task in section 11.
- **2026-12-02, round 16.** The owner committed OpenSpec's shipped skills in `.claude/skills/` (row `T5G.g-1.r2`). It is Q48 in section 3. The install writes the skills and the `opsx` commands there, and the pin change re-runs it.
- **2026-12-02, round 17.** The owner answered the decision page. D1: pin OpenSpec 2.2.0 and commit `.agents/skills/` with its `.claude/skills/` copy (Q48; `init --scope project` writes the copy itself as links). D2: accept G1, G3, G4 and G7 as written. D4: refuse an empty plan and give each `REMOVED` requirement a task (Q49). D5: migrate every module of this repo now (Q46, section 5H). D3 is not sure, with a question that section 10A item 3 answers, and its ADR is `2026-12-02-detect-languages-in-subfolders`.
- **2026-12-03, round 18.** The owner chose option 1 on D3: a language profile may name a `root` folder (Q50). It is folded into module 17A as a `Decisions` row and a body rule, the ADR is deleted, and 4B.8 states the decision. The build is a task. Section 10A has no open owner item.

## 1. Problem

1. **`plan.json` is hard to read and maintain.** The owner reads it only in the decision file, and the approval page shows none of it. The approval packet is fixed template text (`factory/engine/factory_engine/decisions.py:89`), and `page.py` renders only the packet.
2. **No later worker receives the approved plan.** The prompt builder has no section for earlier artifacts (`prompt.py:92`), and the sandbox blocks reads of the factory home, where `plan.json` lives. So `implement` works from the request body, not from the plan the owner approved.
3. **A vague request produces guesses.** The `propose` worker cannot ask, so it fills gaps itself. No gate marks which parts are guesses. The stage has no schema gate, because `approval: human` skips gates (`engine.py:600-607`).

## 2. Goal

A feature run starts from an OpenSpec change that the owner wrote and approved. The factory plans tasks from it, implements them, and archives the change into `openspec/specs/` at merge. Remove `propose` from the feature workflow.

## 3. Decisions so far

| # | Question | Answer | What it means |
| --- | --- | --- | --- |
| Q1 | Form of this document | A markdown draft first, ADR later | This file. The ADR waits until the design is agreed. |
| Q2 | Scope of the change | It changes the engine's processing logic | Q5 sets the reach: feature only, first. |
| Q3 | Who writes the spec | The owner, outside the engine, with skills such as `grill-me` | The engine does not draft specs. A spec is an input to a feature run. |
| Q4 | Where spec and task files live | `openspec/changes/<change-id>/` | The PR shows the files, and later workers read them from the repo. |
| Q5 | Scope of the engine change | Feature only, first | `bug-fix`, `chore` and `_triage` keep their behavior. Other workflows change later, each by its own decision. |
| Q6 | Approval stops | One stop, on `tasks.md` at the end of `plan` | The spec gets its own approval through its PR. The owner also approves the tracks and their order at this stop (section 5A). |
| Q7 | Validator | The OpenSpec CLI | A pinned Node dependency (section 7). A new dependency is a stop trigger, so the ADR names it. |
| Q8 | Where the change id comes from | A `change: <id>` line in the request, stored in a new `Request` field | A shared-contract change ([shared contracts](../../openspec/specs/shared-contracts/spec.md)), so the ADR names it. A `factory` subcommand reads the id and runs `openspec validate <id> --strict`. |
| Q9 | Where the OpenSpec version is pinned | One line in `factory/` config, checked by `factory doctor` | The owner installs `openspec`. The factory never installs it. |
| Q10 | A repo with no `openspec/` folder | The run blocks at `spec` and names `openspec init` as the fix | Chore and bug-fix runs never check for the folder. |
| Q16 | Who the orchestrator is | A: the engine, from the approved plan | The `plan` worker proposes tracks in `tasks.md`. The owner approves them, and the engine builds one task per track. No model decides after the approval (vision P2). |
| Q17 | What a runbook is | A named task template: skill, scope, deny paths, practice packs, model, timeout and helper policy, plus a `gate` list (Q24) | Section 5A. |
| Q18 | How tracks are tested | Each track passes its own tests first, then the whole feature runs an integration test | Section 5B. Needs engine work, because gates exist only on stages today. |
| Q19 | A request with no runbook | B: one-shot, with no `plan` stage and no approval stop | Q28 asks how the engine knows this before `plan` runs. |
| Q24 | A runbook carries its test gate | Yes: a `gate` list, with a loop limit (E11, E12) | Section 5B. |
| Q25 | How far "more than development" goes | Keep this proposal on features, and keep runbooks neutral about the kind of work | Deck and document fit: section 5C. |
| Q26 | What the feature-level test runs | `verify` keeps per-language tests and also runs an optional repo-level integration command | Section 5B. |
| Q30 | Protect the gate's checks from the builder | The gate runs the base branch's copy of the check script and test config, and `feature` denies those files to `implement` | Covered by E5. Protects P1. |
| Q31 | Review skills per runbook | A runbook names its own review skills. The `review` stage builds its tasks from the runbooks of the changed tracks. | Routing follows the runbook the owner approved, not a model's risk score. |
| Q28 | How the engine knows a request has no runbook | A: the request names its runbooks in a `runbooks:` line next to `change:`. A request that names none is one-shot, with no plan. | Narrows Q16: the owner names the tracks, and `plan` splits the scenarios among them. E3 now adds two request fields. |
| Q29 | Order of the ADRs | Feature first, then document, then deck | Accepted. The owner then asked how ADRs fit with OpenSpec: section 5F. |
| Q33 | A track's test command | The runbook asks for a test step, and the engine takes the command from the profile of the language the track changed. A repo can override it. | One `backend` runbook serves a Java repo and a Python repo. |
| Q34 | Runbook inheritance | One optional `extends: <runbook>` field, one level deep, with the merge rule that practice packs use | A team adds `mobile` or `data` as a small file. |
| Q35 | How a track's test is scoped | C: the repo's runbook override names the track's own test command. The default is A, the whole language's tests. | Teaching each profile to take a scope (B) changes module 17A, so it waits. |
| Q36 | Practice packs for a track | A track gets only the packs of the languages its own scope matches | Fixes the whole-run diff rule at `engine.py:878-887`. |
| Q39 | Where lasting decisions live | B: the owner writes an ADR in the target repo's `docs/adr/`, in the same PR as the spec. `design.md` links to it. | No engine code. The ADR keeps `supersedes`, which `design.md` lacks. |
| Q40 | How the engine guards a lasting choice | No new gate. `implement` cannot edit `docs/adr/**`, `review-spec` flags a dependency change with no named decision, and the merge policy sends it to a person. | A gate would have to parse prose. |
| Q41 | This repo's own specs | ~~Keep `openspec/specs/` and the fold rule. Do not adopt OpenSpec here yet.~~ Replaced by Q46 on 2026-12-02. | The fold rule stays: section 5H keeps it, with the Decisions table inside each spec. |
| Q42 | The unused `write_adr` | Leave it. The ADR names it as not built. | Wiring it needs the architecture stage that module 5 leaves out. |
| Q11 | How a task names the scenario it covers | A `(scenario: <name>)` suffix on the task line. The `plan` gate checks that every scenario in the change is named by at least one task. | Section 5. A convention this proposal adds, because OpenSpec defines none. |
| Q14 | Two open changes to one capability | No new rule. The engine already warns when two active runs change the same files (module 7). A repo sets `serialize_overlapping_runs: true` to make the later run wait. | The second PR can still conflict on `openspec/specs/<cap>/spec.md`, because both runs archive into it. That conflict appears at the GitHub merge, not at a join (a join covers task branches inside one run). The PR then waits for a person. Not tested. |
| Q15 | A feature in a repo with no language profile | It blocks on `gate.no_test_results`, as today. The owner adds a profile or skips the gate with `factory skip`. | The `test-report` gate is `skippable`-capable in the schema. No change. |
| Q20 | How tracks are declared in `tasks.md` | A `(runbook: <name>, needs: <n>)` suffix on the section heading | OpenSpec's validator ignores heading text. The plan stays one markdown file. |
| Q21 | Where runbooks live | `factory/runbooks/<name>.yaml`, shipped. A repo override in `.factory/config/runbooks/<name>.yaml` wins. | The same lookup order as workflows (module 5). |
| Q22 | How the contract stays fixed | E10: the engine adds the contract track's files to `deny` for every later track | Uses the existing `deny` field, so no new gate. |
| Q23 | What a track can tick in `tasks.md` | Nothing. The engine ticks a task when its track passes its gate, in one step after the join. | Two parallel tracks never write one file, so no `shared_files` entry is needed. |
| Q27 | How a track's test proves it covers its scenarios | The `review-spec` skill checks each scenario for a test. It raises a finding when one has none. No gate parses test names. | A gate would parse code. A review finding blocks through `no-blocking-findings`. |
| Q37 | Ports for two command gates | No engine change. The integration test runs only after the join (Q18). A repo whose track gate needs a port names it in its runbook override. | Section 5D: no worker competes for a port. |
| Q38 | The missing TypeScript practice pack | Flagged, not built here. A React track works without it, with no practice pack. | A product item for the owner to schedule. |
| Q43 | When to revisit Q41 | ~~After the first live feature run on a target repo, from `scripts/task-record.py report`~~ No longer needed: Q46 moves the specs now. | |
| Q46 | Move this repo's own specs to OpenSpec | Migrate every module now (owner, 2026-12-02, decision page item 5, option `migrate-all`, not the recommendation). It replaces Q41. | Section 5H holds the plan. A stop trigger that changes two rows of `openspec/specs/process/spec.md`, so it is the `proposed` ADR [`2026-12-02-move-this-repos-specs-to-openspec`](../../openspec/specs/process/spec.md), which records the owner's answer and supersedes `2026-11-14-one-file-per-module` and `2026-11-21-spec-rules-live-in-agents-md-and-issue-form`. Not chosen: keep Q41 and revisit after a live run (recommended), and a one-spec trial. |
| Q47 | How the owner's OpenSpec skills learn the factory's format | Config: the `rules` block in `openspec/config.yaml`. The factory writes no copies of OpenSpec's shipped skills. | Accepted on 2026-12-02 (row `T5G.g-1.r1`). A copy would drift with each OpenSpec release. A config rule costs one line. The check script still enforces the format. Depends on test 10 in section 11 passing on 2.2.0. |
| Q48 | Where OpenSpec's shipped skills live | Pin OpenSpec 2.2.0, run `openspec init --tools claude --scope project`, and commit what it writes: seven skills in `.agents/skills/` and seven links in `.claude/skills/` that point at them (owner, 2026-12-02, decision page item 1, option `pin-2-2-0-copy`, not the recommendation). Never run `init` without `--scope project`. | The owner chose "commit `.agents/skills/` and copy it into `.claude/skills/`". A test the same day showed that `init` makes the copy itself, as relative links, so no copy step is needed. Not chosen: pin 1.6.0 (recommended), and commit no skills. |
| Q32 | Ports for parallel tracks | Investigated, section 5D. The engine grants no port range, so the answer is Q37. | Raised in the 2026-12-01 comparison. Answered in the same round as Q37. |
| E1 | Gates at an approval stage | Change the engine | An approval stage joins its tasks and runs its gates before it stops (section 6). |
| E14 to E17 | Engine work for the router | E14 the router in `rework.py`, E15 the task-level reset, E16 the `route` field on an edge, E17 the `findings` list in `feedback.schema.json` | Built (checked 2026-12-03): E14 `rework.route_owning_tracks` (`rework.py:517`), E15 `Engine._reset_owners` (`engine.py`, commit `26b28ab`; test `tests/engine/test_owning_route.py`), E16 the `route` field (`workflow.py:425`), E17 `check_findings` (`gates.py:262`) and `feedback_doc` (`rework.py:154`). Section 4B.4 defines them. |
| G2 | How the router resets one track | A task-level reset in `rework.py` | Changes module 6. Gap table in 4B.4. |
| G5 | Where a routed problem's file and message go | Change the schema: an optional `findings` list in `feedback.schema.json` | E17. Gap table in 4B.4. |
| G6 | How the router counts loops | Per track, under the key `implement:<track>`, with the max from the edge | Gap table in 4B.4. |
| G8 | A join conflict after a partial rerun | The existing `on_conflict` edge | Not tested. Gap table in 4B.4. |
| G1 | How a test failure finds its track | By language first, then by the test file that the language profile maps the JUnit `classname` to. The runbook names no test paths. **Built and wired (issue #396, 2026-12-20, decision `g1-wired`).** The shipped `verify` edge has `route: owning-tracks`, and `engine.py` `_test_owners` places a failed test in both steps; a track's own change is read from its join commits, since its branch is gone after the join. A test neither step places blocks for the owner (G4 row 6). Tests: factory/engine/tests/engine/test_verify_routes_failed_tests.py::test_by_language_a_failed_test_goes_to_the_one_track_that_changed_its_language, ::test_on_an_owning_tracks_edge_a_failed_test_reruns_only_the_track_that_owns_its_file, ::test_a_failed_test_whose_file_no_track_owns_blocks_for_the_owner_and_counts_no_loop, ::test_the_shipped_feature_verify_routes_a_failed_test_to_its_owning_track_only. An edge with no `route` still reruns the whole stage (test_owning_route.py::test_a_failed_test_in_verify_reruns_every_track_of_the_stage_it_goes_back_to). | Owner, 2026-12-02, decision page item 2, option `accept-router`; owner, 2026-12-20, issue #396: route a failed test only to the track that owns it. Section 4B.4.a. |
| G3 | How the router is turned on | An optional field on a failure edge, `route: owning-tracks`. An edge with no `route` works as today. | Owner, 2026-12-02, item 2. A shared-contract change, so it goes in the ADR. Section 4B.4.a. |
| G4 | A problem no track can fix | **Built (2026-12-03).** A failure on an owning-tracks edge that names a file no task's scope covers blocks the run for the owner and names the file, before any loop is charged. `engine.py` `_unowned_files` and `_block_for_owner`; test `tests/engine/test_no_owner_blocks.py`. An owned file still routes to its owner (`tests/engine/test_owning_route.py`). | Owner, 2026-12-02, item 2. Section 4B.4.a. |
| G7 | A file in two tracks' scopes | The problem goes to the first owner in `needs` order, or the `shared_files` owner. The later owner reruns as a dependent. | Owner, 2026-12-02, item 2. Section 4B.4.a. |
| Q49 | An empty plan, and requirements a change removes | `tasks_from: tracks` refuses an approved `tasks.md` with no track and blocks the run at `plan` with `plan.no_tracks`. Each `REMOVED` requirement needs a task that names it with `(removes: <requirement>)`, as each scenario does under Q11. | Owner, 2026-12-02, decision page item 4, option `refuse-and-cover`. Extends Q11. Not chosen: refuse the empty plan only, and change nothing. Section 4B.8. |
| Q50 | Languages in subfolders | A language profile may name a `root` folder. Detection, `files` matching and every step then work inside it. A profile with no `root` works as today. (Owner, 2026-12-03, decision page item 3, option `root-field`, the recommendation.) | A repo with `web/package.json` and `backend/pyproject.toml` found no language, and its run blocked at verify. Not chosen: detect one folder down (it guesses), and a workaround only. It covers one repo with several stacks. Several repos, and submodules, are not covered. Folded into module 17A as a `Decisions` row, with the build still to do. |

## 4. Proposed flow

The flow has two parts, split where the spec reaches `main`. Part 4A ends at "Merged to main". Part 4B starts after it. The owner works in 4A, and the engine works in 4B.

## 4A. Part one: finalize the spec

The owner does all of this outside the engine (Q3). No run exists yet.

```mermaid
flowchart LR
  g["Owner grills the idea"] --> w["Owner writes the change:<br/>proposal, deltas, design.md"]
  w --> d{"Lasting choice?"}
  d -->|yes| a["Owner writes an ADR<br/>in docs/adr/"]
  d -->|no| p
  a --> p["One spec PR<br/>(change + ADR)"]
  p --> m["Merged to main"]
```

1. The owner grills the idea with a skill such as `grill-me` (Q3).
2. The owner writes the change in `openspec/changes/<change-id>/`: `proposal.md`, the spec deltas and `design.md` (Q4).
3. If the change makes a lasting choice, the owner also writes an ADR in the target repo's `docs/adr/` (Q39). `design.md` links to it.
4. One spec PR carries the change and the ADR, if there is one. The PR merges to `main`. This is the end of part 4A.

## 4B. Part two: implementation

The feature run starts from the merged change. Everything here is the engine's work, and the owner acts only at the `tasks.md` approval stop (Q6).

```mermaid
flowchart LR
  m["Merged to main<br/>(end of part 4A)"] --> r["Feature run starts"]
  r --> v["spec: openspec validate"]
  v --> i["plan, implement, verify,<br/>review with doubt, security"]
  i --> x["archive: change folder moves,<br/>deltas merge into specs/"]
  x --> o["ADR stays in docs/adr/"]
```

The owner's flow had no `security` stage and no doubt agent. I added both to the diagram above: section 4B.3 makes `security` a required final gate, and section 4B.7 defines the doubt agent. The next diagram expands `implement` into tracks (section 5A) and shows every way the run goes back to be fixed. Solid arrows are the path when every gate passes. Dotted arrows are the error paths.

```mermaid
flowchart TD
  req["Request names the change-id"] --> spec["spec: openspec validate<br/>(command task, no worker)"]
  spec --> plan["plan: worker writes tasks.md"]
  plan --> appr{"Owner approves tasks.md<br/>and its tracks"}
  appr -->|approve| contract["implement: contract track"]
  contract --> be["backend track<br/>(backend runbook)"]
  contract --> fe["frontend track<br/>(only when the spec needs one)"]
  be --> join["join, then scope-diff and lint-clean"]
  fe --> join
  join --> ver["verify: per-language tests"]
  ver --> rev["review: standards, spec and doubt<br/>(three tasks in parallel)"]
  rev --> sec["security: review-security<br/>(required, cannot be skipped)"]
  sec --> arch["archive: openspec archive"]
  arch --> pr2["Pull request: code, tasks and specs"]

  plan -. "plan gate fails (max 2)" .-> plan
  appr -. "rework (no limit)" .-> plan
  appr -. "reject" .-> abort["Run aborted"]

  join -. "scope or lint fails" .-> route
  ver -. "a test fails" .-> route
  rev -. "blocking finding" .-> route
  sec -. "blocking finding" .-> route
  route{"Each problem has an owning track,<br/>under its loop limit?"}
  route -. "yes" .-> rt["Router: each problem goes to the track<br/>that owns its file, and to tracks that need it"]
  rt -. "owning tracks rerun" .-> be
  rt -. "owning tracks rerun" .-> fe
  rt -. "contract, if it owns a problem" .-> contract
  route -. "no owner, a spec file,<br/>or at the limit" .-> owner["Run blocked:<br/>the owner acts"]

  spec -. "fails after its retries" .-> owner
  arch -. "fails after its retries" .-> owner
```

How the error paths work. Every rule below is in the engine today, except the router and the parts that E1 and the new stages need.

| Failure | Where it goes | Limit | Engine evidence |
| --- | --- | --- | --- |
| `spec` or `archive` exits non-zero | The task retries (`retries: 2`). When retries run out, the run is blocked for the owner. Neither stage has `on_fail`, because no worker could fix a spec or an archive. | 2 retries | `rework.py:91-97`, `engine.py:644-647` |
| The `plan` gate fails | Back to `plan`, with the gate's output as feedback | 2 loops | The stage's `on_fail`. Needs E1. |
| The owner asks for rework | Back to `plan`, with the owner's notes as feedback | None | `rework.py:358-363` |
| The owner rejects | The run is aborted | | `rework.py:352-354` |
| `scope-diff` or `lint-clean` fails after the join | Back to the track whose task failed. These gates run once for each task, so the engine already knows the track. | 2 loops per track | `implement`'s gate, `engine.py:1151`, `gitops.py:179-181` |
| A test fails in `verify` | The track that owns it, by language, then by test file (G1, wired 2026-12-20, #396). A test neither step places blocks the run for the owner (G4 row 6) | 2 loops per track | `verify`'s `on_fail` with `route: owning-tracks`, `engine.py` `_test_owners` |
| `review` finds a blocking issue (standards, spec or doubt) | The router, by each finding's file | 1 loop per track | `review`'s `on_fail`, `gates.py:258` |
| `security` finds a blocking issue | The router, by each finding's file | 1 loop per track | `security`'s `on_fail` |
| A track reaches its limit | The run is blocked for the owner | | `rework.py:290-292` |
| A problem in a spec file, or in a file no track's scope covers | The run is blocked for the owner, with the file named. It is never routed to `implement` (G4, open). | | 4B.4.a |

Three rules apply on every route back to `implement`:
- **Only the owning tracks rerun.** The router writes feedback into the folder of each track that owns a problem, and into each track that needs one of those tracks (4B.4). Other tracks keep their committed work.
- **Later stages run again.** The join, the implement gates, `verify`, `review` (doubt included) and `security` all run again on the new code. The reset is by track when the edge names owners (E15, `Engine._reset_owners`), so the routed tracks alone rerun (gap G2).
- **Each track counts its own loops.** A track that keeps failing is blocked for the owner after its limit (gap G6).

### The workflow file

This is the feature workflow, `feature.yaml`, in the shape the engine loads today. It names no language, no framework and no frontend task. The stack comes from the repo (section 4B.5), and the tracks come from the approved plan (section 4B.2).

```yaml
name: feature
type: feature
sink: pull_request
policy:
  write: true
  deny_paths: [".github/**"]
defaults:
  retries: 2
  timeout_minutes: 30
  checkpoint_every_minutes: 10
  max_restarts: 3
stages:
  # Wires the spec in: validate the change that the request names.
  - id: spec
    tasks:
      - {id: validate, cmd: [factory, change, validate]}
  # The worker reads the spec and proposes tracks. The owner approves them.
  - id: plan
    needs: [spec]
    tasks:
      - {id: plan, skill: plan, scope: ["openspec/changes/*/tasks.md"]}
    gate: [{check: scope-diff}, {check: plan-covers-scenarios}]
    approval: human
    on_fail: {goto: plan, max: 2}
    on_reject: {goto: plan}
  # One task per approved track. A track that tasks.md does not list has no task.
  - id: implement
    needs: [plan]
    tasks_from: tracks
    task_template:
      skill: implement
      helpers: {mode: off}
      deny: ["openspec/**", "docs/adr/**"]
    gate: [{check: scope-diff}, {check: lint-clean}]
    on_fail: {goto: implement, max: 2}
  # One test task for each language whose files changed.
  - id: verify
    needs: [implement]
    tasks_from: languages
    gate: [{schema: test-report}]
    on_fail: {goto: implement, max: 2}
  - id: review
    needs: [verify]
    tasks:
      - {id: standards, skill: review-standards, out: standards.json}
      - {id: spec, skill: review-spec, out: spec.json}
      - {id: doubt, skill: doubt, out: doubt.json}
    join: all
    gate: [{check: no-blocking-findings}]
    on_fail: {goto: implement, max: 1}
  # Required final gate. No `when`, no `approval`, and the gate is not `skippable`.
  - id: security
    needs: [review]
    tasks:
      - {id: security, skill: review-security, out: security.json}
    gate: [{check: no-blocking-findings}]
    on_fail: {goto: implement, max: 1}
  # The stages table lists a gate for this stage (the specs changed). No such check exists yet, so the file names none.
  - id: archive
    needs: [security]
    tasks:
      - {id: archive, cmd: [factory, change, archive], scope: ["openspec/**"]}
```

What exists and what is new:

| Name in the file | State |
| --- | --- |
| `scope-diff`, `lint-clean`, `no-blocking-findings`, `test-report`, `tasks_from: languages`, `review-standards`, `review-spec`, `implement` | Exist today |
| `tasks_from: tracks` | New (E8) |
| `plan-covers-scenarios` | New check. Q11 names the coverage rule but gives the check no name, so this name is mine. |
| `plan`, `doubt` and `review-security` skills | New. None is in `factory/skills/own/`. |
| `factory change validate` and `factory change archive` | New subcommands (Q8, E6) |
| `approval: human` with a gate on the same stage | Needs E1. Today the approval path skips gates (`engine.py:600-607`). |

Check made on 2026-12-02: I ran the file through the loader's schema check, its parser and its semantic checks (`workflow._schema_problems`, `_parse`, `_semantic_problems`), with the one new check name added in memory. It reported no problems. This proves the shape only. I did not run the skill-name check, and `tasks_from: tracks` does not exist yet, so nothing expanded it.

### Stages

| Stage | Kind | Reads | Writes | Gate | Stop |
| --- | --- | --- | --- | --- | --- |
| `spec` | Command task, no worker | `openspec/changes/<id>/` | Nothing | The change validates (`openspec validate --strict`, the CLI, decided in Q7) | None |
| `plan` | Worker, new skill `plan` | `proposal.md`, `specs/` | `tasks.md` in the change folder | Every scenario is covered by a task; checkboxes are well formed | Human approval on `tasks.md` (approve, rework, reject) |
| `implement` | One worker task per track, built by the engine from `tasks.md` (section 5A) | `tasks.md`, `specs/` (read-only), and the contract track's output | Code and tests. The engine ticks `tasks.md` (Q23). | `scope-diff` (specs and `proposal.md` denied), `lint-clean` | None |
| `verify` | Unchanged | Code | JUnit reports | `test-report`, one test task per changed language | None |
| `review` | Three tasks: `review-standards`, `review-spec` (now checks the deltas) and `doubt` (section 4B.7) | Code, `specs/`, `tasks.md`, the test reports | Findings | `no-blocking-findings` | None |
| `security` | Worker, new skill `review-security` | Code, `specs/`, `design.md` | Findings | `no-blocking-findings`, not skippable | None |
| `archive` | Command task, new | Change folder | `openspec/specs/`, `changes/archive/` | `openspec archive` ran and the specs changed | None |

Loops stay as today. `verify`, `review` and `security` route back to `implement` with a loop limit. `plan` rejects back to `plan` with no limit. After any route back, `verify`, `review` and `security` all run again, because a rework resets the target stage and every later stage (`rework.py:241`).

A request names its runbooks in a `runbooks:` line (Q28 A). A request that names none is one-shot (Q19 B): it skips `plan` and its approval stop. Its flow is `spec`, one `implement` task, then `verify`, `review`, `security` and `archive`. The `security` stage has no condition, so a one-shot run gets it too.

### Why `archive` runs in the branch

Without this, `main` would hold the code but not the specs it was built against. In the branch, the PR carries both, and rejecting the PR leaves `main` unchanged. Workers cannot run commands (`implement/SKILL.md`), so the engine runs `archive` as a command task.

### 4B.1 How the spec gets wired in

Three links connect the merged change to the run.

1. **The request names it.** The request carries a `change: <id>` line, stored in a new `Request` field (Q8, E3).
2. **The `spec` stage checks it.** `factory change validate` is a command task. It reads the id from the run's request and runs `openspec validate <id> --strict`. A change that does not validate stops the run before any worker starts. The change folder is already in the base branch (E4), so every task worktree holds it.
3. **Each later stage reads only what it needs, and may write only what it owns.**

| Stage | Reads from the change | May write |
| --- | --- | --- |
| `plan` | `proposal.md`, `specs/`, `design.md` | `tasks.md` only (its `scope`) |
| `implement` | `tasks.md`, `specs/` | Code and tests. `openspec/**` and `docs/adr/**` are in `deny`. |
| `review`, `security` | `specs/`, `design.md`, the diff | Findings only |
| `archive` | The whole change folder | `openspec/**` |

One gap in the engine today. The worker prompt has a Request section (title, type, acceptance, body) and no line for the change folder (`prompt.py:92-103`). A worker would find the change id only if the body repeats it. So the prompt builder needs one new line that names the folder, for example `Change: openspec/changes/<id>/`. This is new engine work. It adds to the E3 row in section 6.

### 4B.2 How the pipeline decides whether a frontend task exists

The `when` field on a task cannot decide this. The engine reads only `confidence_below` and treats every other form as true (`engine.py:742-749`). So the workflow file carries no frontend condition at all, and none is needed.

Tracks decide it, and the spec drives the tracks:

1. The `plan` worker reads the delta specs. It writes one section in `tasks.md` for each track that has at least one scenario to build. It writes no section for a track with none.
2. The `plan` gate checks that every scenario is named by a task (Q11) and, new here, that every track section names at least one scenario. An empty track fails the gate and goes back to `plan`.
3. The owner approves the tracks at the Q6 stop.
4. `tasks_from: tracks` builds one task for each section of the approved `tasks.md` (E8).

A backend-only spec therefore yields `tasks.md` with a contract section and a backend section. The engine builds two tasks. No frontend task exists, so no frontend runbook, scope or practice pack applies. `verify` also stays free of frontend work, because `tasks_from: languages` builds a test task only for a language whose files changed.

How the `plan` worker knows that a scenario is a frontend scenario: each runbook carries a one-line description of the work it covers, and the `plan` skill reads those descriptions with the specs. The field name is not decided (section 4B.6).

The `runbooks:` line of the request (Q28 A) then works as the set of tracks the plan may use. A listed runbook with no scenario gets no task. This is a narrower reading of Q28 than its wording, and 4B.6 flags it.

### 4B.3 How the security review is triggered

The `security` stage runs on every feature run. Nothing in the file turns it on, because nothing turns it off. Four properties make it required.

| Property | What holds it | Evidence |
| --- | --- | --- |
| It is unconditional | The stage has no `when`, no `approval` and no `tasks_from`, so the engine starts its task as soon as `review` is done | The workflow file above |
| Its gate cannot be skipped | `factory skip` refuses any gate that lacks `skippable: true`, and this gate lacks it | `engine.py:263-265` |
| `archive` waits for it | `archive` has `needs: [security]`, so the run cannot archive or reach the pull request without it | The workflow file above |
| It runs again after every rework | A route back resets the target stage and every later stage, so `security` reruns on the final code | `rework.py:241-255` |

The gate is `no-blocking-findings`. It fails on any finding of severity medium or high (`gates.py:249`). A finding of low severity passes. If the author wants a stricter bar for security, such as failing on every finding, that needs a separate check name. This proposal does not add one.

Three weak points, stated plainly:

- **A repo can replace the file.** A workflow in `.factory/config/workflows/feature.yaml` wins over the shipped one (`workflow.py:3`), so a repo could drop the stage. A plugin can only insert stages, never remove one (`plugins.py`, `merge_insert`). To close the gap, `factory doctor` and the workflow loader would refuse a `feature` workflow with no `review-security` task before `archive`. That check is new engine work and not yet in the build list.
- **The skill does not exist.** `factory/skills/own/` has no `review-security`. Until it ships, the stage cannot run. Its findings must use the `review-findings` schema, because the gate reads that schema.
- **A reviewer cannot prove absence.** A passing gate means a worker found no medium or high finding. It does not mean the code is secure. A repo can add a scanner as a command task in its own workflow, and that is a stack choice, so the shipped file leaves it out.

### 4B.4 When the implementation has issues: the router

**Decision.** The owner chose option B, the router, on 2026-12-02. A problem goes only to the tracks that own it. The router is built (E14 to E17 and G2 to G8, checked 2026-12-03; G1's parts are built and no engine path calls them (issue #357, 2026-12-20)). Every gap below has an accepted answer (section 3).

**The baseline the router replaces.** When `review`, `verify` or `security` fails its gate, the stage's `on_fail` edge sends the run back to `implement`. The engine writes one feedback record into the folder of every task in `implement` (`engine.py:1246-1248`, `_tasks_of`). The prompt builder adds each record to the worker's prompt under "Feedback from earlier attempts" (`prompt.py:112-114`). The reset covers `implement` and every later stage (`rework.py:241-255`). So today every track gets every problem.

A finding holds the gate name, the exit code, and the last 200 lines of output. For `no-blocking-findings`, each line is `severity file:line rule`. The finding's `message` is not copied (`gates.py:258`).

**How the router works.** The router is engine code, not a model (vision P2). It runs when a gate fails, before the reset.

1. **Read the problems.** A `scope-diff` or `lint-clean` failure in `implement` already names its track, because those gates run once for each task, with that task's scope (`engine.py:1151`). A finding from `review` or `security` has a file. A test failure from `verify` has no file today (G1).
2. **Find the owners.** Each approved track has a scope from its runbook (5A). A problem belongs to every track whose scope matches its file. The matcher is the one the scope check uses (`fnmatch`, `gitops.py:179-181`), so routing and the scope check always agree.
3. **Add the dependents.** A track that `needs` a routed track also reruns, because it starts from that track's branch (`gitops.create_task_worktree`, `gitops.py:110-125`). If the contract track is routed, backend and frontend rerun too.
4. **Write the feedback.** Each routed track gets one feedback record that holds only its own problems, each with its message (G5).
5. **Reset and rerun.** Only the routed tracks and their dependents reset. The join, the implement gates and the later stages run again (G2).
6. **Stop at the limit.** Each track has its own loop count. A track at its limit blocks the run for the owner (G6).

```mermaid
flowchart LR
  f["A gate fails:<br/>review, security, scope, lint or tests"] --> m["Router: match each problem's file<br/>to the track whose scope owns it"]
  m -->|"one owner, or the first of two (G7)"| t1["Feedback to the owning track,<br/>and to tracks that need it"]
  m -->|"spec file, or no owner"| blk["Run blocked for the owner,<br/>with the file named (G4)"]
  t1 --> rs["Reset the routed tracks only,<br/>then rerun the join, gates and later stages"]
```

**Why the router.** A rework reruns only the tracks that own the problem, so there are fewer worker runs, and each worker sees only its own problems. A track also cannot edit a file outside its scope, because `scope-diff` stops it. So a wrong route cannot land a bad edit in another track's files. The cost is a wrong route. A problem sent to a track that cannot fix it loops until that track's limit, then blocks the run for the owner.

**Gaps to fill.** Each gap has a recommended answer. The owner accepts it or gives another. The owner answered G2, G5, G6 and G8 on 2026-12-02, asked about G1, G3, G4 and G7, and then accepted the answers to those four the same day. Section 4B.4.a holds the answers. Every gap now has an accepted answer, and the router can go into the ADR.

| Gap | What is missing | Recommended answer | Why it needs an answer | Status |
| --- | --- | --- | --- | --- |
| G1 | A test failure has no file. `parse_junit` keeps only the test name and drops the JUnit `classname` (`gates.py:43-58`). | Two steps. First, the tracks whose own diff changed a file in the failed test's language are the candidates, and if there is only one, it owns the failure. If there are more, the language profile turns the `classname` into a test file, and the track whose scope holds that file owns it. The runbook names no test paths. | A wrong map sends a test failure to the wrong track. | Accepted, 2026-12-02, as written. The recommendation changed on 2026-12-02 (4B.4.a). The earlier answer had each runbook name its test paths, which put Java knowledge into a runbook. |
| G2 | The engine resets whole stages (`rework.py:241-255`). It cannot reset one track. | A task-level reset in `rework.py`. The join and the stage gates then run again. | It changes module 6 (lifecycle). A stop trigger. | Accepted, 2026-12-02. |
| G3 | The workflow file has no way to turn the router on. | A field on the edge: `on_fail: {goto: implement, max: 1, route: owning-tracks}`. An edge with no `route` works as today. | A new field in `workflow.schema.json` is a shared contract ([shared contracts](../../openspec/specs/shared-contracts/spec.md)). A stop trigger. | Accepted, 2026-12-02, as written. The value changed from `owner` to `owning-tracks`, because "owner" means the person in this file (4B.4.a). |
| G4 | Two kinds of problem that no track can fix: a problem in a spec file, and a problem in a file that no track's scope covers. | Both kinds block the run for the owner, with the file named. Neither is routed to `implement`. | Otherwise the router sends a problem no worker can fix, and the run loops until the limit. | Accepted, 2026-12-02, as written. The recommendation changed on 2026-12-02 (4B.4.a). The earlier answer sent an unowned file to every track, but `scope-diff` stops every track from editing it. |
| G5 | The feedback record has no field for a finding's file or message, and `feedback.schema.json` allows no extra fields (`additionalProperties: false`). | Add an optional `findings` list to `feedback.schema.json`, with one item per problem: `file`, `line`, `rule`, `severity` and `message`. `check_findings` puts its findings in `details`, as `lint-clean` already does (`toolchains.py:278`), and `feedback_doc` copies them. The router reads the list, and the prompt shows it. | The router needs each problem's file in a form it can read without parsing text. | Accepted, 2026-12-02, as a schema change. The field design is mine. The field is optional, so old records stay valid and `schema_version` stays 1. |
| G6 | **Built (2026-12-03).** The loop limit is per edge today. The router needs it per track. | The key is `implement:<track>`, and the max comes from the edge. | The limit decides when a run is blocked. | Accepted, 2026-12-02. |
| G7 | A file can be in two tracks' scopes, for example `pom.xml` or `package.json`. | The problem goes to one owner: the first in `needs` order, or the task that `shared_files` names. The later owner reruns as a dependent (step 3), from the first owner's new branch. | Two workers must not fix one file twice. | Accepted, 2026-12-02, as written. The recommendation changed on 2026-12-02 (4B.4.a). The engine never runs two owners of one file at the same time unless `shared_files` lists it. |
| G8 | **Built and tested (2026-12-03): a real join conflict routes through `on_conflict` with its own loop (`tests/gitops/test_gitops.py::test_a_join_conflict_routes_through_on_conflict_and_counts_its_own_loop`). G8's partial rerun: parallel tracks cannot write overlapping files (the loader refuses it, `tests/workflow/test_workflow.py::test_two_parallel_tasks_with_overlapping_scopes_are_refused_so_a_join_cannot_conflict`), so a rejoin conflict can only come from a `shared_files` entry.** After a partial rerun, the tracks rejoin, and the join can conflict. | The existing `on_conflict` edge (`route_conflict`, `rework.py`). | A partial rerun has not run on the engine. Not tested. | Accepted, 2026-12-02. Still not tested. |

**New engine work for the router.** E14, the router in `rework.py`, with `parse_junit` keeping `classname` and a test-file rule in each language profile (G1), is built. E15, the task-level reset (G2), is built as `Engine._reset_owners`. E16, the edge field (G3), is built. E17, the `findings` field in `feedback.schema.json`, `check_findings` and `feedback_doc` (G5), is built. Each was a stop trigger, and the owner accepted each one's row in section 3.

#### Answers to the owner's questions on G1, G3, G4 and G7

I checked these on 2026-12-02 against the engine code, a pytest run and `expand_tasks_from`. One fact applies to all four. The `implement` gates run once for each task, with that task's own scope (`engine.py:1151`). So when `scope-diff` or `lint-clean` fails, the engine already knows which track failed. The router has to find an owner only for a failure from `verify`, `review` or `security`, which run on the joined branch.

**G1. How does the runbook know whether the repo is a Java project?**

It does not, and it does not need to.
1. The language profile knows. `factory/languages/java.yaml` detects Java when the repo root has `pom.xml`, `build.gradle` or `build.gradle.kts`. It picks the Maven variant when `pom.xml` is there. Detection looks only at the repo root (4B.8).
2. A runbook names a role, such as `backend`, and no language (section 5E, Q33). One `backend` runbook serves a Java repo and a Python repo.
3. So my earlier G1 answer did not fit this design. It had the runbook name test paths such as `src/test/**`, and it mapped a Java package to a path. That put Java knowledge into a runbook.

The new recommendation finds the owner of a failed test in two steps:
1. **By language.** Each `verify` test task belongs to one language, such as `test-python`. The candidates are the tracks whose own diff changed a file of that language. If only one track changed Python files, that track owns the failure. A full-stack repo with one Python track and one React track never needs the second step.
2. **By test file.** If more than one track changed that language, the language profile turns the JUnit `classname` into a test file. The track whose scope holds that file owns the failure. Each language writes `classname` in its own way, so the rule belongs in the profile.

| Language | `classname` in the JUnit file | Test file it maps to | Checked |
| --- | --- | --- | --- |
| Python (pytest) | `tests.test_csv` | `tests/test_csv.py` | Yes, a pytest run on 2026-12-02 |
| Java (Maven Surefire) | `com.acme.ReportTest` | `ReportTest.java` under a `com/acme/` folder | No |
| Go | The value the profile's report template writes for `classname` | The package folder | No |
| TypeScript (jest-junit) | The `describe` text by default, which is not a path | Needs a jest-junit option that writes the file path | No |

`parse_junit` must also keep `classname`. A failure that neither step can place has no owner, and G4 applies.

**G3. How to read `on_fail: {goto: implement, max: 1, route: owning-tracks}`.**

The edge sits on a stage, such as `review`. It reads as one sentence: when this stage's gate fails, go back to `implement`, send each track back at most once, and give each problem only to the tracks that own its file.
1. `goto: implement` names the stage that the run goes back to. It exists today.
2. `max: 1` is the loop limit. It exists today and counts for the whole edge. With G6 it counts for each track, under the key `implement:<track>`.
3. `route` is new. `all-tasks` is today's behavior: every task of the target stage gets every problem. `owning-tracks` turns the router on. An edge with no `route` means `all-tasks`, so `bug-fix` and `chore` do not change.

```yaml
- id: review
  needs: [verify]
  gate: [{check: no-blocking-findings}]
  on_fail:
    goto: implement        # the stage to go back to
    max: 1                 # each track may be sent back once (G6)
    route: owning-tracks   # each problem goes only to the tracks that own its file
```

I renamed the value from `owner` to `owning-tracks`. In this file, "owner" means the person who approves the plan. `route: owner` reads as "send the problem to the person", which is the opposite of what it does. The workflow file in 4B does not use `route` yet, because G3 is open.

**G4. When does a problem have no owner, or sit in a spec file?**

| # | Kind | Example | From |
| --- | --- | --- | --- |
| 1 | Spec file | `review-spec` finds that a scenario's THEN contradicts the endpoint in the contract, and it cites `openspec/changes/<id>/specs/report/spec.md`. No code can satisfy both. | `review` |
| 2 | Spec file | The doubt agent finds that a scenario's WHEN cannot be set up in any test, and it cites the scenario. | `review` |
| 3 | No owner | `security` finds a hard-coded secret in `config/settings.py`. No track changed that file, and no track's scope covers it. | `security` |
| 4 | No owner | A finding in a root file that no scope lists, such as `Dockerfile`, `docker-compose.yml` or `README.md`. | `review`, `security` |
| 5 | No owner | A finding in a file that the policy denies to every track, such as `.github/workflows/<any file>` (`policy.deny_paths` holds `.github/**`). | `review`, `security` |
| 6 | No owner | A failed test that neither G1 step can place, such as an end-to-end test in `tests/e2e/` that no scope covers. | `verify` |

One case is not G4. A track that edits a spec file breaks its own `deny` list. `scope-diff` names that track, because it runs once for each task, and the track gets the problem: undo the edit.

Both kinds block the run, because no track can edit these files. `openspec/**` is in every track's `deny` list, and `scope-diff` refuses any file outside a track's scope. My earlier fallback, "every track", sent the problem to tracks that cannot fix it, so each would loop until its limit. The owner fixes these outside the run. A spec file needs a new spec PR. An unowned file needs a wider scope in the repo's runbook override.

**G7. A file has two owners. How do they stay in step?**

The engine already prevents the hard case. I gave `expand_tasks_from` two parallel tracks that both list `pom.xml` in their scope. It refused them with `config.invalid`: "stages.implement.tasks.backend and stages.implement.tasks.worker can run together and write overlapping scopes 'pom.xml'". When the second track `needs` the first, the same list expands. Three existing rules keep two owners in step:
1. **One runs after the other.** Two tracks may share a file only when one `needs` the other, or when `shared_files` lists the file. The load check enforces this (`workflow.py:475-498`).
2. **The later track starts from the earlier track's branch.** A task that `needs` another starts its worktree from that task's branch (`gitops.py:110-125`). So the later owner sees the earlier owner's edit to the file.
3. **Lockfiles are rebuilt, not merged.** A file in `regenerate_at_join`, such as `package-lock.json`, is dropped from every task's diff, and `join_cmd` rebuilds it once after the join (`gitops.py:208-247`).

With `shared_files`, the two tracks can run in parallel, and the join merges their edits. A conflict then takes the `on_conflict` edge (G8). Module 7 says that the other tasks run after the named owner, but I did not check that the engine enforces it.

So the recommendation changed. The problem goes to one owner: the first in `needs` order, or the task that `shared_files` names. The later owner reruns anyway as a dependent (step 3), from the first owner's new branch, so it picks up the fix. My earlier answer sent the problem to both owners, which would make two workers fix one file twice.

### 4B.5 How a Java Spring Boot backend and a Go backend are each maintained

The workflow file names neither. Three kinds of file carry the stack, and the repo owns two of them. The same `feature.yaml` runs in both repos.

| Layer | Holds | Where | Ships today |
| --- | --- | --- | --- |
| Language profile | Detection, source globs, format, lint, test and build commands, network grants | `factory/languages/<name>.yaml`. A repo file of the same name in `.factory/config/languages/` replaces it whole (`toolchains.py:70-76`). | `java` (Maven and Gradle) and `go` |
| Practice pack | Coding rules that a linter cannot check | `.factory/config/overrides/practices/<name>/SKILL.md` (`skills.py:179-189`) | Python only. `own:practices/java` and `own:practices/go` do not exist yet. |
| Runbook override | Which paths the backend track may edit, and which it may not | `.factory/config/runbooks/backend.yaml` (Q21) | Runbooks are new (E9). The format is a sketch. |

The profile finds the stack by its files: `pom.xml` or a Gradle file for Java, and `go.mod` for Go. The track's test command comes from that profile (Q33), so neither example below names one.

**A Java Spring Boot repo.** Two files.

```yaml
# .factory/config/runbooks/backend.yaml   (a sketch: the runbook format is not decided)
extends: backend
scope: ["src/main/**", "src/test/**", "pom.xml"]
deny: ["src/main/resources/application-prod.yaml", "src/main/resources/db/migration/**"]
```

```markdown
<!-- .factory/config/overrides/practices/java/SKILL.md -->
---
name: practices-java
description: Spring Boot rules that Checkstyle and the compiler cannot check.
---

- Inject dependencies through the constructor. Do not use field injection.
- Put `@Transactional` on service methods, not on controllers or repositories.
- Return a DTO from a controller. Do not return an entity.
- Write a Flyway migration for every schema change. Never edit an applied one.
```

The Java pack does not ship, so the override stands alone. If one ships later, add `merge: true` to the front matter to add these rules to the shipped ones.

**A Go repo.** Two files.

```yaml
# .factory/config/runbooks/backend.yaml   (a sketch: the runbook format is not decided)
extends: backend
scope: ["cmd/**", "internal/**", "pkg/**", "go.mod", "go.sum"]
deny: ["internal/gen/**"]
```

```markdown
<!-- .factory/config/overrides/practices/go/SKILL.md -->
---
name: practices-go
description: Go rules that gofmt and golangci-lint cannot check.
---

- Pass `context.Context` as the first argument of any function that does I/O.
- Wrap an error with `%w` and a short phrase. Do not discard it.
- Write table-driven tests with `t.Run`.
- Define an interface in the package that uses it, not the package that implements it.
```

**Maintenance rules.**
- A change to the stack's rules is a change to a repo file. It never touches `feature.yaml`.
- Copy a shipped profile before overriding one. A repo profile replaces the whole file, including the long test step, so an override that changes only the lint command must still carry the rest. Override a profile only when a command differs.
- A monorepo with both stacks needs no extra file when both manifests are at the repo root. With manifests in subfolders, each profile names a `root` (Q50, 4B.8), once that is built. Both profiles detect, `verify` builds `test-java` and `test-go`, and each track gets only the packs that its own scope matches (Q36).
- `factory doctor` checks that `mvn` or `go` exists (`tools:` in the profile).

### 4B.6 Assumptions and open points

Assumptions I made. Each can be changed.

1. **The router is the owner's choice (4B.4).** Its defaults there are my recommendations.
2. **Names I invented:** the check `plan-covers-scenarios`, the skills `plan`, `doubt` and `review-security`, and the subcommands `factory change validate` and `factory change archive`. None exists today.
3. **A listed runbook with no scenario gets no task.** Q28 says the request names its runbooks. I read the line as the set the plan may use, not a set it must use. This narrows Q28.
4. **Runbook fields are sketches.** I used `extends`, `scope` and `deny` from Q17, Q21, Q34 and Q35. The format is not decided (E9). The one-line description that lets `plan` assign scenarios has no field name yet.
5. **The template default `skill: implement`.** A runbook may set its own skill (E8), and then it wins over this default.
6. **`plan` has no `out`.** The task writes `tasks.md` into the change folder, and the engine's default artifact name fills the rest.

Open points for the author:

- **Gaps G1 to G8 (4B.4).** All answered on 2026-12-02 (section 3). G3 and the other engine changes for the router are stop triggers, so they go in the ADR.
- **The one-shot path is not in the file.** Q19 and Q28 say a request with no runbooks skips `plan`. A stage has no condition field, so the file above is the planned path only. Decided in section 10A, item 11: a second workflow file, chosen at intake.
- **The security check at load time** (4B.3) is not in the build list.
- **Severity for security.** Decided in section 10A, item 8: a low finding passes.
- **E1 is a precondition.** `plan` has both `approval: human` and a gate, and today the approval path skips gates (`engine.py:600-607`).
- **The prompt line for the change folder** (4B.1) is new engine work.
- **Where the doubt agent sits** (4B.7). In `review` only. Decided in section 10A, item 10.
- **The review loop limit is 1 per track.** Decided in section 10A, item 9: it stays at 1.

Check made on 2026-12-02: I ran the workflow file through the engine's schema check, parser and semantic checks, with the one new check name added in memory. It reported no problems. I did not run the skill-name check, and `tasks_from: tracks` does not exist, so nothing expanded it. I did not run the runbook, profile or pack examples through any tool. The Spring Boot and Go examples show shape only.

### 4B.7 The doubt agent

The doubt agent is a reviewer that assumes the work is not done and tries to prove it. The other reviewers ask whether the code is good. The doubt agent asks whether the claim "this scenario is done" is false.

It runs as the `doubt` task in the `review` stage, in parallel with `standards` and `spec`. It needs no new engine work. It writes the `review-findings` schema, so the existing `no-blocking-findings` gate reads its findings, and a blocking finding goes to the router, which sends it to the track that owns the file (4B.4).

| | `review-spec` | `doubt` |
| --- | --- | --- |
| Question | Does the code match the spec? Does each scenario have a test (Q27)? | Can each test fail? Does it exercise the scenario's WHEN and check its THEN? |
| Reads | Code, `specs/` | Code, `specs/`, the ticked `tasks.md`, and the JUnit reports from `verify` |
| Typical finding | A requirement with no code | A test that asserts nothing, a mock of the code under test, a test that passes when the feature is removed, a THEN with no assert |

**Only proven doubts block.** A finding must cite a file and a line, because the schema requires them. The skill sets severity by proof:
- **Medium or high, which blocks.** The finding shows from the code that a scenario is not met. An example is a test that has no assert for the scenario's THEN.
- **Low, which does not block.** The finding is a suspicion that the code does not prove. The finding is still listed in the pull request.

This rule keeps the doubt agent from looping the run on guesses. A doubt agent that could block on suspicion alone would use up the `review` loop limit of 1 on its first round.

**What the skill needs.** The `doubt` skill is new, in `factory/skills/own/doubt/`. It gets the practice packs of the languages that the run changed, through the same rule as the other review skills.

**A bug found on the way, not caused by this change.** A practice pack has a `review.md` file for review tasks. The engine picks it when the stage is in `_REVIEW_STAGES` (`skills.py:172`). That list holds skill names (`review-standards`, `review-spec`, `critique`), but the engine passes the stage id, which is `review` (`engine.py:888`). So no task in the `review` stage gets `review.md` today, and adding `doubt` to the list would not change that. The fix is to compare the task's skill name, not the stage id. It belongs to module 10 and is outside this proposal.

### 4B.8 One workflow for a full-stack app and a backend-only app

`feature.yaml` (4B) is the same file in both repos. Three things differ: the runbook overrides in the repo, the `runbooks:` line in the request, and the `tasks.md` that `plan` writes. No stage reads a YAML file that `plan` writes. `plan` writes only `tasks.md`, which is markdown, and it names its tracks in heading suffixes (Q20). The runbook files are repo configuration that the owner writes (Q21). After the owner approves, `tasks_from: tracks` (E8) joins the two.

The runbook fields below are sketches, as in 4B.5. The `test` field is a name I made up for the Q35 C override.

**A full-stack app: React and Python.**

```text
repo/
  pyproject.toml  package.json   both at the root (see "Where manifests must sit")
  api/openapi.yaml               the contract track
  backend/app/  backend/tests/   Python
  web/src/                       React (.tsx)
```

```yaml
# .factory/config/runbooks/contract.yaml
extends: contract
scope: ["api/openapi.yaml"]
---
# .factory/config/runbooks/backend.yaml
extends: backend
scope: ["backend/**", "pyproject.toml"]
test: {cmd: [pytest, backend/tests]}   # optional (Q35 C). Without it the track runs all the Python tests.
---
# .factory/config/runbooks/frontend.yaml
extends: frontend
scope: ["web/**", "package.json", "package-lock.json"]
```

The request names the change and its runbooks:

```text
change: add-csv-export
runbooks: [contract, backend, frontend]
```

`plan` writes one section for each track that has a scenario, as in section 5A. The engine then builds these tasks:
1. `contract`, which writes `api/openapi.yaml`.
2. `backend` and `frontend` in parallel. Both start from the contract branch, and the contract files are in their `deny` list (E10).
3. In `verify`, `test-python` and `test-typescript`, because both languages changed.
4. `review`, `security` and `archive`, as for every feature run.

**A backend-only API app.**

```text
repo/
  pyproject.toml
  api/openapi.yaml
  app/  tests/
```

The repo has a `contract` override and a `backend` override, and no `frontend` override. The request names `runbooks: [contract, backend]`, or `[backend]` when the app has no API file. `tasks.md` has two sections, and `verify` builds only `test-python`.

A full-stack repo can also get a backend-only spec. The request still names all three runbooks. Because no scenario needs the frontend, `plan` writes no frontend section and the engine builds no frontend task (4B.2).

**Where manifests must sit.** The engine detects a language only from a file at the repo root. `_exists_any` checks `worktree / name` and lists only the root's own files (`toolchains.py:81-87`). I ran detection on three layouts on 2026-12-02:

| Layout | Languages detected | Test tasks in `verify` | Changed files no profile covers |
| --- | --- | --- | --- |
| Full stack, `pyproject.toml` and `package.json` at the root | python, typescript | `test-python`, `test-typescript` | none |
| Full stack, `backend/pyproject.toml` and `web/package.json` | none | none | `backend/app/x.py`, `web/src/App.tsx` |
| Backend only, `pyproject.toml` at the root | python | `test-python` | none |

The second layout is common for a full-stack repo. There the run blocks at `verify` with `gate.no_test_results`. A repo override profile cannot fix this, because `any_file` still looks at the root, and every profile command runs from the root. Until `root` is built (Q50), a repo with subfolder manifests needs one of two workarounds:
1. A root `package.json` that uses npm workspaces, and a root `pyproject.toml` that points pytest at `backend/tests`.
2. Repo override profiles that detect on a root file the repo already has, and whose commands `cd` into the subfolder. A command runs with no shell, so this needs a small script for each profile.

Decided (Q50, owner, 2026-12-03): a language profile may name a `root` folder, such as `root: web`. Detection, `files` matching and every step then work inside that folder, and a profile with no `root` works as today. Module 17A holds the rule, and the build is a task (not built). The key covers one repo with several stacks. A feature that spans several repos is two requests with nothing to join them, and a repo that holds its stacks as git submodules is not supported, because a task's worktree leaves a submodule empty.

The owner asked on 2026-12-02: "what if the repo consists of multiple repos with different languages?" It has three readings, and `root` settles only the first. A request names one `repo`, and each run gets one worktree, so the engine has no multi-repo concept (checked on 2026-12-02: no `repos` or `submodule` handling in `config.py`, `loadcfg.py`, `intake.py`, `engine.py` or `gitops.py`, and `request.schema.json` has one `repo` field).

| # | Reading | What happens | Covered by Q50 |
| --- | --- | --- | --- |
| 1 | One repo, several folders, each in its own language | No language is detected when the manifests sit in subfolders (T4B.8-1). | Yes |
| 2 | Several separate repos that change together | Each repo is its own target, with its own run and pull request, and nothing joins them. The contract has no single home. | No. A run that edits two repos needs its own proposal, started from a real pair of repos. |
| 3 | A repo that holds other repos as git submodules | A task's worktree leaves a submodule folder empty (tested on 2026-12-02: 0 entries, no `package.json`), so `verify` finds no language. | No. Run the factory inside each repo, or replace the submodule with a folder. | The 4B.5 rule "A monorepo with both stacks needs no extra file" holds only when the manifests sit at the root.

**When no task is configured.** I ran each case against the engine's loader and `expand_tasks_from` on 2026-12-02, and validated the OpenSpec case with OpenSpec 1.6.0.

| Case | What the engine does today | Evidence |
| --- | --- | --- |
| A stage written with `tasks: []` | The loader refuses the workflow before any run starts: `stages.0.tasks: [] should be non-empty` | `minItems: 1` in `workflow.schema.json` |
| A generated task list that is empty | `expand_tasks_from` returns no tasks and raises no error. `_stage_finished` is `all(...)` over the tasks, and `all([])` is true, so the stage counts as done at once and goes to its join and gates with nothing to join. | `workflow.py:159-198`, `engine.py:640-642` |
| A listed runbook with no scenario | No task for that track, by design | 4B.2 |
| A request with no `runbooks:` line | One-shot (Q19). `feature.yaml` does not show this path yet. | 4B.6 |

What an empty track list would do in `implement`: the stage passes with no code. I expect `scope-diff` and `lint-clean` to pass on an unchanged branch, but I did not run them. The run then blocks at `verify` with `gate.no_test_results`, because no file changed. The test `test_a_feature_run_that_changes_no_tested_language_blocks_with_no_test_results` shows that block. So the run stops one stage late, and its message names missing tests instead of an empty plan.

A valid change can reach this case. A change whose only delta is `## REMOVED Requirements` has no scenario, and `openspec validate --strict` passes it (tested on 1.6.0). `plan-covers-scenarios` then has nothing to cover, so a `tasks.md` with no track section passes that gate too. The code that the removal makes dead still needs a task. So an empty plan is not a sign that no work is needed.

Decided (Q49, owner, 2026-12-02, for E8):
1. `tasks_from: tracks` refuses an approved `tasks.md` with no track, and blocks the run at `plan` with the error code `plan.no_tracks`.
2. The `plan` gate gives a `REMOVED` requirement the same rule as a scenario: at least one task must name it with `(removes: <requirement>)`. This extends Q11, so the ADR must state it.
3. Other generated stages keep today's rule. A research stage with nothing to gather may finish with no task.

## 5. File formats

### The change folder (OpenSpec's layout)

```text
openspec/changes/add-csv-export/
  proposal.md          why and what (owner)
  design.md            optional (owner)
  specs/report/spec.md the requirement deltas (owner)
  tasks.md             the plan (plan stage), ticked by the engine
```

### A delta the owner writes

```markdown
## ADDED Requirements

### Requirement: CSV output
The report command SHALL accept `--format csv` and print rows as CSV.

#### Scenario: CSV flag
- **WHEN** the user runs `report --format csv`
- **THEN** stdout is valid CSV with one header row
```

Confirm the bullet form (`- WHEN` or `- **WHEN**`) against the pinned OpenSpec version. The research found both forms in different sources.

### A plan the `plan` skill writes

```markdown
## 1. Flag
- [ ] 1.1 Add `--format` to the report CLI (scenario: CSV flag)
- [ ] 1.2 Add a CSV branch to the renderer (scenario: CSV flag)

## 2. Tests
- [ ] 2.1 Test that CSV has one header row (scenario: CSV flag)
```

OpenSpec does not define how a task names the scenario it covers. The parenthesized reference above is a convention this proposal adds (Q11).

## 5A. Multi-track plans

### The idea

The owner wants:
1. The contract defined first.
2. Frontend and backend built in parallel after it, each against the contract.
3. Each part built with its own skills. A frontend track can use skills that a backend track does not use.
4. An orchestrator that decides which tracks a feature needs.
5. Each track defined by a runbook, which the orchestrator uses.

### How it maps onto the engine today

These facts were checked on 2026-11-30.
- **Parallel tasks, each with its own skill and scope.** A stage holds several tasks. Each task names its own `skill`, `scope`, `deny`, `needs` and `out` (`workflow.schema.json`, `$defs.task`). Tasks with no ordering between them run in parallel.
- **Contract first.** A task with `needs: [contract]` starts its worktree from the contract task's branch (`gitops.create_task_worktree`, `gitops.py:110-125`). Both tracks therefore start with the contract files in place.
- **No overlap.** The workflow loader refuses two tasks that can run together and write overlapping scopes, unless a `shared_files` entry covers both (`workflow.py:474`). A frontend track and a backend track cannot edit one file by accident.
- **A task list built at run time.** `tasks_from` builds a stage's tasks from an earlier artifact and checks each item against the task schema before any worker starts (`workflow.py:159`). Today it reads only a JSON array. `tasks_from: languages` is a source the engine computes itself (`engine.py:610`), so a non-JSON source is possible.
- **Different skills.** A task names an upstream skill through `factory/skills.lock` (module 10). A frontend track can therefore use a pinned frontend skill.

### Draft model

- **The engine is the orchestrator, not a model (Q16).** The `plan` worker proposes tracks in `tasks.md`. The owner approves them at the Q6 stop. The engine turns each approved track into one task, using that track's runbook. No model decides at run time what runs. This keeps vision P2 ("Not: a model that plans and drives the run").
- **A runbook is a named recipe for one kind of track (Q17).** It sets the track's skill, default scope, deny paths, practice packs and test gate (Q24).
- **Tracks are declared in `tasks.md` (Q20).** The plan stays markdown.

A sketch of a multi-track `tasks.md`. It is not a decided format:

```markdown
## 1. Contract (runbook: contract)
- [ ] 1.1 Define `GET /reports?format=csv` in `api/openapi.yaml` (scenario: CSV flag)

## 2. Backend (runbook: backend, needs: 1)
- [ ] 2.1 Add the CSV renderer (scenario: CSV flag)
- [ ] 2.2 Test the header row (scenario: CSV flag)

## 3. Frontend (runbook: frontend, needs: 1)
- [ ] 3.1 Add a "Download CSV" button that calls the endpoint (scenario: CSV flag)
```

The engine turns this into three tasks: `contract`, then `backend` and `frontend` in parallel. Each gets its runbook's skill and scope.

### New engine work

| # | Change |
| --- | --- |
| E8 | A `tasks_from: tracks` source. The engine reads the approved `tasks.md`, builds one task per track from its runbook, and checks each like any generated task. It refuses a plan with no track (4B.8). |
| E9 | Runbook files: a shipped folder in `factory/`, with team overrides in `.factory/config/`. The engine loads and schema-checks them like workflows. |
| E10 | **Built (2026-12-03).** The contract stays fixed. The engine adds the contract track's files to `deny` for every later track (Q22), so a parallel track cannot change the contract under the other one. `workflow.py` `expand_tracks`; test `tests/workflow/test_tasks_from_tracks.py::test_every_track_but_the_contract_denies_the_contract_tracks_files`. |
| E13 | The engine ticks `tasks.md`, not the workers (Q23). After a track passes its gate, one engine step ticks that track's lines. No worker writes `tasks.md`, so parallel tracks never write one file. |

## 5B. Two levels of tests

The owner's rule: each track passes its own tests before the whole feature is tested. Those tests are part of the track's acceptance criteria. The whole-feature test works like a system integration test.

```mermaid
flowchart LR
  c["contract track<br/>+ its tests"] --> b["backend track<br/>+ its tests"]
  c --> f["frontend track<br/>+ its tests"]
  b --> j["join"]
  f --> j
  j --> i["verify: integration<br/>(whole feature)"]
  i --> r["review"]
```

| Level | What runs | Passes when | On failure |
| --- | --- | --- | --- |
| Track | The track's own test command, inside the track's task, before the join | The track's tests pass, and each scenario assigned to the track in `tasks.md` has a test | Only that track runs again. Passed tracks keep their work. |
| Feature | `verify` on the joined branch: per-language tests, plus an integration command if the repo names one (Q26) | Every test passes, and every scenario in the change has a test | The run goes back to `implement`, as today. |

Engine facts, checked on 2026-11-30:
- A gate exists only on a stage. The stage fields are `id`, `needs`, `tasks`, `tasks_from`, `task_template`, `join`, `gate`, `on_fail`, `on_conflict`, `approval`, `on_reject` and `sync_base`. A task has no `gate` field (`workflow.schema.json`).
- Stages run one at a time, in file order. `_current_stage` takes the first stage that is not done (`engine.py:576`). Two tracks therefore cannot run as two parallel stages.
- A rework resets the whole stage it returns to (`rework.py:241`). A failed track would rerun every track.

So a track-level test needs new engine work:

| # | Change |
| --- | --- |
| E11 | A gate on a task. The runbook names it. The engine runs it in the task's worktree when the task ends, before the join. |
| E12 | A retry for one task. A failed task gate retries only that task, with its own loop limit. Passed tasks keep their work. When the limit runs out, the run blocks for a person. |

## 5C. Deck and document (answers Q25)

The owner asked how a customer slide deck and a written document fit. Neither kind has checks built today. The vision requires each kind to earn autonomy through its own ADR. That ADR names three things: a deterministic gate on the output, a delivery sink, and a record of clean runs (row `2026-11-29-first-non-software-kinds-are-deck-and-document`, `openspec/specs/roadmap-phase-2/spec.md`). Until then, the work ends in a human approval.

### The shape does not change

A runbook is a task template with its gates. A deck or a document changes three things: the skill, the gate and the sink. The stage code in the engine does not change for either kind. The engine work in 5A and 5B (E8 to E12) serves every kind.

The sink belongs to the workflow, not to a track. `feature.yaml` sets `sink: pull_request` for the whole workflow. So:
- A document track inside a feature writes a markdown file into the repo, and the feature's PR carries it.
- A slide deck needs its own workflow. Its output is a binary file, which does not belong in the code repo (P2-10 says the same). That workflow sets a `doc` sink outside the repo.

### Fit by kind

| Kind | Skills | Deterministic gates | Sink | Blocked by |
| --- | --- | --- | --- | --- |
| Feature (code) | `implement`, `review-standards`, `review-spec` | `test-report`, `scope-diff`, `lint-clean`, track gates (Q24) | `pull_request` | This proposal (E1 to E12) |
| Document (report or memo) | `scope`, `gather`, `synthesize`, `critique` (the research set, module 5) | `every-claim-has-source`, and a schema on `source-notes` | `doc`: a folder in the repo or outside it (module 13) | The `every-claim-has-source` gate, and a `research` workflow |
| Customer slide deck | A skill that writes `.pptx`. None is in `skills.lock`, and the choice is unspecified (P2-10). | A schema on the slide outline; a command gate that opens the file and renders each page to an image; a human review of the rendered pages | `doc` to a folder outside the repo, or a new upload sink (unspecified) | A skill, a render gate, and a sink decision |

Facts for the document row, checked on 2026-11-30:
- `every-claim-has-source` is listed among the checks, but `gates.py` raises `_unbuilt` for it. Module 5 says the spec does not yet define how a claim matches a source.
- P2-10 calls the `research` workflow built. But `factory/workflows/` holds no `research.yaml`, and module 5 places `research` in phase 1b.

### Proposed order

1. The feature ADR (this proposal). Q29 confirms the order.
2. The document ADR. Its gate needs a spec first, which defines how a claim matches a source. The `research` workflow is then built, and the document runbook reuses it.
3. The deck ADR. It names a skill (approved through `skills.lock`), a render gate (which P2-8 could share), and a sink decision.

Each ADR names its gate, its sink and its clean-run record. A kind earns autonomy only after its clean-run record exists. A runbook for these kinds ships with its ADR. A run never creates one, because a proposed process is data and cannot add a gate or a script (P2-10).

## 5D. Local ports for parallel tracks (answers Q32)

I read how the engine grants local ports. The field `network_local_binding` is narrower than Q32 assumed.

Facts, checked on 2026-12-01:
- **It is a switch, not a port range.** It sets `allowLocalBinding: true` in the `srt` settings, and nothing else (`adapters/worker/sandbox.py:101-103`). The comment says: "macOS: any local port, in and out." The sandbox does not split ports between tasks.
- **Only a command task can have it.** A workflow task that names `skill` and sets `network` is refused with `config.invalid`, because "a skill task runs under Claude's sandbox, which has no network key" (`workflow.py:405-407`).
- **The engine never picks a port.** I found no port allocation in `engine.py` or in the adapters. Only Gradle's test step turns the switch on (module 17A, issue 255).

What this means for tracks:
- **A worker cannot start a dev server.** A skill task has no way to ask for local binding, and `implement` cannot run commands. So a track worker never competes for a port. This also means a worker cannot run its own tests (`implement/SKILL.md`).
- **The ports matter only for command tasks.** The track test gate (E11) and the integration test (Q26) are command tasks. If both start a server on one fixed port while two tracks run at once, they collide.
- **v2 differs.** Its builder and reviewers run in a harness that can start servers, so it gives each job a port range (`5100 + 10n`). This engine keeps workers away from servers.

So the answer to Q32 is smaller than it looked: the engine has nothing to allocate for workers, and a collision can happen only between two command gates that run in parallel.

## 5E. Languages and composable runbooks (from the owner's question)

The owner asked whether feature development should split by language (React for the frontend, Java and Python for the backend), and how to make a runbook composable.

### What the engine already does by language

Language is already a separate axis, and it is composable:

| Concern | How it is composed today | Where |
| --- | --- | --- |
| Which languages a repo has | Detected from files such as `package.json` or `pom.xml`. A repo override replaces a shipped profile. | `factory/languages/*.yaml`, module 17A |
| Format, lint, test, build commands | One profile for each language, with variants (Maven or Gradle, npm). | module 17A |
| Which languages a task touched | Matched from the run branch's diff against the profile's `files` globs. One detector serves every use. | `toolchains.language_tasks` |
| Coding rules for the language | A practice pack for each touched language. A task that touched Java and TypeScript gets both. A team override replaces or merges over a shipped pack. | `skills.practice_packs`, module 10 |
| Test tasks for a stage | One test task for each changed language, from `tasks_from: languages`. | feature `verify` |

Only five profiles ship (C#, Go, Java, Python, TypeScript), and only a Python practice pack ships (`factory/skills/own/practices/python`). The TypeScript profile names `own:practices/typescript`, and that pack does not exist.

### Assessment

**A feature does not need a split by language.** Splitting by language would duplicate what profiles already do, and it would break on a real feature. A Python service with a TypeScript frontend is two languages in one repo. A React feature that adds a Java endpoint touches both. Language answers "what tools and rules apply to these files". A track answers "which part of the feature is this, and who owns it". These are two separate questions.

**A track should not be tied to one language.** The track is a part of the feature (contract, backend, frontend). It then gets its language rules from the files it touches, through the practice-pack and profile mechanism that already exists. A `backend` track in a Java repo gets the Java pack. The same `backend` runbook in a Python repo gets the Python pack. The runbook does not change.

### Making a runbook composable

A runbook should not be one flat template per kind of track. Four layers, each already a separate concept:

```mermaid
flowchart TD
  r["Runbook: backend<br/>role, scope, gates, review skills"] --> t["Task for the track"]
  l["Language layer<br/>profile + practice pack<br/>(detected from the files)"] --> t
  s["Skill layer<br/>implement, plus a pinned upstream skill<br/>(skills.lock)"] --> t
  o["Override layer<br/>repo or team file<br/>(.factory/config)"] --> t
```

| Layer | Holds | Chosen by | Exists today |
| --- | --- | --- | --- |
| Runbook (the role) | Which part of the feature: scope globs, deny paths, the track gate, review skills, timeout | The approved plan names it (Q16) | New (E9) |
| Language | Format, lint, test, build commands, and the practice pack | The files the track touched, by code | Yes (17A and module 10) |
| Skill | The worker skill for the role, such as `implement`, plus any pinned upstream skill | The runbook names it | Partly: `skills.lock` ships empty |
| Override | A team's change to any of the layers above | A repo file that wins over a shipped file | Yes for languages and practice packs, new for runbooks |

Three consequences:
1. **A runbook names a role, not a language.** `backend` and `frontend` are the roles. The scope globs in a runbook are the one place a language leaks in, such as `web/**` or `services/**`. So those globs come from the repo's override, not from the shipped runbook, which carries safe defaults only.
2. **A track gate uses the language layer.** The runbook says "run this track's tests". The command comes from the profile of the language the track changed, so one `backend` runbook works for a Java repo and a Python repo. A repo with its own test command overrides it.
3. **An override can extend a runbook.** A team adds a `data` or `mobile` runbook as a file, with no engine change. A runbook can name a base runbook and change a few fields, the same way a practice pack override uses `merge: true`.

### What to build, and what to leave alone

| Item | Verdict |
| --- | --- |
| A shipped runbook for each language | **No.** It duplicates profiles and breaks on mixed repos. |
| A language-neutral runbook for each role (`contract`, `backend`, `frontend`) | **Yes.** Three shipped files, with safe default scopes. |
| A track gate that reads the language layer | **Yes** (Q33). The runbook asks for "test", and the profile supplies the command. |
| A runbook that extends another | **Yes** (Q34). One field, `extends`, with the merge rule that practice packs use. |
| The missing TypeScript practice pack | **Needed before a React track works well.** It is a gap in the shipped kit today. |
| A frontend skill from outside | **Later.** It enters through `skills.lock` with a pinned ref and an allowlist. |

### Risks

- **Two tracks can change one language.** A backend and a frontend that are both TypeScript (a Node API and a React app) each match the TypeScript profile. The track gate must run for the track's own files, not for the whole language. That needs the profile's test step to take a scope, and the current profiles run the repo's whole test command. Q35 asks how to scope a track test.
- **The practice pack is chosen from the whole run's diff today** (`engine.py:878-887`), not the track's files. A parallel track would receive the packs of the other track's languages. Q36 asks whether to scope packs to the track.

## 5F. ADRs and OpenSpec (answers the owner's question on Q29)

The word ADR names three different things here. Mixing them causes most of the confusion.

| What | Where | Written by | Holds | Lifetime |
| --- | --- | --- | --- | --- |
| This repo's ADR | `docs/adr/` in this repo | A session, for the owner | A pending question about the factory itself, with options | Until the owner accepts it. Its rule then folds into a `Decisions` table and the file is deleted. This proposal becomes one. |
| The engine's ADR | `docs/adr/` in a target repo | `delivery.write_adr`, from an approved architecture decision | The choice, the reason and the options considered | Permanent, with `status: accepted` |
| OpenSpec `design.md` | `openspec/changes/<id>/design.md` | The owner | The technical approach, and `### Decision:` entries for one change | Moves to `changes/archive/` with the change |

Facts behind the table (section 13 lists the sources):
- **OpenSpec has no ADR.** It records decisions inside a change, with no home outside it and no supersede tracking. On archive, only the delta specs merge into `openspec/specs/`. The design stays in the archived folder.
- **The engine's ADR writer is not wired.** `write_adr` runs only in its tests. The feature workflow has no architecture stage, so a feature run writes no ADR today.
- **The merge policy already guards the risky cases.** A run that changes a dependency manifest, or records an architecture decision, goes to a person.

### One home for each fact (vision P4)

| Question | Home |
| --- | --- |
| What must the system do? | The delta in the change, then `openspec/specs/` after archive |
| Why this change? | `proposal.md` |
| How will this change be built? Which choices matter only to this change? | `design.md` |
| A choice that outlives the change: language, framework, datastore, hosting, authentication or a major dependency (the gated choices in module 11) | An ADR in the target repo's `docs/adr/`, with `status` and `supersedes` |

**The rule:** if a decision in `design.md` still matters after the change is archived, it goes in an ADR, and `design.md` links to it. An archived folder named by date is a poor place to answer "why do we use this database".

### How they work together

```mermaid
flowchart LR
  g["Owner grills the idea"] --> w["Owner writes the change:<br/>proposal, deltas, design.md"]
  w --> d{"Lasting choice?"}
  d -->|yes| a["Owner writes an ADR<br/>in docs/adr/"]
  d -->|no| p
  a --> p["One spec PR<br/>(change + ADR)"]
  p --> m["Merged to main"]
  m --> r["Feature run starts"]
  r --> v["spec: openspec validate"]
  v --> i["plan, implement, verify, review"]
  i --> x["archive: change folder moves,<br/>deltas merge into specs/"]
  x --> o["ADR stays in docs/adr/"]
```

1. The owner writes the ADR in the same PR as the spec. That PR is the approval for both, so the engine needs no new stop (E4).
2. `spec` validates only the OpenSpec files. It does not read `docs/adr/`.
3. `implement` cannot edit `docs/adr/**`, `design.md` or the specs (E5).
4. `review-spec` checks the code against the specs and the decisions in `design.md`. It raises a finding when a dependency manifest changes and no ADR or design decision names the change. That is a review finding, not a new gate.
5. `archive` moves the change folder, so `design.md` goes with it. The ADR stays in `docs/adr/`, because it sits outside the change.
6. A later change that reverses a lasting choice writes a new ADR with `supersedes` set to the old one, in its own spec PR. A `MODIFIED` requirement covers behavior only, so it cannot carry that history.

### Format of a hand-written ADR

Use the front matter the engine already writes (`scope`, `repo`, `topic`, `status`, `supersedes`), so hand-written and engine-written ADRs read the same. The owner sets `status: accepted`, because the merged spec PR is the approval. The name is `<date>-<slug>.md`. The engine's own name, `<date>-<run id>.md`, needs a run, and the owner has none yet.

## 5G. ADRs, `openspec/specs/` and OpenSpec: how the three relate

### Two repos, two systems

The three are not one system. They live in two kinds of repo, and each repo has one system.

| | This repo (the factory) | A target repo (where the factory works) |
| --- | --- | --- |
| Current behavior | `openspec/specs/`: one file per module, with acceptance criteria and a `Decisions` table at the end | `openspec/specs/<capability>/spec.md` |
| A change in progress | A branch, with the module file changed in the same commit as its code (`AGENTS.md`, step 5) | `openspec/changes/<id>/`: proposal, deltas, design, tasks |
| A pending question | A `proposed` ADR in `docs/adr/` | Not used. The owner settles questions while writing the change (Q3). |
| A settled decision | A row in the `Decisions` table of the module file. The ADR file is then deleted. | An `accepted` ADR in `docs/adr/`, kept for good (Q39) |
| What checks it | `records.py`, `links.py`, `contracts.py`, `criteria.py` (`scripts/docs-check/`) | `openspec validate` at the `spec` stage (Q7) |

The ADR folder has the same name in both repos, and the rules are opposite:
- **In this repo,** `docs/adr/` holds only questions. `records.py` fails any ADR whose status is not `proposed` (`scripts/docs-check/records.py`, the `docs/adr` loop).
- **In a target repo,** `docs/adr/` holds only settled decisions, with `status: accepted`. Nothing deletes them.

The two never meet. `factory/` is copied into target repos, so nothing in it is allowed to reference this repo's `docs/` (`AGENTS.md`, Layout). The engine's `docs/adr` path names a folder in the target repo. So the factory's own rules never run against a target repo's ADRs.

### The same three jobs, mapped

Both systems do the same three jobs. They store them differently.

```mermaid
flowchart TB
  subgraph F["This repo"]
    direction LR
    fq["Question:<br/>proposed ADR"] -->|owner accepts| fr["Decision:<br/>Decisions row"]
    fr --> fs["Behavior:<br/>openspec/specs/ module"]
  end
  subgraph T["Target repo"]
    direction LR
    tq["Question:<br/>settled while writing"] --> tc["Change:<br/>openspec/changes/id"]
    tc -->|archive| ts["Behavior:<br/>openspec/specs/"]
    tc -.->|lasting choice| ta["Decision:<br/>accepted ADR"]
  end
```

| Job | This repo | Target repo |
| --- | --- | --- |
| Say what the system does | `openspec/specs/` module file | `openspec/specs/` |
| Record why, for good | `Decisions` row (Rule, Why, Not chosen, Id) | Accepted ADR |
| Hold an open question | Proposed ADR | None. The change is written once its questions are settled. |

### How to manage them

**In this repo, until the migration lands.** Q46 moves this repo to OpenSpec (section 5H). Until that commit:
1. Write a `proposed` ADR when a choice is a stop trigger (`AGENTS.md`).
2. When the owner accepts it, fold its rule into the module's `Decisions` table and delete the file, in one commit.
3. Change the module file in the same commit as the code.

After the migration, the same three rules hold, with `openspec/specs/<capability>/spec.md` in place of the module file (section 5H).

**In a target repo, the owner does three things for each feature.**
1. Write the change in `openspec/changes/<id>/`: `proposal.md`, the deltas, and `design.md` if it helps.
2. If a decision outlives the change, write an ADR in `docs/adr/` with `status: accepted`, and link it from `design.md` (Q39).
3. Merge both in one spec PR. The feature run starts after that.

**The factory does the rest.** It validates the change, plans it, builds it, and archives it into `openspec/specs/`. It never edits `docs/adr/` or `design.md` (E5).

### Where this proposal itself goes

This file is about the factory, so it follows this repo's rules, not OpenSpec's:
1. It becomes a `proposed` ADR in this repo's `docs/adr/`, with `supersedes: [2026-11-24-the-feature-workflow-stage-list]`.
2. When the owner accepts it, its rules fold into the `Decisions` table of module 5 (and module 6, 11 and 17A where they change), and the ADR file is deleted.
3. The code lands with the module file changes in the same commits.

Until the migration in section 5H lands, the factory does not use OpenSpec to build itself. After it, both repos use OpenSpec, and only the meaning of an accepted ADR differs (Q39).

### Two traps

- **Copying a factory rule into a target repo.** The fold rule and `records.py` belong to this repo. A target repo that deletes its accepted ADRs loses its only lasting record of why.
- **Treating `design.md` as the record.** It archives with the change. A decision that outlives the change belongs in an ADR (Q39).

### Sample: one capability in the customized format

This sample is module 12 (live view and steering), cut to two requirements. It was the trial module in the Q46 draft. It shows the three files that change shape. The change `note-on-blocked-task` is an example I made up. It changes one requirement and records one decision, and it is not a real request.

**What was tested on 2026-12-02.** These exact files sat in a scratch project with OpenSpec 1.6.0. The results:

| Step | Result |
| --- | --- |
| `openspec validate --all --strict` on the spec and the change | Both pass |
| `openspec validate --json` | The shape that section 11 test 8 describes: `items` with `id`, `valid` and `issues`, a `summary`, and `"version": "1.0"` |
| `openspec archive note-on-blocked-task --yes` | The `MODIFIED` requirement replaced the old one in the spec, with its new scenario. The `**Test:**` lines and the `## Contract` section stayed in place. The change moved to `changes/archive/2026-12-02-note-on-blocked-task/`, with `design.md` and its decision. |
| `openspec validate --strict` after the archive | Passes |
| The same, after deleting one `**Test:**` line | Still passes |
| A change whose decision has only a Rule, and no Id, Why or Not chosen | Still passes |

The last two rows matter most. OpenSpec checks its own grammar only. A missing test link or a missing decision field passes, so the factory needs its own check (see "Do we need skills that extend OpenSpec?" below). Nothing was tested on 2.2.0.

**1. The config: `openspec/config.yaml`.** OpenSpec has a `context` block and a `rules` list for each artifact. Its own skills read them through `openspec instructions` while they write a file. The tested run showed the `specs` rules and the `design` rules both reach the output of that command.

```yaml
schema: spec-driven

context: |
  This repo is a software factory. Each capability spec has a "## Contract" section
  with the public signatures, and every scenario names its test on a "**Test:**" line.

rules:
  specs:
    - 'Every scenario ends with a "**Test:**" line naming a test path and test name, or "**Test:** none, because <reason>".'
    - Keep the "## Contract" section at the end of the spec. Change it in the same change as the requirement.
  design:
    - 'Write each lasting decision as "### Decision: <title>" with the bullets Id, Rule, Why, Not chosen and Replaces.'
    - 'Replaces is "none" or "<change-id>#<decision-id>".'
```

Quote any rule that contains a colon followed by a space. Without quotes, YAML reads the line as a map. OpenSpec then prints "Rules for 'design' must be an array of strings, ignoring this artifact's rules" and drops all the rules of that artifact. The first tested run did exactly that.

**2. The capability spec: `openspec/specs/live-view-and-steering/spec.md`.** Two customizations: a `**Test:**` line in each scenario, and a `## Contract` section at the end.

````markdown
# live-view-and-steering Specification

## Purpose
You watch any running task through its live log and steer it with notes. The engine delivers a note at the next checkpoint, so workers stay headless and results stay repeatable.

## Requirements

### Requirement: Note delivery
The engine SHALL keep a queued note pending until it is marked delivered, and SHALL include every delivered note in each later prompt of that task.

#### Scenario: Note reaches the next attempt
- **WHEN** a note is queued and `mark_delivered` runs for it
- **THEN** every later prompt of that task contains the note text
- **Test:** factory/engine/tests/notes/test_notes.py::test_a_queued_note_is_pending_until_delivered_then_appears_in_every_later_prompt

### Requirement: Note refused for a finished task
The engine SHALL refuse a note for a task that has finished, with the error code `notes.task_finished`.

#### Scenario: Note for a done task
- **WHEN** the owner queues a note for a task whose status is `done`
- **THEN** the command fails with `notes.task_finished` and writes nothing to `notes.jsonl`
- **Test:** factory/engine/tests/notes/test_notes.py::test_a_note_for_a_finished_task_is_refused_with_a_clear_message

## Contract

- **Depends on:** 6A: `task_dir`, `read_task`, `append_event`.
- **Writes:** `notes.jsonl`; events `note_queued`, `note_delivered`.
- **CLI it backs:** `note`; the log tail for the dashboard.

```python
# notes.py
def queue_note(run_dir: Path, task_id: str, text: str, *, deny: list[str] | None = None,
               by: str) -> NoteRef                     # refuses a finished task: notes.task_finished
def pending_notes(run_dir: Path, task_id: str) -> list[Note]
def mark_delivered(run_dir: Path, task_id: str, note_ids: list[int], *, attempt: int) -> None
```
````

**3. A change: `openspec/changes/note-on-blocked-task/`.** Four files. `proposal.md` is plain OpenSpec, so it is not shown.

`specs/live-view-and-steering/spec.md`, the delta:

```markdown
## MODIFIED Requirements

### Requirement: Note refused for a finished task
The engine SHALL refuse a note for a task whose status is `done` or `failed`, with the error code `notes.task_finished`. The engine SHALL accept a note for a `blocked` task and keep it queued.

#### Scenario: Note for a done task
- **WHEN** the owner queues a note for a task whose status is `done`
- **THEN** the command fails with `notes.task_finished` and writes nothing to `notes.jsonl`
- **Test:** factory/engine/tests/notes/test_notes.py::test_a_note_for_a_finished_task_is_refused_with_a_clear_message

#### Scenario: Note for a blocked task
- **WHEN** the owner queues a note for a task whose status is `blocked`
- **THEN** the note is appended to `notes.jsonl` as queued
- **Test:** factory/engine/tests/notes/test_notes.py::test_a_note_for_a_blocked_task_is_queued
```

`design.md`, which holds the decision in the five fixed fields:

```markdown
## Context
`queue_note` refuses any task that is not running. A blocked task is not finished, so the refusal is too wide.

## Decisions

### Decision: A blocked task accepts a note
- **Id:** notes-blocked-accepts
- **Rule:** `queue_note` refuses only a task whose status is `done` or `failed`. A `blocked` task accepts the note.
- **Why:** A blocked run waits for the owner, and a note is how the owner says what to do next.
- **Not chosen:** Refuse and tell the owner to unblock first. That needs two commands for one intent.
- **Replaces:** none
```

`tasks.md`, with the `(scenario: <name>)` suffix from Q11:

```markdown
## 1. Notes
- [ ] 1.1 Accept a note for a blocked task in `queue_note` (scenario: Note for a blocked task)
- [ ] 1.2 Add the test for a blocked task (scenario: Note for a blocked task)
```

After the archive, the spec has three scenarios, and the decision sits in `changes/archive/2026-12-02-note-on-blocked-task/design.md`. The decision lives in the archive only. The Decisions row in section 5G stays in place, so the same decision is also kept there, and the two records must agree.

### Do we need skills that extend OpenSpec?

Yes, but fewer than it first seems. Most of the format can be taught through config, and a check script enforces the rest.

**What OpenSpec already ships.** `openspec init --tools claude` (1.6.0) writes six skills into `.claude/skills/`: `openspec-propose`, `openspec-explore`, `openspec-apply-change`, `openspec-update-change`, `openspec-sync-specs` and `openspec-archive-change`. It also writes six `/opsx:*` commands. Each skill reads `context` and `rules` from the config before it writes a file. So the owner's skills follow the customized format with no new skill, as long as the rules are in the config.

**What each layer does.**

| Layer | Teaches or enforces | Who uses it | New work |
| --- | --- | --- | --- |
| `openspec/config.yaml` `rules:` | Teaches the format: the `**Test:**` line, the `## Contract` section, the five decision fields | OpenSpec's shipped skills, when the owner writes a change | One file, shown above |
| A check script, for example a new `scripts/docs-check/openspec_conventions.py` (not built, the name is a proposal) | Enforces the format: every scenario has a `**Test:**` line, every `### Decision:` has its five fields, every `Replaces` names a decision that exists, and the contract signatures match the code | CI in this repo, and the `spec` stage in a target repo | New. Replaces `criteria.py`, `records.py` checks 5 and 10, and moves `spec-contracts/` to `openspec/specs/`. |
| The factory's `plan` skill | Writes `tasks.md` with the `(scenario: <name>)` suffix and one section per track (Q11, Q20) | The `plan` stage (section 4B) | New, already in the build list |
| The factory's `review-spec` skill | Checks the code against the deltas, the `**Test:**` links and the decisions in `design.md` | The `review` stage | A change, already in the build list (Q27, Q40) |
| The factory's `doubt` skill | Checks that each `**Test:**` test can fail and checks the scenario's THEN | The `review` stage (4B.7) | New, already in 4B |

**Why not write the factory's own versions of OpenSpec's skills.** Decided on 2026-12-02 (Q47): config, not copies. A copy of `openspec-propose` with the format built in would drift from the upstream skill with each OpenSpec release. A rule in config costs one line and survives an upgrade, provided OpenSpec keeps the `rules` field. That is not tested on 2.2.0, so it is test 10 in the pin task in section 11. If test 10 fails on 2.2.0, the pin stays on 1.6.0 and Q47 is reopened.

**Where the shipped skills live (Q48).** Committed, on OpenSpec 2.2.0. Run `openspec init --tools claude --scope project` and commit what it writes: seven skills in `.agents/skills/` (the six workflow skills and an `openspec` entry skill) and seven relative links in `.claude/skills/` that point at them. Claude Code reads the links. Checked on 2026-12-02: the links resolve, and git stores them as links (this repo leaves `core.symlinks` at its default, true on macOS and Linux). Never run `init` without `--scope project`: with no scope, 2.2.0 installs the skills into the person's home folder for every project. A pin change re-runs the install and commits the diff with the pin. On 2.2.0, `init` writes no `.claude/commands/opsx/` files, so a person uses the skills by name.

**Why a check script is still needed.** Config teaches a model. It does not stop a person or a model who ignores it. The tested run proved that `validate --strict` passes a scenario with no `**Test:**` line and a decision with no Why. Vision P1 needs a deterministic check, and only the script provides one.

**What workers may not use.** A factory worker does not run `openspec` and does not call the shipped skills, because `implement` cannot run commands (`implement/SKILL.md`). The engine runs `validate` and `archive` as command tasks. The shipped skills are for the owner, in part 4A.

**Open points.**
- **Tests on 2.2.0.** Test 10 in section 11 checks that the `rules` block still reaches `openspec instructions`. Q47 depends on it.
- **The check script's name and scope** are proposals.

## 5H. Migrating this repo's own specs to OpenSpec (Q46)

**Decision.** The owner chose on 2026-12-02 to move every spec in this repo to OpenSpec now (Q46), on the 2.2.0 pin (Q48). It replaces Q41. It is a stop trigger, because it changes where every spec lives, what every docs check reads, and two rows of `openspec/specs/process/spec.md`. So it has its own `proposed` ADR, separate from the feature-workflow ADR: [`docs/adr/2026-12-02-move-this-repos-specs-to-openspec.md`](../../openspec/specs/process/spec.md). It records the owner's answer, and the migration commit folds it into the new `process` spec. The plan below is what that ADR carries.

**The owner was told the cost.** The recommendation was to wait until the first live feature run, because `AGENTS.md` says to build product before process until item 12 of `docs/tasks.md` is done. Item 12 is in "Resume here" and is not ticked done. The owner chose to migrate now anyway.

### What OpenSpec lacks, and how this repo keeps it

Each row is something `openspec/specs/` does today, with a check behind it. OpenSpec has none of these, so each becomes a fixed section that OpenSpec leaves alone. Counts were taken on 2026-12-02 from `main` at `f8f6dea` and the module files.

| # | Item | Today | Kept as | Check that keeps it |
| --- | --- | --- | --- | --- |
| 1 | Contracts (signatures, fields, schemas) | 184 `def` and `class` lines in the 16 module files, more in the shared files | A `## Contract` section at the end of each spec, with the signatures in a fenced block | `spec-contracts/`, pointed at the new paths |
| 2 | Evidence (criterion to test) | 259 acceptance criteria, 242 ticked with a test path, 17 open | A `**Test:**` line in each scenario. An open scenario says why it has none. | `criteria.py`, reading scenarios |
| 3 | Settled decisions | 116 `Decisions` rows across the module files, the shared files, `phase-2.md` and `openspec/specs/process/spec.md` | A `## Decisions` table at the end of each spec, with the same four columns (Rule, Why, Not chosen, Id) | `records.py` check 10 |
| 4 | Open questions | `proposed` ADRs in `docs/adr/` | Unchanged. An ADR is still a question, folded into a spec's `## Decisions` on acceptance. | `records.py` check 5 |
| 5 | Module dependencies | "Depends on" lists and the dependency map in `shared/20` | A `## Depends on` section in each spec, and one `dependencies` spec for the map | `contracts.py` |
| 6 | Build waves and phases | Each module's title block, `phase-1.md`, `phase-2.md` | Front matter at the top of each spec (`wave`, `phase`), and one `roadmap` spec | A small new check, or none |
| 7 | Examples that must validate | Every YAML and JSON example is checked against its schema | The same fenced examples, kept in `## Contract` | `spec-contracts/` |
| 8 | Diagrams | 14 Mermaid blocks | Kept in the spec, outside `## Requirements` | `mermaid.mjs` |
| 9 | Glossary | Section 2 of `phase-1.md` | One `glossary` spec, named in `openspec/config.yaml` `context` | None |
| 10 | Process rules | `openspec/specs/process/spec.md` and its `Decisions` table | One `process` spec | `records.py` |

Tests 1 to 3 in section 11 already show that OpenSpec 2.2.0 accepts the extra sections and the `**Test:**` line under `validate --strict`, and that `archive` keeps them.

### The end state

```text
openspec/
  config.yaml                       schema: spec-driven, plus context naming the glossary
  specs/
    kit-and-configuration/spec.md   was modules/03
    intake-and-triage/spec.md       was modules/04
    workflows-and-plugins/spec.md   was modules/05
    engine-core/spec.md             was modules/06
    git-and-github/spec.md          was modules/07
    gates-and-rework/spec.md        was modules/08
    worker-adapters/spec.md         was modules/09
    skills/spec.md                  was modules/10
    human-stops/spec.md             was modules/11
    live-view/spec.md               was modules/12
    delivery/spec.md                was modules/13
    token-tracking/spec.md          was modules/14
    dashboard/spec.md               was modules/15
    drivers/spec.md                 was modules/16
    housekeeping/spec.md            was modules/17
    language-toolchains/spec.md     was modules/17a
    shared-contracts/spec.md        was shared/18 and shared/19
    dependencies/spec.md            was shared/20
    glossary/spec.md                was phase-1.md section 2
    roadmap/spec.md                 was phase-1.md and phase-2.md
    process/spec.md                 was openspec/specs/process/spec.md
  changes/                          one folder per change in progress
    archive/                        finished changes, dated
.agents/skills/                     OpenSpec's seven skills (Q48)
.claude/skills/openspec*            seven links into .agents/skills/ (Q48)
docs/adr/                           unchanged: proposed ADRs only
docs/vision.md                      unchanged: the destination, not a spec
scripts/docs-check/                 the same checks, reading openspec/specs/
```

A folder is named by what it does, so the module numbers go. The build order moves into each spec's front matter (`wave`). Two files have no place yet: `shared/21-decisions-and-sources.md`, whose job each spec's `## Decisions` takes over, and `shared/appendix-a-operator-walkthrough.md`, which could move to `docs/tutorial.md`. Both are open points for the migration ADR.

### How a change works after the migration

1. **Propose.** Write `openspec/changes/<id>/`: `proposal.md`, the deltas and `tasks.md`.
2. **Ask.** A stop trigger also gets a `proposed` ADR in `docs/adr/`, as today.
3. **Validate.** `openspec validate --strict`, then this repo's docs checks.
4. **Build.** Code and tests, in the same branch as the change.
5. **Archive.** `openspec archive` merges the deltas into `openspec/specs/` and moves the change to `changes/archive/`.
6. **Fold.** An accepted ADR becomes a `## Decisions` row in its spec, and the ADR file is deleted, as today.

One thing still differs from a target repo. Here an ADR is a question that ends as a `## Decisions` row. In a target repo an accepted ADR is kept for good (Q39). Both use `docs/adr/`, and only this repo's checks enforce the fold rule.

### Migration plan

Each step ends in a state the docs checks can verify. History is not migrated: git keeps it, and `docs/adr/README.md` explains how to read a deleted file.

1. **Pin and prove.** Done: 2.2.0, ten tests, section 11.
2. **Write a converter.** A script turns one module file into one spec: title block to front matter, criteria to scenarios, signatures to `## Contract`, the `Decisions` table as it is. A criterion it cannot turn into WHEN and THEN goes on a list for a person.
3. **Convert one module first.** Module 12 (live view), the smallest. `openspec validate --strict` must pass, and the converted spec must read well. Section 5G has a hand-made sample of it.
4. **Move the checks.** Point `criteria.py`, `records.py`, `contracts.py` and `spec-contracts/` at `openspec/specs/`. Each must report the same totals as before: 259 criteria and 116 decision rows.
5. **Convert the rest in one commit.** All 16 modules, the shared files, the phase files and `openspec/specs/process/spec.md`. Delete `openspec/specs/` in the same commit, so there is one source of truth.
6. **Update the readers.** 21 files name `docs/design`: `AGENTS.md` (9 places), 8 scripts, 4 skill files and 8 other docs. Each is updated or removed in the same commit as step 5. `revise-spec` scores files under `openspec/specs/`, so it changes too.
7. **Record the start.** The first commit after the move is the new baseline. Every later spec change goes through `openspec/changes/`.

### Risks

1. **Criteria that are not behavior.** A rough count on 2026-12-01 found that only 43 of the 259 criteria mention a condition (when, then or if). The rest may state a rule that a scenario must still phrase as an event. Step 2's list gives the real number. It was not counted again.
2. **A process change needs a delta.** OpenSpec refuses a change with no spec delta (test 7). A process rule lives in the `process` spec, so a rule change is a delta to it. A typo fix skips OpenSpec and is a plain commit.
3. **Work in progress.** Every open branch that edits `openspec/specs/` must land or rebase before step 5, or it needs converting.
4. **The rule on process work.** `AGENTS.md` asks the owner before new process work until item 12 is done. The owner's answer to Q46 is that ask.
5. **Windows.** The `.claude/skills/` links need symlinks. Windows is phase 2, so this waits.

## 6. Engine changes

This is the part that changes processing logic. Each change touches a shared contract or a module, so each is a stop trigger under `AGENTS.md`.

| # | Change | Why | Where it lands |
| --- | --- | --- | --- |
| E1 | **Decided.** An approval stage joins its tasks into the run branch, runs its gates, and only then stops for the owner | So `tasks.md` is checked before the owner sees it, and it is on the run branch when `implement` starts. Today the approval path calls neither the join nor the gates (`engine.py:600-607`). | `_run_stage` and `_human_stop` in `engine.py`, module 6 (lifecycle) and module 11. See "E1 in detail." |
| E2 | **Built (2026-12-03).** The approval page shows the change's files |  Without it, the owner approves blind. The page renders from disk with no LLM, so P2 holds. | Module 11 (decision packet), `page.py`, `decisions.py`. |
| E3 | The request names the change and its runbooks | The engine needs to know which folder to read (Q8) and which tracks to build (Q28). | Two new request fields, `change` and `runbooks`. Shared contract ([section 18](../../openspec/specs/shared-contracts/spec.md)), and `request.schema.json`. |
| E4 | The change exists in the base branch before the run starts | The run worktree is created from the base when triage ends (`engine.py:504`). A change that is not in the base cannot be read. | Process and intake check. Recommended: the spec is its own PR, merged first. This matches `AGENTS.md`, which requires a spec approved before code. |
| E5 | `implement` cannot change the specs or the checks that judge it (Q30) | **Built (2026-12-03).** The owner chose `checks under policy` (ADR `2026-12-03-where-a-repo-lists-its-check-script`, option A). A workflow's `policy.checks` names the repo's check script and test config; both gates deny them, so a track that edits one fails the scope-diff gate. The shipped runbooks deny `openspec/**` and `docs/adr/**`. Tests: `tests/gates/test_e5_checks.py` and `test_e5_deny.py`. The proposal said the gate reads the base branch's copy; the build denies the path instead, which blocks the edit outright and needs no base read. |
| E6 | A command task runs `openspec archive` | See section 4B. | `feature.yaml`, plus a command task allowed to write `openspec/specs/`. |
| E7 | Remove `propose` from `feature.yaml`; add `plan` | The owner's request. `propose` stays in `bug-fix.yaml`. | `feature.yaml`, `factory/stages.map.yaml`, new `factory/skills/own/plan/`. |

### E1 in detail

- **No flag is needed, and Q5 still holds.** No shipped workflow has a stage with both `gate:` and `approval: human`. `bug-fix.yaml:23` and `feature.yaml:15` have an approval stage with no gate. `_triage` uses `when-low-confidence`, which takes a different path (`engine.py:484`). Making `approval: human` run its gates first changes nothing for them. Only the new `plan` stage has both.
- **A failed gate stops at the stage.** The run goes to the stage's `on_fail`, and the owner is not asked. The owner sees only a plan that already passed its checks.
- **Rework.** The next visit's task worktree starts from the run branch, which already holds the old `tasks.md` (`gitops.py:119`). The worker edits that file rather than starting blank. Whether the owner's notes steer the edit is not tested.
- **Not decided:** what happens to a rejected plan's `tasks.md`. Reject ends the run. Whether its branch is discarded is not checked.

### Things that change with it

- Module 5: the Decisions row `2026-11-24-the-feature-workflow-stage-list` (needs a superseding ADR), the feature section, and the tests `test_feature_matches_the_owner_decided_shape` and `test_feature_has_no_architecture_stage` (`factory/engine/tests/workflow/test_workflow.py`). Both assert the four-stage shape, so they fail by design.
- Module 5 acceptance criteria (lines 397 to 399 of `05-workflows-and-plugins.md`) are ticked against the old shape. They need new evidence.
- `openspec/specs/roadmap-phase-1/spec.md`: the pilot line and the feature row (lines 51, 56, 59).
- `docs/decisions.md`: any line that records the old feature choice.

## 7. Tools

**Decided (Q7): the CLI.** The factory runs `openspec validate --strict` and `openspec archive --yes` as command tasks. The other option was a Python checker. It would copy OpenSpec's grammar and drift from it.

What the choice needs:
- **Node 22.20 or later.** `srt`, the sandbox runner, needs 22.12 or later (`sandbox.py`). The floor rises by one minor step.
- **`openspec` on the sandbox `PATH`.** A command task gets a minimal environment (`PATH`, `HOME` and locale, plus `FACTORY_*`) and no network. `npx openspec` cannot download it, so the owner installs it beforehand. `factory doctor` (`kit.py:191`) checks for it and names the fix.
- **A pinned version.** Decided: 2.2.0 (Q48). The latest is 2.2.0 (2026-11-24). The docs disagree on command names (`/openspec-*` in the README, `/opsx:*` in the repo's `docs/opsx.md`, which this repo does not hold). Check the pin against the real CLI first, and try the `validate --json` output and the `RENAMED` syntax by hand. Q9 decides where the pin lives.
- **A kit change.** `factory/` is copied into other repos (`AGENTS.md`, Layout). A repo with no `openspec/` folder cannot run a feature. Q10 decides what happens then.

## 8. What happens at merge

- **Merged:** the deltas are in `openspec/specs/`, and the change sits in `changes/archive/YYYY-MM-DD-<id>/`.
- **PR rejected:** `main` is unchanged. The change folder stays in the base, so the run can start again.
- **Run abandoned:** the change stays in the base, and nothing is archived.
- **Two open changes to one capability:** both edit `openspec/specs/<cap>/spec.md`, so the second merge conflicts. Q14 sets the rule.

## 9. Costs and risks

1. **The owner writes a spec file for each feature.** That draws on the owner's attention, which vision P3 counts as the scarce resource. The gain is a plan grounded in a settled spec, so approval is short. The ADR states this trade-off.
2. **This reopens a Decisions row and changes engine behavior.** Both are stop triggers, so the owner must accept an ADR.
3. **E1 is engine-wide if done globally.** Limit it to stages that need it, or the change reaches bug-fix and chore.
4. **Feature had no live proof.** Settled on 2026-12-15: a live `feature-oneshot` run finished on `plaktoz/factory-live-feature-check` (run `the-readme-states-the-project-version-0gaw0`, pull request #4 merged). See section 10A, item 15.
5. **OpenSpec's docs conflict** (section 7). The research could not run the CLI, so the `validate --json` output and the `RENAMED` syntax are unconfirmed.
6. **A one-shot request gets no plan review (Q19 B).** A large request that names no runbook reaches the pull request with no plan check before implementation. Q28 A makes this the owner's choice: naming runbooks is how the owner asks for a plan.
7. **The deck and document kinds depend on gates and skills that do not exist yet** (section 5C). Their workflows cannot run until those ADRs land.

## 10. Open questions

Section 10A lists what is open. Every earlier round is answered (section 3).

### 10A. Open items, and what settles each

No item waits on the owner. The owner answered all five items of the decision page on 2026-12-02 and 2026-12-03: Q46, Q48, Q49 and Q50, and the router gaps G1, G3, G4 and G7, all in section 3. A new item that needs the owner goes in a table here, with its options, a recommendation and the fact it rests on, because a session that starts on `main` has no decision page.

As of 2026-12-03: G4 is built, the `review.md` bug (item 7) is settled by the code, and the ten pin tests were re-run on 2.2.0 and match the table (`/tmp/pin/run_pin.sh`, scratch). E2 is built (2026-12-03): a feature run's approval page lists its change's files; tests in `tests/decisions/test_approval_lists_change_files.py` and `test_page.py`. Items 12 and 14 are built (PR #320, 2026-12-03, checked against the code and 17 targeted tests). Nothing in 10A is left to build. The live feature run is done (item 15). This file moves to `docs/archive/` in the pull request that records this run.

Other items, and how each was settled.

| # | Item | Outcome | Evidence |
| --- | --- | --- | --- |
| 6 | Run the pin tests on 2.2.0 | Done on 2026-12-02. Ten tests, same results as 1.6.0, one difference in `init`. | Section 11, T11.a-1 |
| 7 | The `review.md` bug (a review task never gets its pack's `review.md`) | **Done (2026-12-03).** The engine passes the task's skill name, not the stage id: `engine.py` calls `skills.practice_packs(languages, spec.skill, ...)`. The choice is tested in `tests/skills/test_skills.py` (a review skill gets `review.md`). The shipped python pack has no `review.md` yet, so a review task gets `SKILL.md` until a pack adds one; that is content, not this bug. The earlier line numbers (`skills.py:172`, `engine.py:888`) were stale. | 4B.7 |
| 8 | Severity for the `security` stage | Decided at the recommendation, and logged in `docs/decisions.md`: `no-blocking-findings` stays, so a low finding passes and is listed in the pull request. A stricter bar needs its own check name and is a later change. | 4B.3 |
| 9 | Review loop limit | Decided at the recommendation: stays 1 per track. The shipped `feature.yaml` uses 1 for `review` and 2 for `implement` and `verify`. Raise it after a live run shows a second round is needed. | `factory/workflows/feature.yaml` |
| 10 | Does the doubt agent also run in `plan`? | Decided at the recommendation: no, `review` only. A second doubt agent in `plan` doubts the plan and not the code. Revisit after a live run. | 4B.7 |
| 11 | The one-shot path (a request that names no runbook) | Decided at the recommendation: a second workflow file `feature-oneshot.yaml`, chosen at intake when `runbooks:` is absent. A stage field would change the schema. | Q19, Q28, 4B.6 |
| 12 | The security check at load time | **Built (2026-12-03, PR #320).** A `feature` or `feature-oneshot` workflow with no `review-security` task before `archive` is refused at load (`workflow.py`, `SECURITY_SKILL`). | `tests/workflow/test_feature_security_review.py`; 4B.3 |
| 13 | Runbook field names | Decided when E9 is built. The sketches in 4B.5 and 4B.8 are the starting point. | 4B.6 |
| 15 | The live feature run on a pilot repo | **Done (2026-12-15).** Run `the-readme-states-the-project-version-0gaw0` on `plaktoz/factory-live-feature-check` (workflow `feature-oneshot`, request `readme-version-line`): triage, spec, implement, review (standards, spec, doubt), security and archive ran, and pull request #4 merged with `Version: 0.1.0` in `README.md` and the change archived into `openspec/specs/readme/spec.md`. `verify` was skipped with `factory skip --gate no-test-results`, because the pilot repo has no tests, so this run shows no test gate passing. The `feature` workflow with runbooks (tracks, `plan`, the plan approval) did not run: the request named no runbook. Three runs were needed, and each stop was a defect, fixed on `main`: PR #336 (`validate` and `archive` named no `out` file, so a passing `openspec validate` failed the attempt) and PR #339 (`review-spec`, `review-standards` and `critique` did not spell out the finding fields, so a worker added a `blocking` key and failed the schema gate three times). Not shown: the multi-track path, a rejected plan, and a run with real tests. | `~/.factory/runs/github.com/plaktoz/factory-live-feature-check/the-readme-states-the-project-version-0gaw0/events.jsonl` (run folder, not in git); PRs #336, #339 here and #4 there |
| 14 | What a rejected plan's branch does | **Built (2026-12-03, PR #320).** A reject ends the run `aborted` and keeps the run branch, each finished task's branch and the worktree, so a person can read the plan; `gc` removes them later. Logged as `rejected-plan-keeps-its-branches` in `docs/decisions.md`. | `test_a_reject_keeps_the_run_branch_and_the_finished_task_branches_for_a_person` |

## 11. Build list for the ADR

This section lists what the ADR must carry, grouped by module. Each row is a stop trigger under `AGENTS.md`, and each changes a module file in the same commit as its code.

| Module | Change | Source |
| --- | --- | --- |
| 5 (workflows) | New `feature.yaml`: `spec`, `plan`, `implement`, `verify`, `review`, `archive`. Remove `propose` from feature only. A `runbook` file type, with `extends`. A `tasks_from: tracks` source. | E7, E8, E9, Q34 |
| 6 (engine core) | An approval stage joins its tasks and runs its gates before it stops. A gate on a task, and a retry for one task. The engine ticks `tasks.md`. | E1, E11, E12, E13 |
| 4 (intake) and 18 (contracts) | Two request fields, `change` and `runbooks`. A request that names no runbook is one-shot. | E3, Q8, Q28 |
| 8 (gates) | A gate runs the base branch's copy of the check script and test config. | Q30 |
| 10 (skills) | A `plan` skill. `review-spec` checks the deltas, scenario coverage and a dependency change with no named decision. A track gets only the practice packs its scope matches. | E7, Q27, Q36, Q40 |
| 11 (human stops) | The approval page shows the change's files. | E2 |
| 13 (delivery) | `openspec archive` runs in the branch. The PR carries code, tasks and specs. | E6 |
| 17A (toolchains) | A track's test command comes from the language profile of its files, with a repo override. | Q33, Q35 |
| 3 (kit) | A pinned OpenSpec version, 2.2.0, in config. `factory doctor` checks the CLI and its version. The seven skills are committed as `.agents/skills/` and `.claude/skills/` links, from `init --scope project`. `factory doctor` also refuses an `openspec/` folder with no skills, and warns when the installed CLI is not the pin. | Q7, Q9, Q48 |
| 5 (workflows), 8 (gates), 18 (contracts) | The router: a `route` field on a failure edge, a task-level reset, `classname` kept in the test report and a test-file rule in each language profile, and an optional `findings` list in `feedback.schema.json`. | G1 to G8, E14 to E17 |
| 5 (workflows), 10 (skills) | `tasks_from: tracks` refuses a plan with no track (`plan.no_tracks`), and the `plan` gate needs a task for each `REMOVED` requirement. | Q49 |
| 17A (toolchains) | A language profile may name a `root` folder: detection, `files` matching and every step run inside it. A profile with no `root` works as today. The module 17A `Decisions` row and body text already state the rule, so the build adds the key, the tests for the subfolder layout, and the criterion. | Q50 |
| Runbooks | Three shipped files: `contract`, `backend`, `frontend`. Language-neutral, with safe default scopes. | Q17, Q21, section 5E |

Decisions with no engine work: Q3, Q5, Q6, Q10, Q14, Q15, Q16, Q18, Q19, Q24 to Q26, Q29, Q37 to Q43, Q47, Q48. Q46 has its own ADR (section 5H), and its own build list there. They go into the ADR as rows only.

### Task: pin OpenSpec to 2.2.0 and re-run the ten tests

**Pin.** Decided (Q48, 2026-12-02): pin OpenSpec 2.2.0, the latest release (2026-11-24). Q9 decides where the pin lives, and `factory doctor` checks it.

**Fallback.** None now. The ten tests passed on 2.2.0 with the same results as 1.6.0. If a later pin changes a result, the pin stays where it is until the owner decides.

**Status.** The ten tests were run on both versions on 2026-12-02, one script, the same files, in a scratch folder. The result is in the table below. The 1.6.0 results for tests 1 to 9 first came from a run on 2026-12-01, and the 2026-12-02 run agrees with all of them. The script is not kept in the repo, so a session that re-runs the tests writes it again from the table.

**Re-run.** Run the ten tests again whenever the pin changes, and compare each result with the table. Stop if any result changes.

| # | Test | Result on 1.6.0 | Result on 2.2.0 |
| --- | --- | --- | --- |
| 1 | A spec with extra `## Contract`, `## Evidence` and `## Decisions` sections, under `validate --strict` | Passes | Same |
| 2 | Archive a change into a spec that has those sections | The sections are kept, and the new requirement goes in before `## Contract` | Same |
| 3 | A `**Test:**` line inside a scenario | Passes | Same |
| 4 | A `### Notes` heading directly under `## Requirements` | Fails, because any `###` heading there counts as a requirement | Same |
| 5 | A requirement with no scenario | Fails | Same |
| 6 | A change with a spec delta and no `tasks.md` | Passes | Same |
| 7 | A change with tasks and no spec delta | Fails | Same |
| 8 | `validate --json` | Stable shape: items with `id`, `valid` and `issues`, plus a summary and a version of "1.0" | Same |
| 9 | `openspec schema` (custom workflows) | Marked experimental | Same |
| 10 | The `rules` block in `openspec/config.yaml` reaches the output of `openspec instructions`, for the `specs` and `design` artifacts (Q47 depends on it) | Both reach it. A rule that holds a colon followed by a space must be quoted, or OpenSpec drops all the rules of that artifact. | Same |

**Two things that did differ on 2.2.0** (run on 2026-12-02):
1. **`openspec init --tools claude` writes elsewhere.** On 1.6.0 it writes six skills to `.claude/skills/` and six commands to `.claude/commands/opsx/`. On 2.2.0 it has a `--scope global|project` option.
   1. With `--scope project`, it writes seven skills (a new `openspec` entry skill is the seventh) into the project's `.agents/skills/`, and seven relative links in `.claude/skills/` that point at them. It writes no `.claude/commands/`. The links resolve, so Claude Code finds the skills. Q48 uses this.
   2. With no `--scope`, in a run with no terminal, it installed the seven skills into the person's home folder, `~/.agents/skills/`, with links in `~/.claude/skills/`, for every project on the machine. That happened once in this session, on 2026-12-02, and was undone: seven folders, seven entries in `~/.agents/.skill-lock.json`, and seven links.
   3. A correction. An earlier pass of this section said that no flag writes `.claude/skills/`. That pass listed files only and missed the links.
2. **The Node floor.** 2.2.0 needs Node 22.20 or later. 1.6.0 needs Node 20.19 or later. Section 7 already assumed 22.20, because `srt` needs 22.12.

The two points that section 7 listed as unconfirmed are now checked. The `RENAMED` syntax (`- FROM: ...` and `- TO: ...` under `## RENAMED Requirements`) validates on both versions. The command names are `/opsx:*` as files in `.claude/commands/opsx/` on 1.6.0. On 2.2.0 `init` writes the skills and no commands, so a skill name such as `openspec-propose` is what a person types.

**Q46 is settled.** The owner chose to migrate every module now (Q46, 2026-12-02), on the 2.2.0 pin. Section 5H is the plan.

### Order of work

1. The ADR, from this file (Q29: feature first). The migration of this repo's specs (Q46, section 5H) is a second ADR. It does not block this one, and it is not blocked by it, except that both use the 2.2.0 pin and the skills of Q48.
2. E1, then E11 and E12. The track gate needs both, and E1 alone is testable with the shipped `bug-fix` unchanged.
3. The request fields and the `spec` stage, with the pinned CLI. Run the pin task above first.
4. Runbooks and `tasks_from: tracks`.
5. `plan`, `archive` and the new `review-spec` checks.
6. A live feature run on a pilot repo. Done on 2026-12-15 (section 10A, item 15).

## 12. Not in scope

- `bug-fix`, `chore`, `new-app` and `research`, unless a later decision changes that (Q5 limits the first step to feature).
- The architecture stage. It stays out, as decided in `2026-11-24-the-feature-workflow-stage-list`.
- The deck and document workflows (section 5C) until their ADRs are accepted.
- Moving this repo's own specs. Q46 decides it, and section 5H is the plan, but the move has its own ADR and its own pull requests.
- Phase 2 items.

## 13. Facts this rests on

From the engine (checked on 2026-11-30):
- `approval: human` skips gates: `engine.py:600-607`, and `_human_stop` at `engine.py:1201`.
- A task's edits reach the run branch only at a join, which a human stop never reaches: `gitops.join` (`gitops.py:213`), called from `_join_and_gate` (`engine.py:1091`).
- `scope-diff` checks every committed worktree file against scope and deny: `gitops.check_scope_diff` (`gitops.py:362`).
- A command gate runs under the sandbox, in the worktree, with no network and a 30-minute timeout (`gates.py`, `command.py`).
- `tasks_from` reads a JSON array from `tasks/*/work/<name>` and rejects anything else (`engine.py:898-905`, `workflow.py:159-175`).
- The approval packet is fixed text (`decisions.py:89`). The PR body lists changed files by name, not their content (`summary.py`).
- `sink` is a workflow key, set once for each workflow (`factory/workflows/feature.yaml:3`).
- `every-claim-has-source` raises `_unbuilt` (`gates.py`). No `research.yaml` exists in `factory/workflows/`.
- `network_local_binding` only sets `allowLocalBinding: true`, and a skill task cannot use it (`sandbox.py:101-103`, `workflow.py:405-407`).
- A task gets practice packs from the whole run's changed languages, not its own files (`engine.py:878-887`). Only a Python pack ships.
- `records.py` fails an ADR in this repo's `docs/adr/` whose status is not `proposed`.
- `delivery.write_adr` has no caller outside its own tests (`factory/engine/tests/delivery/test_delivery.py`). The merge policy sends a run to a person when it changes a dependency manifest or records an architecture decision (`never_auto_if`, module 13).
- OpenSpec's concepts page never mentions an ADR. Decisions sit in a change's `design.md` under `### Decision:` headings, and archive merges only the delta specs (read 2026-12-01).

From OpenSpec (research, 2026-11-30, primary sources in the GitHub repo):
- The layout, delta headers, requirement and scenario headers, and archive behavior, as in sections 5 and 8.
- Node 22.20 or later. Latest 2.2.0 (2026-11-24), MIT.

Unconfirmed: the exact `validate --json` output, the `RENAMED` syntax, and whether SHALL and MUST are enforced beyond a warning.

## 14. The model: Super Board, and work beyond development

The owner named Super Board (https://erictechpro.github.io/super-board/, v3.3.0, read on 2026-11-30) as the model. Super Board calls itself "An autonomous GitHub Project board for Claude Code." Cards move from Backlog to Ready (the owner), then to Building, QA and Review (skills the board runs), and to Done when the pull request merges. A blocked card returns to the owner.

| Super Board | The factory today | This proposal adds |
| --- | --- | --- |
| Backlog and Ready, owned by a person | Intake: a `factory` label, the inbox, or `factory add` | The owner's spec, written outside the engine (Q3) |
| `/super-collect` files cards from Sentry, PostHog, issues and PRs | GitHub issues and the inbox only | Nothing. A later idea. |
| Building (`super-build`: own worktree, smallest change, draft PR) | `implement`, in its own task worktree | Tracks, one per runbook (5A) |
| QA (`super-qa`: evidence, test gaps, bounce back to Build) | `verify`, with `on_fail` back to `implement` | A track gate, then the integration test (5B) |
| Review (`super-review`, then a merge gate) | `review` and the merge policy (module 13) | `review-spec` checks the OpenSpec deltas |
| "The board is the only state" (a GitHub Project) | State is files (`run.json`, `task.json`), so work continues from the repo alone (vision P4) | No change |
| Lanes are fixed: Build, QA, Review | Stages come from a workflow file | Tracks come from the approved plan |

Super Board shows only software work. Its page does not say how it splits or runs work in parallel, or what a runbook is. The vision points further: "Any kind of work a person could delegate. Software is the first kind" (`docs/vision.md`, section 2). Each new kind needs a check that tells right from wrong without a person. Section 5C applies that rule to the deck and document kinds.
