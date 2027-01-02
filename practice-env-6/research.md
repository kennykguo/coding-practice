# Onsite research: the evidence supports the plan, with a few additions

Researched on 2027-01-01 for the onsite on 2027-01-07. Evidence is cited by number, like [S1]. The recruiter's description is [R]. The list of numbers is at the end.

## Summary

- No public candidate report describes this four-round onsite, or either system design topic, at the company. The recruiter's description [R] is the only direct evidence. It is also the most reliable.
- The pseudocode topic has the best public evidence. A key-value store with `begin`, `commit` and `rollback` is well supported at the company (two independent first-hand reports, both from 2025; the second is a weaker, retold one).
- The interviewers' previous company asked a version with several transactions open at once. This is weakly supported (one first-hand report, March 2026). Its follow-up questions could not be read.
- The first round you passed matches the most reported screening question of the interviewers' previous company. So the interviewers probably reuse that company's questions and style. This is an inference (reasoned, not reported by any candidate).
- That style is: a small working core first, then new requirements in parts, with "why?" on each choice.
- Job execution: the nearest report is weak. It is a design screen at the previous company that turned into a job scheduler. Data pipeline: not found as a live question anywhere.
- The interviewers' published systems line up with both design rounds almost point for point (inference). They supply concrete numbers for a strong answer.
- The practice set matches the evidence and the current plan holds. Four changes: do pseudocode 03 in a short form; add a durability follow-up (write-ahead log), which no practice round covers; drill a short list of reported follow-ups aloud; read the key of pipeline 03.
- Limit: the richest first-hand posts are behind login walls. Treat every exact question below as a subject area, not as a prediction.

## What is certain: the recruiter's description

Source: your own notes from the recruiter call [R]. Nothing public contradicts them.

**Format**
- Four 45-minute interviews, back to back, with 15-minute breaks.
- Two system design rounds on a whiteboard. One coding round in pseudocode. One technical deep dive.
- The format changed recently. Before, it was a take-home exercise: design a system and present it.

**System design 1: a data pipeline platform, oriented to ML systems**
- The pipeline serves researchers.
- Topics named: end-to-end throughput (items finished per unit of time); the limits of one external service; failure and recovery; a task that fails halfway; avoiding redone work.
- "Think data infrastructure and reinforcement-learning intuitions."

**System design 2: distributed job execution, with multithreading**
- Run long jobs (minutes to hours) reliably across many workers.
- Turn an ambiguous request into two or three key requirements.
- Topics named: the control plane (the part that decides and records what runs where), workers, transport (how messages travel between the parts), state.
- Also named: one request end to end; what happens when something dies; retries; idempotency (doing a thing twice has the same effect as doing it once); deduplication (spotting a repeat of the same request).
- Also named: client-server communication, polling (the client asks again and again for news), queues, worker assignment, horizontal scaling (adding more machines).

**Coding round (pseudocode)**
- Brush up on transactions and isolation guarantees (what one transaction may see of another that runs at the same time).
- Know what serializable means (the result equals running the transactions one at a time, in some order).
- Know how a system handles two transactions that touch the same data at the same time.
- Correctness beats efficiency. Get something working before optimizing.

**Technical deep dive**
- A project of your choice. 15 minutes of talk, about 30 minutes of questions, at most six slides.
- A topic paragraph is due 2027-01-05. Metrics, slides, a codebase and a design document are welcome.
- Your topic: a small tensor accelerator built in a hardware description language.

**What is judged**
- How you reason through complexity, and how fast you apply a nudge.
- Communication: clarifying questions, stated assumptions, reasoning aloud.

**Context**
- The team works in pods of four: one domain expert, one ML engineer, two software engineers.
- Their work: training-data filtering and ranking pipelines, evaluations and reward functions, experiment infrastructure, inference optimization.
- Your first round was a filesystem and hashing task in an existing repository.

One caution, well supported: at the company, rounds have been changed or added at short notice [S11] [S3].

## What candidates report, per round

| Label | Meaning |
|---|---|
| Well supported | Two or more independent first-hand reports |
| Weakly supported | One first-hand report, or aggregators only |
| Inference | Reasoned from [R] or the interviewers' public work |
| Not found | Searched for, no report |

"First-hand" means a candidate describing their own interview. An "aggregator" is a site that summarises other people's reports. Sites copy each other, so copies are counted once.

