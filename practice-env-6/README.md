# practice-env-6 · Whiteboard and pseudocode practice

A practice environment for an onsite of four 45-minute rounds with 15-minute breaks. No running code in
any round.

| Round | What it is | Practice here |
|---|---|---|
| System design A | Distributed job execution: long jobs (minutes to hours) on many workers | `rounds/jobs/` |
| System design B | ML data pipeline platform for researchers | `rounds/pipeline/` |
| Pseudocode | Transactions and isolation, on a whiteboard | `rounds/pseudocode/` |
| Deep dive | 15-minute talk on one project (6 slides at most), 30 minutes of questions | `rounds/deep-dive/` |

You practise with paper or a whiteboard, aloud, against a clock that interrupts you. Nothing is typed
except clarifying questions.

## How a round works

```
python3 mock.py list           # rounds, with [x] for those in your log
python3 mock.py jobs/01        # one round
```

1. The prompt is short and vague on purpose. The requirements are **withheld**: type a question (for
   example `how many jobs per day?`) and you get the interviewer's answer, if there is one. If you do not
   ask, you do not get it.
2. The clock announces the phases and throws curveballs at fixed minutes.
3. At 45 minutes you score yourself against the rubric. The score goes to `log.md`.
4. Then read `key.md` for that round and **redraw the parts you missed, from memory**.

Do not open a `key.md` before you have done the round. `t` shows the time, `done` ends early.

A `key.md` is the answer key of its round. It is a model answer written in the order of the 45 minutes:
it starts from the simplest thing that could work and adds one part for each problem, so every decision
comes after the reason for it. It ends with a model answer to each curveball.

A written attempt is kept in the round folder as `attempts/attempt-N.md`, exactly as it was written, and
the corrected version as `solution.md`.

Every round folder also has a `diagram.excalidraw`: the reference drawing for that round, with its
numbers on it. Open it in a whiteboard editor that reads this format, after your attempt, and compare it
with your own board. The symbols are few on purpose, so use the same ones on a real board:

| Symbol | Meaning |
|---|---|
| Plain box | A service or a process |
| Yellow box | Durable state: a database, an object store, a log |
| Dashed box | Outside the system: a client, an external API |
| Solid arrow | A request or a flow of data. The numbered ones are one request end to end, in order |
| Dashed arrow | Background work: heartbeats, reconciling, admission |
| Blue text | A number |

The pseudocode diagrams are timelines: one line per transaction, one dot per operation, red where a
transaction is blocked or the result is wrong.

Three other modes:

```
python3 mock.py drill transactions       # recall cards: answer aloud, then check
python3 mock.py deep-dive                # 15-minute talk, then a question every 2 minutes
python3 mock.py onsite jobs/04 deep-dive pseudocode/05 pipeline/04    # four rounds, 15-minute breaks
```

For rounds with a live interviewer that reacts to you, see [interviewer.md](interviewer.md).

## Rules that make the practice count

- **Stand up, draw by hand, talk the whole time.** Silent reading of a design is not practice for this.
- **Record the audio** of timed rounds on your phone. Listen to five minutes of it afterwards. You will
  hear the vague sentences.
- **Reduce the ask to 2 or 3 key requirements** and say them aloud before you draw anything.
- **Trace one request end to end** in every design round. In every pseudocode round, trace two overlapping
  transactions line by line.
- **Simplest correct version first.** One lock. One database. Then improve.
- **Take the nudge.** When a curveball arrives, stop, repeat it in your own words, and change the design
  on the board. Do not defend.
- **End by naming the weakest part of your own design.**

## What the research says

Sources: the recruiter's description of each round, public engineering write-ups and one technical report
from the area the interviewers work in, and candidate reports. Links are not kept in this repository.

- **Job execution.** The interviewers' area runs coding agents for hours on isolated machines. One public
  write-up tells how a first design (workers pick up a task and loop it to the end) reached about 90%
  reliability, and how moving the loop to a durable execution engine fixed it. They keep three kinds of
  state apart: the loop, the machine, and the conversation stream. Rounds `jobs/02` and `jobs/04` are
  built from this. `jobs/01` is the general form, `jobs/03` the form closest to the team's own work.
- **Data pipeline.** The technical report describes RL training as four separate services (training,
  environments, inference, evaluation), a central component that owns the state of every sample,
  checkpoints at three levels, and a sandbox platform that schedules more than 500 small VMs per second.
  A second write-up describes a pipeline that turns raw repositories into verified environments with a
  bounded number of tries. Rounds `pipeline/02` and `pipeline/03` are built from these. `pipeline/01` is
  the form the recruiter described most directly (one external service with limits, do not redo work).
- **Pseudocode.** Candidate reports for the same interviewers' earlier loop give an in-memory key-value
  store with transactions, with a follow-up on concurrent requests. The recruiter's hints (isolation,
  what serializable means, two transactions on the same data, correct before fast) point at the same
  ladder: one lock → per-key locks → optimistic validation → snapshots. Rounds 01 to 04 are that ladder.
- **What is judged.** By the recruiter's account: how you reason through complexity, whether you ask
  clarifying questions and state assumptions, whether you apply a nudge quickly, and whether something
  correct exists before you optimize. The rubric of every round has these as items.
- **What nobody could confirm.** The exact questions, and whether a design round asks for pseudocode of
  one component. Be ready to write a claim, a heartbeat handler or a token bucket in ten lines.

