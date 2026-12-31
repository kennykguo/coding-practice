# Key: Environment builder

Diagram: [diagram.excalidraw](diagram.excalidraw). Open it after your attempt and compare it with your own drawing.

## Clarify
- scale, how many, volume | 300,000 checkouts. We hope for at least 100,000 good environments.
- agent, model, setup, how long | A setup agent takes 10 to 40 minutes in a sandbox and many model calls. It often fails the first time.
- limit, quota, inference, capacity, external | The model that drives the agent is shared with production. You get 300 requests per second, not more.
- good, working, verify, correct, done | That is the hard part. Tell me how you would decide that an environment works.
- deadline, how fast, when | Training starts in two weeks.
- output, artifact, result, snapshot | A snapshot image of the sandbox that training can start in seconds, plus the commands that work in it.
- network, internet, depend, download | Setup needs the network to download packages. Registries rate-limit us and are sometimes down.
- secret, credential, service, database | Many repositories need services or secrets we do not have. Mocks are acceptable.
- cost, budget | Every agent attempt costs real money. Do not repeat attempts that already succeeded.
- quality, bad, broken, harm | A broken environment in training is worse than a missing one.

## Requirements
1. A clear, automatic test of "this environment works", made before setup starts.
2. Bounded effort per repository: retry a few times, then discard. Yield is the main metric.
3. Resume without repeating successful (expensive) agent work. Stay inside the shared inference quota.

## Estimates
- One attempt ≈ 25 min and ~100 model calls → 0.07 calls/s per running attempt.
- 300 requests/s ÷ 0.07 ≈ 4,500 attempts in flight.
- Attempts needed: 300,000 × ~2.5 average tries = 750,000 attempts × 25 min ÷ 4,500 ≈ 4,200 min ≈ **3 days**.
- Fits in two weeks with room. If the quota were 30/s it would be 29 days: then filter repositories first.

## Design
```
checkouts ─▶ pre-filter ─▶ GOAL SETTING ─▶ SETUP (≤5 tries) ─▶ VERIFY ─▶ snapshot + record ─▶ CATALOG
            (language,     agent proposes    agent installs     clean      │
             size, license) 10 commands +    until 3 chosen     restore,   └─ fail → back to SETUP, or DISCARD
                            expected output  commands run       rerun cmds
   per-repository state row: stage, tries, artifacts          shared INFERENCE LIMITER, PACKAGE CACHE/PROXY
```
- **Goal setting first**: an agent reads the repository and proposes 10 commands that should run in a
  correct setup, with a description of the expected output. This fixes the pass rule before setup.
- **Setup**: a second agent gets 3 of the 10 as targets and works until they run.
- **Verify**: restore the snapshot on a clean machine, run the 3 commands, compare with the description.
  Run twice to catch flaky results. The 7 other commands are a held-out check.
- Fail → setup again with the failure as a hint. After **5** tries → DISCARD with a reason.
- State per repository is a small state machine in a database. Each stage writes its artifact (the
  command list, the snapshot) before it marks the stage done.
- Package proxy with a cache: fewer registry calls, and builds can be repeated when a registry is down.

## One request end to end
1. Repository R passes the pre-filter. Row: `GOALS_PENDING`.
2. Goal agent runs in a sandbox, writes `goals/R.json` (10 commands, descriptions). Row: `SETUP_PENDING, tries=0`.
3. Setup agent runs, installs things, mocks a database, the 3 commands pass. Snapshot `snap/R/try-1`.
4. Verifier restores the snapshot on another host, runs the commands twice, checks the output.
5. Pass → catalog entry: snapshot id, working commands, lineage (agent version, base image). Row: `READY`.

## Failure drill
- Setup worker dies at minute 30 → lease expires, the try is repeated. To lose less: snapshot the sandbox
  every few minutes and let the next try start from it (same try number).
- Verify fails → the try count goes up, setup runs again with the verifier's output as input.
- The agent "passes" by changing the tests or replacing the command with `echo ok` → verify compares the
  output with the description from stage 1, and the held-out commands are also run.
- Package registry down → transient, does not use a try. Pause the stage with a circuit breaker.
- Inference quota reached → the limiter queues the agents. Fewer attempts in flight, none fail.
- Pipeline restart → rows say where each repository is. READY and DISCARDED are final. Nothing final is redone.
- A new, better agent version → run it only on DISCARDED repositories. READY ones stay (their key
  includes the agent version that made them, but a pass is a pass).
- Yield is 12% and not 35% → look at discard reasons by category. The top reasons tell you what to fix:
  missing services (add mocks), unsupported languages (drop in the pre-filter).

## Curveballs
- [13] How do you know an environment works? The agent says it does.
- [19] The agent made the tests pass by deleting them.
- [24] Do the arithmetic: can this finish in two weeks?
- [29] Setup died at minute 30 of 40. What is redone?
- [34] Half of the output is discarded. Is the pipeline bad?
- [39] Production traffic doubles and your inference quota is cut in half tomorrow.

## Rubric
- Stated 2 or 3 key requirements early
- Defined the pass rule before the setup stage, not after
- Verification on a clean restore, apart from the agent that did the work
- Bounded retries, then discard with a reason
- Named yield as the main metric and used discard reasons to improve it
- Estimated attempts in flight from the inference quota, and total days
- Per-repository state machine with final states
- Artifact written before the stage is marked done
- Transient failures do not use up tries
- Shared limiter for the inference quota
- Guard against a cheating agent (held-out commands, output check)
- Cheap pre-filter before the expensive stages
- Asked before assuming, and took the nudges