### Pseudocode round: transactions and isolation

- **Well supported.** The company asks for a key-value store with `set`, `get`, `begin`, `commit`, `rollback`, and then nested transactions (a transaction opened inside another).
  - One report is a phone screen [S1]. One is an onsite round [S4].
  - Both are from 2025, which is before the interviewers joined the company.
- **Weakly supported.** In that onsite round the follow-ups came in this order [S4]:
  - Durability, using a write-ahead log (a file where each change is recorded before it is applied, so the store can be rebuilt after a crash).
  - Many clients at once: snapshots or locks.
  - Spreading the store over several machines.
- This is one report retold on three pages. The detail grows with each retelling. Trust the order more than the specifics.
- **Weakly supported.** That candidate wrote the core in about 20 minutes. The rest of the round was discussion [S4].
- **Weakly supported.** The interviewers' previous company asked for an in-memory transactional key-value store (second phone screen, March 2026, real code, candidate passed) [S12]. What is visible [S13] [S14]:
  - Operations: `begin`, `get`, `set`, `commit`, `rollback`.
  - Several transactions are open at once.
  - A transaction reads committed data plus its own uncommitted writes.
  - Tags: "concurrency", "race condition".
  - The interface was graded as much as the code behind it.
  - No nesting, no `delete` and no count operation are visible.
- **Not found.** The follow-ups of that question. The full post is behind a login wall.
- **Weakly supported.** One onsite coding round at the company was pseudocode only (September 2026). The interviewer said no code would be written. The problem was about "state transitions and data-structure design". Nothing more is given [S2].
- **Well supported, as a short screen at the company.** A race on a shared bank balance, fixed with a lock [S3] [S5] [S8]. One candidate called it the hardest part.
- **Well supported at other companies.** The single-client version with nesting is a standard question [S21] [S22]. One candidate elsewhere was rejected for a commit that did not empty the whole stack of open transactions [S21].
- **Weakly supported.** Follow-ups listed at other companies [S22]. These come from question-bank cards, and the wording may be the site's own:
  - Two clients each open a transaction and write the same key. Which conflicts do you detect at commit?
  - A long-running reader needs one consistent view while writers keep committing.
  - Survive a crash without a disk sync on every `set`.
  - "Extend it to support multithreading."
  - Name the isolation level you aim for.
  - How would snapshots (a frozen view of the data, taken when the transaction starts) change the design?
- **Not found.** A live round whose stated task is one of these:
  - Serializability.
  - Deadlock (two transactions each wait for a lock the other holds).
  - Write skew (two transactions read the same data, write different keys, and together break a rule).
  - Lock ordering.
- These four rest on [R] alone. [R] is still the strongest source, so prepare them.
- **Not found.** How a pseudocode version of this question is graded.

### System design: distributed job execution

- **Not found.** Any candidate report of this topic at the company. Pages that list "a job scheduler for a GPU cluster" for the company are generated text with no candidate behind them [S10].
- **Weakly supported.** The nearest real item at the company is "design scheduled publishing of a post at a future time" (onsite, September 2026). No follow-ups were recorded. The candidate guessed that this round caused the rejection [S2].
- **Weakly supported.** At the previous company, a design screen billed as a build-and-test pipeline turned into a job scheduler (August 2026) [S14] [S18]. Its parts: trigger jobs, a task queue, hand work to workers, cope when a worker dies. No first-hand post was found.
- **Weakly supported.** A "durable scheduler for recurring jobs" at the previous company (April 2026). One question bank only [S18]. Its follow-ups are written by the site:
  - A worker completes the outside action, then crashes before it records success.
  - After an hour-long outage, recover without flooding the workers.
  - What to do about a run that was missed.