One idea runs through all three technical rounds: **staying correct when operations overlap, fail, or are
repeated.** A conditional write on a job row is an optimistic transaction. A fencing token is a version
check. An idempotency key is how a repeated write becomes harmless. Learn transactions first.

## Schedule

About 5 hours a day. Three rounds are kept **unseen** for the full mock: `jobs/04`, `pipeline/04`,
`pseudocode/05`.

| Day | Focus | Do |
|---|---|---|
| **Thu Dec 31** | Transactions: the ideas | Read `notes/01-transactions.md` top to bottom, then redraw the tables of its section 12 from memory. `pseudocode/01` (untimed, then read the key). `pseudocode/02` timed. `drill transactions`. **Start the simulations** for the deep-dive numbers (30 minutes, let them run). |
| **Fri Jan 1** | Transactions under time, then job execution | Morning: `pseudocode/04` timed. Redo `02` from a blank page in 25 minutes. Read `notes/04-numbers.md` and do the three examples yourself. Afternoon: read `notes/02-job-execution.md` top to bottom, then draw the three things in its section 17 from memory (the picture, the state diagram, the "what dies" table). `jobs/01` untimed with the key next to you. |
| **Sat Jan 2** | Job execution: under time | `jobs/01` and `jobs/02` timed. One round with the AI interviewer (`jobs/01` again, it will go differently). `drill jobs`. Write the deep-dive paragraph (first draft). |
| **Sun Jan 3** | Pipeline | Read `notes/03-data-pipeline.md` top to bottom, then redraw the four things in its section 14. `pipeline/01` untimed with the key, then timed. `pipeline/02` timed. `drill pipeline`. |
| **Mon Jan 4** | AI interviewer, slides | One round with the AI interviewer (`pipeline/01`). Build the six slides with real numbers. `mock.py deep-dive` once. Finish the paragraph. |
| **Tue Jan 5** | Full mock | Morning: **send the paragraph**. Then `onsite jobs/04 deep-dive pseudocode/05 pipeline/04`, no pauses except the breaks. Afternoon: read the four keys, redo the worst round. Evening: `drill` all topics. |
| **Wed Jan 6** | Travel | No new material. `drill` on the plane (or the cards as files). Present the talk aloud twice. Reread the "Sentences to have ready" lists at the end of notes 01, 02 and 03, and redraw the two design pictures (`notes/02` section 10, `notes/03` section 7). Sleep. |

The plan began a day late, so three rounds are now extras, for spare time only: `jobs/03`, `pipeline/03`,
`pseudocode/03`. If another day is lost, read the keys of that day's rounds instead of doing them. Do not
drop the full mock or the rounds with the AI interviewer.

Time by round over the week: job execution about 30%, pipeline 30%, transactions 25%, deep dive 15%.

## The 45 minutes of a design round

| Minutes | Do |
|---|---|
| 0–5 | Ask. Then say the 2 or 3 key requirements and what is out of scope. |
| 5–10 | Two or three numbers with the method. The API in three or four calls. |
| 10–20 | Boxes and arrows. Then one request from start to end, with the data that is written at each step. |
| 20–35 | Failures. Kill each box. Retries, duplicates, work that stopped halfway. |
| 35–42 | What breaks first at 10×. Trade-offs you made. |
| 42–45 | Summary in four sentences. The weakest part, and what you would do about it. |

## The 45 minutes of the pseudocode round

| Minutes | Do |
|---|---|
| 0–5 | Ask about the interface and the guarantee. Write two example runs. |
| 5–20 | The simplest correct version. Say why it is correct. |
| 20–28 | Two overlapping transactions, traced by hand. Find what breaks, or show that nothing does. |
| 28–40 | More concurrency, one step at a time, correct at each step. |
| 40–45 | What you would test. What is still weak. |

## Contents

| Path | What |
|---|---|
| [research.md](research.md) | What is known about the real questions, how reliable each piece of evidence is, and what to change in the practice |
| [notes/01-transactions.md](notes/01-transactions.md) | Built up from one lost update: what serializable means, how to check a trace, the anomalies, four ways to build it, deadlock, isolation levels |
| [notes/02-job-execution.md](notes/02-job-execution.md) | Built up one failure at a time: claim, lease and heartbeat, fencing, running twice, pull or push, queues, retries, worker threads, what dies |
| [notes/03-data-pipeline.md](notes/03-data-pipeline.md) | One example pipeline from a naive loop to a full design: shards, three layers of "do not redo", rate limits, half-way failures, reinforcement learning pipelines |
| [notes/04-numbers.md](notes/04-numbers.md) | Numbers to know, three formulas with their reasons, and three worked estimates |
| `rounds/jobs/01`–`04` | Long job runner · Sandbox fleet · Evaluation runs · Agent loop (unseen) |
| `rounds/pipeline/01`–`04` | Score and filter · Rollout collection · Environment builder · Dataset versions (unseen) |
| `rounds/pseudocode/01`–`05` | KV transactions · Two clients · No waiting · Readers never wait · Transfers (unseen) |
| `rounds/*/*/diagram.excalidraw` | Reference drawing for each of the 13 rounds, next to its key |
| [rounds/deep-dive/questions.md](rounds/deep-dive/questions.md) | Slide outline, numbers to collect, question bank |
| `cards/` | 79 recall cards in three topics |
| [interviewer.md](interviewer.md) | Prompt for a mock with an AI interviewer |
| `mock.py` | Clock, withheld requirements, curveballs, self-score, drill |