- **Well supported.** The most reported design screen at the previous company was "store and sync editor settings for users and teams" (two candidates, July and October 2026) [S15].
- **Weakly supported.** In that screen the interviewer asked many detailed follow-ups, mostly on versioning and on how a stale copy catches up [S15] [S14].
- **Well supported.** At the company, design prompts start as a small concrete service and are then pushed further. Example: a rate limiter (a component that caps requests per second), then one rule shared by several addresses, then limits by payload size [S1] [S8].
- From other companies and from recorded mocks (weakly supported as questions; the mocks [S23] are reliable for how interviewers behave):
  - Usual order of follow-ups [S23] [S24] [S25]: how a worker claims a job; a worker dies mid-job; a worker finishes but dies before reporting; a paused worker comes back; retries and the final failed state; scale; fairness between users; cancellation.
  - "A worker pauses for ten minutes and then finishes. What happens?" [S25]
  - "The queue loses all its messages. How do you recover?" [S25]
  - "One customer submits 10 million tasks at once." [S25]
  - "The same submit arrives twice. How many runs?" [S26]
  - Why candidates lost points in the mocks [S23]: job status was not stored in the database; no sizing arithmetic; too long on the table layout; no walk through failures.
- **Not found.** Threads inside a worker, or long-polling (a poll that the server holds open until there is news), as a follow-up in any report. [R] names multithreading and polling, so prepare both.

### System design: ML data pipeline

- **Not found.** A live design question on an ML data pipeline at the company, at the previous company, or in this exact form anywhere.
- **Well supported, as a take-home (November 2025 to January 2026).** One brief of the company's timed build required two rate limits: 100 requests per second for the whole service, and 10 per second per consumer [S3] [S6].
- **Weakly supported.** Another brief was "a data pipeline that scores posts with the company's own model service" [S3]. A question card from December 2025 shows the same topic as a design question, with an external model service and workers [S5].
- **Inference.** [R] says the onsite replaced a take-home "design and present" exercise. So the pipeline round is plausibly that brief in whiteboard form: many items, one rate-limited model service, workers.
- **Weakly supported**, at another AI company: a service that calls a rate-limited model service hundreds of times per request [S28]. Follow-ups, in order:
  - A rate limiter on the caller's side.
  - Backoff with jitter (wait longer after each failure, plus a random amount).
  - A place for items that never succeed.
  - Progress shown before the job ends.
  - Cost when users retry the same prompt (cache by a hash of the prompt).
- **Weakly supported**, at another AI company: an asynchronous batch inference service (submit many items, get a job number, collect results later) [S27]. Follow-ups:
  - At 100 times the load, what breaks first?
  - A worker crashes after the model call but before recording it.
  - The model version changes mid-job.
  - Cheap status checks on a 10,000-item job.
- **Weakly supported**, at another AI company: a data platform shared by teams [S26]. Bad data is found late. Detect it, set it aside, re-run the affected part.
- **Not found.** Collection of reinforcement-learning attempts as an interview question, anywhere. The only material is self-study [S30]: tag each attempt with the model version that produced it, and limit or discard stale attempts.

### Technical deep dive

- **Well supported.** The onsite now includes a prepared slide presentation on a project [S2] [S8].
- **Weakly supported.** The audience was engineers and product managers. They interrupted with questions. The slide requirements were detailed [S2].
- **Weakly supported.** Typical questions [S3]: why this architecture; which alternatives you rejected; where the bottleneck is; how you tested it; how you measured results; what you would change.
- **Weakly supported.** Follow-ups can move to fundamentals that the project touches, such as databases, operating systems and networking [S8].
- **Weakly supported.** At the previous company the final stage was a build-and-demo day [S20] [S17].
  - One full first-hand account says the interviewers pushed hard on every decision [S17].
  - Their questions: why this scope; why built this way; did it already exist; what are the trade-offs of what you added.
- **Not found.** Any public slide limit or talk length. [R] gives both.

### Format, and how answers are judged

- **Not found.** A public report of four rounds with two design rounds.
- **Weakly supported.** Reports from September to November 2026 show three onsite rounds: presentation, coding, system design [S2] [S3] [S7].
- **Weakly supported.** The timed take-home build is not reported after January 2026 [S3]. This agrees with [R].
- **Well supported.** A complete working core beats an optimal unfinished answer. Scope a vague prompt. Expect each answer to draw a harder follow-up [S1] [S3] [S17]. This agrees with [R].
- **Well supported.** At the previous company, problems start from a small skeleton of code and grow in parts [S13] [S16] [S19].
- **Weakly supported.** Interviewers at the company give little guidance, and there is no separate behavioural round [S9].
- **Weakly supported.** At the previous company, finishing every part did not guarantee a pass [S14] [S18].
- **Well supported.** Rejections usually come without a reason [S1] [S2] [S3]. So a rejection report says little about which answer was wrong.
- **Inference, a strong one.** The interviewers appear to bring their old questions with them.
  - The previous company's most reported screen is a hash tree built over a real repository (about eight first-hand posts) [S16].
  - Your first round was a filesystem and hashing task in a repository [R].
  - This raises the weight of the previous company's reports above.

## What the interviewers' own published systems suggest (inference)

Everything in this section is inference. No candidate reported these as questions. The facts come from public posts of the interviewers' previous company, one technical report, two talks and one podcast. The real prompt will probably be generic. Use the ideas in plain words, and do not depend on tool names: the company uses different tools from the previous company [S39].

### For job execution (interviewer 1: cloud agent infrastructure)

The published system runs AI agents for hours. Each agent has its own lightweight virtual machine.

- First design: a worker picked up a job and looped it to the end. The job's state lived in the worker process. About 90% of jobs succeeded [S31] [S32].
- Second design: a durable-execution engine (software that records each finished step, so a restarted worker continues from the last recorded step). Success rose above 99% [S31] [S32].
- Scale: about 50 million steps per day, in more than 7 million workflows (a workflow is one recorded job) [S31].
- Three kinds of state are kept apart: the job loop, the machine, the conversation. So a machine can be paused or replaced without killing the job [S31].
- Request path: a stateless front end (it keeps nothing in memory between requests) writes one database row, then starts the workflow. Any front-end node can serve any job [S32].
- Avoiding redone work: each step's output is stored under a hash of its content. A restarted step resumes from the last success. Expensive model output is not generated again [S32].
- Duplicates: a follow-up message either signals the running workflow or starts a new one, as one atomic operation (it happens fully or not at all). Two workflows are never created for one job [S32].
- Client updates: output goes to an append-only store (entries are only added, never changed) and is streamed. If a step is retried after partial output, the client rewinds and shows the new output [S31].
- Releases: workers needed up to 90 minutes to finish their jobs before shutdown. Jobs bounced between old and new code and failed [S32].
- The fix: move traffic only when new workers are ready, starting at 1%. Before a release, replay a sample of real job histories against the new code [S32].
- One endless workflow per agent was replaced by short workflows, one per task. Upgrades became easier [S31].

The scheduler that places the virtual machines [S33] [S37]:
- One global router sends requests to several clusters. Inside a cluster, managers place machines and reconcile state (compare what should exist with what does exist, and fix the difference).
- Each cluster places more than 500 machines per second and holds hundreds of thousands.
- Demand is bursty (it arrives in sudden large waves). A machine uses little on average but a lot at start-up. So hosts are overbooked, and the scheduler reads live CPU, memory and disk pressure.
- A machine can be snapshotted (its disk and memory are saved) and forked (copied into a second running machine). The fork goes to the same host first. If that host is full, the state is moved live to another host.
- A fresh image is built every hour. A failed build never replaces the last good one. New machines fork from a warm running one. Boot became 10 times faster.

Relevant to the pseudocode round too [S36]:
- Many agents shared files using locks. Agents held locks too long, or crashed while holding them. Twenty agents did the work of two or three.
- Optimistic concurrency (a write fails if the data changed since you read it) was more robust.

Likely follow-ups (inference):
- A worker dies 40 minutes into a 60-minute job. What is redone?
- A step had an outside effect, then crashed before recording success. How do you avoid doing it twice? No published answer exists. The standard answer is an idempotency key per step (a unique label, so a repeat is recognised), and a check before acting.
- How do you release new worker code while hour-long jobs run?
- Where does multithreading enter? Not stated publicly. Two candidates: a heartbeat thread beside the work thread (a heartbeat is a regular "still alive" message); or many scheduler threads that must not choose the same slot.

### For the data pipeline (interviewer 3: model research and reinforcement learning)

The published training system [S33]:
- Four separate services: training, environments, inference, evaluation. Each scales alone. Training kept running through full outages of the inference and environment services.
- The production run used 3 regions for GPUs and 4 for CPUs.
- Inference was run by an external provider. This is the best guess for the "one external service" in [R]. It is only a guess.
- A central reconciler tracks every sample through a fixed number of slots (places for work in progress). It balances speed against staleness (data made by an older version of the model is less useful).
- Progress is saved at three levels. This is their answer to "a task fails halfway":
  - One attempt: a memory snapshot of the environment.
  - One group of attempts: the scored group, tagged with the model version, is written to shared storage. After a restart, finished groups are loaded, not made again.
  - One training step: the model weights.
- Each prompt is trained on once only. Each prompt gets a fixed number of attempts, called a group.
- Attempts differ a lot in length. Workers sat idle until load was balanced dynamically [S32].
- Spoken numbers, approximate [S38]:
  - One attempt has about 50 turns and takes 5 to 10 minutes.
  - One training step takes 5 to 15 minutes.
  - A group is 16 or 128 attempts.
  - Inference uses about a third as many GPUs as training.
  - A weight update is about 20 times smaller than a full copy and moves in under a minute.

Lessons from training on live usage [S35]:
- The whole loop (collect, score, train, check, release) takes about five hours.
- Invalid tool calls were dropped from the data (a tool call is the model asking to run a command). The model then learned to make invalid calls on tasks it expected to fail. The fix was to keep them as negative examples.
- The general lesson: never drop failed records silently. Record why each one failed.

Interviewer 2 (training environments and automated repository setup; runs the pseudocode round) published a pipeline that turns raw repositories into runnable training environments [S34]:
- Stage 1: an agent reads the repository at a fixed version. It proposes 10 commands and the output to expect.
- Stage 2: a second agent gets 3 of the 10 and works until they run. The output is compared with the stage 1 description.
- On failure only stage 2 restarts. After five tries the repository is discarded.
- Missing outside services are replaced with fakes.
- A broken environment wastes model effort on setup, or gives a task that cannot be solved, so there is no reward (the score that training tries to raise).
- The previous model built the environments used to train the next one.

Job postings at the company for related teams name "asynchronous evaluation orchestration" and "fleet management" [S39].

Likely follow-ups (inference):
- One attempt in a group of 16 fails. Wait, retry, or drop the group? Dropping only the slow or failed ones skews the data toward easy tasks.
- How do you tell "the environment broke" from "the model did badly"?
- The model service is at its limit. How do you stay under it without starving the trainer?
- How does a researcher run a small experiment without disturbing the main run?

## How the practice set matches

High means it matches [R] directly or a well-supported report. Medium means it matches an inference or a weak report. The plan is supported, with changes marked "was: skip".

### Pseudocode

| Round | Match | Main evidence | Action |
|---|---|---|---|
| 01 single client, nested, count | High | Well supported at the company [S1] [S4] | Redo once in 20 minutes |
| 02 locks, deadlock | High | [R] names serializable; locks as one option [S22] | Do first |
| 03 check at commit | Medium to high | Conflict check at commit [S22] [S36] | Do, short form (was: skip) |
| 04 snapshots, write skew | High | Snapshots or locks [S4]; long reader [S22] | Do |
| 05 transfers with `total()` | Medium | Balance race as a screen [S3] [S8] | Keep unseen for the mock |

### Jobs

| Round | Match | Main evidence | Action |
|---|---|---|---|
| 01 long scripts on a fleet | High | Restates [R]; scheduler screen [S14] [S18] | Do first |
| 02 isolated machine per agent | Medium | Interviewer 1's scheduler [S33]; no report | Do second |
| 03 evaluation suites on GPUs | Low to medium | Job posting wording [S39]; overlaps 01 | Skip |
| 04 durable agent loop | High (inference) | Interviewer 1's own system [S31] [S32] | Keep unseen for the mock |

### Pipeline

| Round | Match | Main evidence | Action |
|---|---|---|---|
| 01 filter with a rate-limited model | High | Restates [R]; old brief [S3]; [S28] | Do first |
| 02 reinforcement-learning attempts | Medium to high | [R]; interviewer 3's system [S33] | Do second |
| 03 repositories to environments | Medium | Interviewer 2's system [S34] | Read the key (was: skip) |
| 04 nightly build, one step changed | Medium to high | [R] "avoid redone work"; [S26] | Keep unseen for the mock |

Pipeline 03 stays out of the full rounds because interviewer 2 is known to run the pseudocode round.

### Reported follow-ups that the practice set does not cover yet

Checked by searching the keys, notes and cards of this folder.

Update, same day: these follow-ups are now in the practice files. Durability and several machines are in
`notes/01-transactions.md`, section 15. The others are in a section named "More follow-ups to answer
aloud" in the keys of jobs 01, pipeline 01 and pipeline 02, and in 16 new recall cards.

Pseudocode:
- Durability: a write-ahead log, recovery after a crash, and no disk sync on every `set` [S4] [S22]. No pseudocode key covers it. Round 01 answers "memory only".
- "Which conflicts do you detect at commit?" [S22]. Only in round 03, which the plan skips.
- Several machines: split the keys across machines, then two-phase commit (a coordinator asks every machine "can you commit?", and tells them to commit only if all say yes) [S4]. Only in round 05 and the cards.
- "Explain the four transaction guarantees and the isolation levels", as a spoken question [S5]. In the notes, not in a round.

Jobs:
- Recurring jobs, and the policy for a missed run [S18]. Not covered.
- "The queue loses all its messages" [S25]. Round 01 has no queue. Have the sentence ready: the database is the source of truth, and a queue is only a hint.
- A job that crashes every worker, and the final failed state [S24] [S25]. In the notes and cards, not in a key.
- A backlog after a long outage [S18], and releasing new worker code during long jobs [S32]. Only in round 04 (unseen until the mock) and round 03 (skipped).
- Work sent to a worker that cannot run it, and the cost of fetching a large job image [S23]. Not covered.

Pipeline:
- Bad data found after the run: re-run only the affected part [S26]. Setting bad items aside is covered. The re-run is not.
- Dropping failed attempts skews the training data [S35]. Round 02 drops the whole group but does not discuss the skew.
- A cheaper, slower batch mode of the model service, and when to use it [S29]. Not covered.
- Two runs of the same pipeline at once on one saved state [S10]. Touched only in the notes. The source is an invented list, so this is low priority.

## What to change in the practice

1. Keep the plan. Do the three direct matches to [R] first: pseudocode 02, jobs 01, pipeline 01.
2. Do pseudocode 03 in a short form (30 minutes) instead of skipping it. Write only the commit step, and say exactly which conflicts it detects.
   - Why: the previous company's version has several transactions open at once [S13]. A post from that company found a check at commit more robust than locks [S36].
3. Add durability to the pseudocode practice (20 minutes, once; read `notes/01-transactions.md`, section 15, first). Write: append the change to the log, sync, then apply. On start, replay the log. Then answer "no disk sync on every `set`" (sync a batch of commits together).
4. Redo pseudocode 01 once against a 20-minute limit. In one report the core took about 20 minutes and the rest of the round was follow-ups [S4].
5. Open every pseudocode round the same way.
   - Ask: one client or many; nesting or not; must data survive a restart; what may a reader see.
   - State the interface and the visibility rule before any code.
   - Write the one-global-lock version first, because [R] puts correctness before efficiency.
6. Drill the uncovered follow-ups listed above, aloud, two minutes each. Start with the three from the previous company's scheduler question.
7. In every design round, write three sizing numbers in the first ten minutes, and walk one job through three failures. Both were named as weaknesses in recorded mock feedback [S23].
8. Learn about ten facts from the interviewers' systems, in your own words. Best value: 90% to 99% by moving state out of the worker; progress saved at three levels; five tries then discard; never drop failed records silently.
9. Read the key of pipeline 03 (20 minutes, no full round). Keep jobs 03 skipped.
10. Deep dive: expect interruptions during the talk, not only after it.
    - Prepare one answer each for: why this design, what you rejected, where the bottleneck is, how you tested, how you measured, what you would change.
    - Explain hardware terms for a software and ML audience.
    - Tie the project to inference optimization, which is part of the team's work [R].
11. Keep the full mock on 2027-01-05 with jobs 04, pipeline 04 and pseudocode 05. Jobs 04 is the practice round closest to interviewer 1's published system. If the mock slips, do jobs 04 alone.

## What is not known

- The exact prompt of any of the four rounds. No public report matches this format.
- The follow-ups of the previous company's transactional store question. This is the single most useful missing fact.
- What the September 2026 pseudocode problem was.
- Whether the pseudocode round starts from the nested single-client version or from the many-transactions version.
- Which interviewer runs which design round. Only interviewer 2 and the pseudocode round are known.
- Which "external service" the recruiter meant, and where "multithreading" enters the job round.
- How pseudocode is graded, and whether interviewers give hints when you are stuck.
- The pass bar for a new graduate. No report states one.
- Anything public about the team. Its name appears in no posting or report that could be read.

What could not be read, and what that means:
- Thread bodies on the main candidate forum need a login. Only titles, tags and previews were read. These are the richest first-hand source. So follow-up lists are weak, and "not found" does not mean "not asked".
- Two large review and discussion sites refused automated reading. A third discussion site could not be searched at all.
- Several question-bank bodies are paywalled. Their follow-ups and rubrics are often written by the site, not by a candidate.
- Three preparation sites refused repeated requests. One was read through a copy.
- Official job postings were gone. Only mirrors were read.
- Every page was read through a tool that returns a digest. All wording here is paraphrase. Numbers from the technical report were read twice and agreed.
- Some sources disagree. The 2025 onsite report [S4] is tagged "fail" on the forum and "offer" in a later retelling. The workflow count in [S31] is "per day" in the talk summary but not in the post.

## Sources

The key with titles and links is kept outside this repository.

- [R] recruiter's description, your call notes, recent, highest reliability
- [S1] first-hand report on an interview-preparation site, interview November 2025, medium to high
- [S2] first-hand onsite report, lightly edited by its host, interview September 2026, medium to high
- [S3] aggregated guide built on 39 dated reports, December 2026, medium: the reports are not visible
- [S4] one first-hand onsite report retold on three pages, interview mid 2025, low to medium: detail grows, outcome differs
- [S5] question-bank cards for the company, May 2025 to November 2026, low to medium: follow-ups are site-written
- [S6] three first-hand new-graduate reports, reposted, January to July 2026, medium
- [S7] thread titles and one-line summaries on a candidate forum, 2025 to December 2026, medium: bodies not readable
- [S8] further first-hand reports on the host of [S2], September 2025 to November 2026, medium: some locked
- [S9] aggregated guides on an interview-preparation site, late 2026, medium
- [S10] generated or invented preparation pages for both companies, 2025 to 2026, low: no candidate behind them
- [S11] first-hand process posts on a second candidate forum, 2025 to February 2026, high for process only
- [S12] first-hand post on a candidate forum, March 2026, medium: only the preview was readable
- [S13] question bank written by a candidate forum from its own threads, updated December 2026, medium: statements cut off
- [S14] aggregated guide claiming 41 reports, December 2026, medium: probably overlaps [S12], [S15], [S16]
- [S15] two first-hand posts on a candidate forum, July and October 2026, medium: previews only
- [S16] about eight first-hand posts on a candidate forum, 2025 to September 2026, medium to high together: previews only
- [S17] first-hand new-graduate report with full text, posted about April 2026, medium to high
- [S18] question-bank pages and a site guide, April to November 2026, low to medium: follow-ups are site-written
- [S19] first-hand post on a candidate forum plus one unread post, January to March 2026, medium
- [S20] the previous company's head, on the record in the press, June 2025, high
- [S21] compiled first-hand screen reports at another company and one forum thread, 2023 to 2024, medium
- [S22] question-bank cards at four other companies, February to October 2026, low: wording may be the site's
- [S23] two recorded mock interviews with interviewer feedback, undated, high for interviewer behaviour: mocks, not real interviews
- [S24] teaching material by former interviewers, 2025 to 2026, medium
- [S25] aggregated listing confirmed by 17 users, July 2026, low to medium
- [S26] editorial lists of design topics at other AI companies, October to December 2026, low to medium
- [S27] question-bank card at another AI company, September 2025, low
- [S28] first-person anonymous report at another AI company, February 2026, low to medium
- [S29] practitioner blog on batch model pipelines, April 2026, medium: practice, not interview evidence
- [S30] self-study prompts on reinforcement-learning infrastructure, July 2026, low: not interview evidence
- [S31] engineering post from the interviewers' previous company on long-running agents, June 2026, high
- [S32] two conference talks read through third-party summaries, 2025 and May 2026, medium
- [S33] technical report from the interviewers' previous company, March 2026, high: read twice
- [S34] engineering post on automated repository setup, May 2026, high
- [S35] engineering post on training from live usage, March 2026, high
- [S36] engineering post on many agents sharing one project, January 2026, high
- [S37] engineering posts on agent environments and builds, February to August 2026, high
- [S38] podcast with two engineers of the previous company, date uncertain, medium: spoken approximations
- [S39] mirrors of three job postings, 2026, medium: mirrors, not the official pages
