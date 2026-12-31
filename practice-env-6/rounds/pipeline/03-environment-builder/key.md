# Key: Environment builder

Diagram: [diagram.excalidraw](diagram.excalidraw). Open it after your attempt and compare it with your own drawing.

This key is a model answer, written in the order of the 45 minutes. Every design decision comes after the
problem that forces it, so you can follow the reasoning without knowing the answer in advance.
`notes/03-data-pipeline.md`, section 13, describes a published pipeline of the same shape.

## Clarify

The mock tool reads this list, so its format is fixed. Each line is: words that may appear in your
question | what the interviewer answers.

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

## The words of the prompt

- A **repository** is the source code of a project. A **checkout** is a copy of its files. "Raw" means
  that nothing has been installed and nothing has been built.
- An **environment** is a machine on which that project really works: the right compilers and libraries
  are installed, the build succeeds, and the tests can be run.
- An **AI agent** is a model that works in a loop. It is asked what to do next, and it answers with a
  command. The command is run, and the model sees the output. This repeats until the model says that it
  is finished. Every time the model is asked is one **model call**.
- A **sandbox** is a small isolated machine. The agent works inside it, so nothing that it does can harm
  anything else.
- A **snapshot** is a saved copy of a sandbox. An identical sandbox can be started from it in seconds.

## Step 1 (minutes 0 to 5): from the answers to the requirements

The prompt says that a few hundred thousand raw checkouts must become environments that training can
use, and that an agent can try to do the setup. It does not say what "works" means, how much the agent
may be used, or how much time there is. So the first task is to ask.

Every answer in the list above changes the design. This table shows how:

| What you learn | What the design therefore needs |
|---|---|
| 300,000 checkouts, and the hope is at least 100,000 good environments | A measure of how many inputs become good outputs. Two thirds of the inputs may fail, and that is accepted |
| One setup attempt takes 10 to 40 minutes and many model calls, and it often fails the first time | Several tries per repository, and thousands of attempts running at the same time |
| The model is shared with production: 300 requests per second, not more | One place that counts every model call of the pipeline |
| "Tell me how you would decide that an environment works" | A rule for "works" that a program can check, and that the agent cannot bend |
| Training starts in two weeks | A calculation of whether the pipeline can finish in time |
| The output is a snapshot that training can start in seconds, plus the commands that work in it | A list of finished environments that training can read |
| Setup downloads packages. The servers that offer them limit us and are sometimes down. Such a server is called a **package registry** | Our own copy of downloaded packages, and no blame on a repository when a registry fails |
| Many repositories need services or secrets that we do not have. Mocks are acceptable. A **mock** is a simple stand-in for a real service, for example an empty local database | The agent may put stand-ins in place. Some repositories cannot be set up at all |
| Every attempt costs money, and attempts that succeeded must not be repeated | The result of every stage is saved, so that a restart continues where it stopped |
| A broken environment in training is worse than a missing one | When in doubt, throw the environment away |

Now reduce the table to three requirements and say them aloud:

1. There is a clear, automatic test of "this environment works", and it is fixed before the setup starts.
2. The effort per repository is limited: try a few times, then discard. The main measure of the pipeline
   is its **yield**, which is the share of the inputs that become usable outputs.
3. After a crash the pipeline continues without repeating agent work that succeeded, and it stays inside
   the shared inference quota. ("Inference" is the usual word for running a model, and a **quota** is the
   amount of use that is allowed.)

Then say what you leave out: making the agent itself better, building the sandbox platform, and
repositories that can only work with real secrets. These are called **non-goals**. Saying them takes ten
seconds, and it shows that you chose the scope on purpose.

## Step 2 (minutes 5 to 10): does it fit in two weeks?

**Why calculate anything?** The deadline is two weeks, and the model quota is fixed. The calculation shows
whether the plan is possible at all, and which part limits it. The method is in `notes/04-numbers.md`,
section 3.

**How often does one running attempt call the model?** Take 25 minutes as the usual length of an attempt,
the middle of 10 to 40, and assume about 100 model calls per attempt. 25 minutes are 1,500 seconds. 1,500
÷ 100 = one call every 15 seconds. That is about 0.07 calls per second for each running attempt.

**How many attempts can run at the same time?** The quota is 300 calls per second, and each attempt uses
one call per 15 seconds. 300 × 15 = 4,500 attempts at once.

**How many attempts are needed in total?** Setup often fails the first time, so assume 2.5 tries per
repository on average. 300,000 repositories × 2.5 = 750,000 attempts.

**How long does that take?** 750,000 attempts × 25 minutes = 18,750,000 minutes of attempts. With 4,500
running at once: 18,750,000 ÷ 4,500 ≈ 4,200 minutes. That is 70 hours, about **3 days**.

**What the numbers tell you.**

- The plan fits in two weeks, with room to run parts of it again.
- The model quota is what limits the speed. The number of sandboxes is not.
- If the quota were 30 calls per second, everything would take ten times as long: 29 days. Then the only
  way out would be to send fewer repositories into the expensive stages. So a cheap filter at the front
  is worth having, and at the full quota it still saves money.

## Step 3 (minutes 10 to 20): the design, one problem at a time

Start from the simplest thing that could work. For each checkout, start a sandbox and tell the agent:
"set this repository up so that the build and the tests work". When the agent says that it is done, save
a snapshot and give it to training. Now go through what breaks. Each time, add one part.

**3.1 The agent's "done" cannot be trusted, and "works" is not defined.** An agent that is told to make
something work tends to report success. Perhaps the build worked and the tests did not. Perhaps it
changed the tests. And a broken environment in training is worse than a missing one. So "works" has to be
a rule that a program can check.

The rule must also be fixed before the setup starts. Suppose it were written afterwards, by the agent
that did the work. Then it would describe whatever that agent managed to do. So the pipeline begins with
a stage called **goal setting**. A separate agent run reads the repository: the documentation, the build
files, the test configuration. It proposes 10 commands that should run in a correct setup, for example
the build command and the test command. For each command it writes a description of the output to
expect, for example "runs about 240 tests and reports that all of them pass". This list is saved. It is
the rule for passing.

**3.2 The setup itself.** A second agent run does the setup. It gets 3 of the 10 commands as its targets.
It installs packages, writes configuration and starts mocks, until those 3 commands run. It gets only 3
because the other 7 are kept back for a check that the agent cannot prepare for. That check is in 3.3.

**3.3 Somebody other than the setup agent must check the result.** This is the **verifier**. It is an
ordinary program, not an agent. It takes the snapshot of the sandbox, runs the 3 commands, and compares
their output with the descriptions from goal setting. Three details matter, and each has a reason:

- **It restores the snapshot on a different, clean machine.** Some things only worked because of what was
  left over in the agent's session, for example a program that the agent started by hand. They do not
  survive a restore. Training will start from the snapshot, so the verifier tests exactly what training
  will get.
- **It runs the commands twice.** A command that passes only some of the time would give training random
  results. Both runs must pass.
- **It also runs the 7 other commands.** The setup agent never saw them. If the setup is real, most of
  them work as well. If the agent took a shortcut for its 3 targets, they fail. Commands that are kept
  back like this are called **held-out**. How many of the 7 must pass is a setting to tune, because the
  goal-setting agent also makes mistakes.

**3.4 Setup often fails the first time, and some repositories can never be set up.** When the
verification fails, setup runs again, and it gets the output of the verifier as a hint, so that the next
try does not repeat the same mistake. The number of tries is counted per repository. After **5** tries
the repository is discarded, and the reason is stored.

Why a limit: every try costs about 25 minutes and about 100 model calls, and a repository that needs a
secret we do not have will fail forever. Why discarding is acceptable: the target is 100,000 good
environments out of 300,000 checkouts, a yield of one third, and a broken environment is worse than a
missing one.

**3.5 Do not spend expensive stages on repositories without a chance.** Before any agent runs, a cheap
**pre-filter** removes repositories by simple rules. Is the programming language one that we support? Is
the repository far too large or almost empty? Does the license allow the use? This costs no model calls.

**3.6 A crash must not repeat expensive work that is finished.** So the progress of every repository is
written down. A database holds one row per repository. The row says which stage the repository is in, how
many tries it has used, and where its saved results are. The row moves through a fixed set of states:

```
GOALS_PENDING ─▶ SETUP_PENDING ─▶ VERIFY_PENDING ─▶ READY
                      ▲                 │
                      └── failed ───────┘        after 5 tries: DISCARDED
```

A fixed set of states with fixed moves between them is called a **state machine**. READY and DISCARDED
are final states: nothing more happens to such a repository. After a restart, the rows say where every
repository is, and work continues from there.

One rule about the order of writes. The result that a stage saves is called its **artifact**: the list of
commands, or the snapshot. A stage first saves its artifact and only then changes the state in the row.
Suppose it did this the other way round, and the crash came between the two writes. Then the row would
say "done" and point at nothing. In the chosen order, a crash between the two writes leaves an artifact
that no row points at. That is harmless: the stage simply runs again.

A worker takes a repository by marking its row with a single write that only one worker can win. The mark
runs out unless the worker keeps reporting that it is alive. `notes/02-job-execution.md`, sections 4 and
5, explains this in full.

**3.7 All agents share 300 model calls per second with production.** A single agent cannot know what the
others send. So every model call first asks one shared service for permission. This service is the
**rate limiter**. It gives out permissions at 300 per second. When they are used up, a call waits. So
when the quota is reached, the agents get slower, and none of them fails.

**3.8 The package registries limit us and are sometimes down.** Thousands of sandboxes download the same
popular packages again and again. So a server of our own stands between the sandboxes and the registries.
It is called a **package proxy**. The first time a package is asked for, the proxy fetches it from the
registry and keeps a copy. Every later request is answered from the copy. This gives two things: far
fewer calls to the registries, and builds that still work when a registry is down, as long as the package
is in the copy.

When a registry does fail, that is not the repository's fault. A failure that goes away by itself is
called **transient**. A transient failure does not use up one of the 5 tries. If many of them come in a
row, the setup stage stops starting new attempts, and tests now and then whether the registry is back.
This is called a **circuit breaker**.

**3.9 Training has to find the environments.** Every environment that passed gets an entry in a
**catalog**. The entry holds the id of the snapshot, the commands that work in it with their expected
output, and a record of how it was made: the version of the agent and the **base image**, which is the
state of the sandbox before the setup began. Such a record is called **lineage**. Training picks an entry
and starts a sandbox from its snapshot in seconds.

**The picture.** These are the parts from above.

```
checkouts ─▶ PRE-FILTER ─▶ GOAL SETTING ──────▶ SETUP ─────▶ VERIFY ──────────▶ CATALOG
             (language,    (an agent proposes   (an agent,   (clean restore,    (snapshot,
              size,         10 commands and the  at most      commands twice,    commands,
              license)      expected output)     5 tries)     7 held-out)        lineage)
                                                  ▲            │
                                                  └────────────┘  failed: back to SETUP with a hint,
                                                                  or DISCARD after 5 tries

STATE TABLE: one row per repository (state, tries, saved results)
SHARED: INFERENCE LIMITER (300 calls per second) and PACKAGE PROXY with a cache
```

**The calls of the pipeline.** There are three.

| Call | Why it exists |
|---|---|
| `start(checkouts, config)` | Starts the pipeline. The config names the agent version, the base image and the maximum number of tries |
| `status()` | The number of repositories in each state, the yield so far, and the reasons for discarding, counted by kind |
| `catalog.list()` and `catalog.get(environment)` | Training finds the finished environments: the snapshot and the commands |

**What is stored.** Each record was introduced by one of the problems above.

| Record | Fields | Purpose |
|---|---|---|
| Repository row | repository, state, tries, path of the command list, path of the newest snapshot, hint from the last failed verification, reason for discarding, owner | Where every repository is, and what the next try should know (3.4, 3.6) |
| Command list | 10 commands, each with a description of the expected output, and which 3 are the targets | The rule for passing, fixed before the setup (3.1) |
| Catalog entry | environment, repository, snapshot id, working commands, agent version, base image | What training reads (3.9) |

## One request end to end

Trace one repository through every part. Interviewers ask for this, and it is the fastest way to find a
hole in your own design.

1. **Filter.** Repository R passes the pre-filter. Its row is created with the state GOALS_PENDING.
2. **Goal setting.** The goal agent runs in a sandbox and writes `goals/R.json`: 10 commands with their
   descriptions. After the file is saved, the row becomes SETUP_PENDING with `tries = 0`.
3. **Setup.** The setup agent runs. It installs packages and starts a mock database, and the 3 target
   commands pass. The sandbox is saved as the snapshot `snap/R/try-1`. Then the row becomes
   VERIFY_PENDING with `tries = 1`.
4. **Verify.** The verifier restores the snapshot on another machine, runs the commands twice, and
   compares the output with the descriptions. It also runs the held-out commands.
5. **Publish.** The verification passes. A catalog entry is written: the snapshot id, the working
   commands, and the lineage (agent version and base image). Then the row becomes READY.

## Failure drill

Go through the parts one by one and let each of them fail. For each failure say three things: what is
observed, what the system does, and why the result is still correct.

**The setup worker dies at minute 30.** Its mark on the row runs out, and another worker takes the
repository. The try is made again with the same try number, because a dead worker is not the repository's
fault. Without further help, 30 minutes of agent work are lost. To lose less, the sandbox is saved as a
snapshot every few minutes, together with the agent's steps so far, and the next worker continues from
the last of these snapshots.

**The verification fails.** The try count goes up by one. Setup runs again and gets the output of the
verifier as its hint. After 5 tries the repository is DISCARDED with the reason.

**The agent "passes" by changing the tests, or by replacing a command with `echo ok`.** The verifier
compares the output with the description from goal setting. A description says, for example, that about
240 tests run and pass. The output "ok" does not match it. The held-out commands are run as well, and a
setup that was faked for 3 commands does not make the other 7 work.

**A package registry is down.** Packages that are in the proxy's copy still install. For the others, the
failure is transient: it does not use up a try, and the circuit breaker pauses the setup stage until the
registry is back.

**The inference quota is reached.** The limiter makes the model calls wait. The agents become slower, so
fewer attempts finish per hour. No attempt fails because of it.

**The whole pipeline is restarted.** The rows say where every repository is. READY and DISCARDED are
final, so nothing that is finished is done again. For the other repositories, the saved artifacts are
used: a repository with a saved command list does not go through goal setting again.

**A new and better version of the agent arrives.** Run it only on the DISCARDED repositories. The READY
ones stay as they are. Their catalog entries name the older agent version, but an environment that passed
the verification works, whichever agent made it.

**The yield is 12% and not 35%.** Look at the stored reasons for discarding and count them by kind. The
most common reasons say what to fix. If it is missing services, give the agent more mocks. If it is
languages that the setup cannot handle, remove them in the pre-filter and save their cost.

## Curveballs

The mock tool asks these during the round. The number in brackets is the minute. Model answers follow in
the next section.

- [13] How do you know an environment works? The agent says it does.
- [19] The agent made the tests pass by deleting them.
- [24] Do the arithmetic: can this finish in two weeks?
- [29] Setup died at minute 30 of 40. What is redone?
- [34] Half of the output is discarded. Is the pipeline bad?
- [39] Production traffic doubles and your inference quota is cut in half tomorrow.

## Answers to the curveballs

**"How do you know an environment works? The agent says it does."** I do not use what the agent says.
The rule for passing is a list of commands with their expected output, and it is written before the
setup, by a separate agent run. A separate program checks it: on a clean restore of the snapshot, on
another machine, twice. And it also runs 7 commands that the setup agent never saw. (See 3.1 and 3.3.)

**"The agent made the tests pass by deleting them."** Then the verification fails. The description from
goal setting says what the output should look like, for example that about 240 tests run. With the tests
deleted, the test command reports no tests, and that does not match. The held-out commands are a second
guard. If the interviewer wants a third one: compare the test files in the snapshot with the original
checkout.

**"Do the arithmetic: can this finish in two weeks?"** Say step 2 aloud. One attempt makes a model call
about every 15 seconds, so the quota of 300 calls per second allows 300 × 15 = 4,500 attempts at once.
300,000 repositories × 2.5 tries = 750,000 attempts of 25 minutes each. 750,000 × 25 ÷ 4,500 ≈ 4,200
minutes, which is about 3 days. So yes, with room to spare.

**"Setup died at minute 30 of 40. What is redone?"** Goal setting is not redone, because its command list
is saved. The setup try is made again under the same try number. With the periodic snapshots of the
sandbox, the next worker continues from the last one and loses a few minutes. Without them it loses the
30 minutes.

**"Half of the output is discarded. Is the pipeline bad?"** Not for that reason. The target is 100,000
environments out of 300,000 checkouts, so a yield of one half is above the target. Discarding is the
correct result for a repository that cannot be set up, and a broken environment in training is worse than
a missing one. What I would look at is why they were discarded. If the most common reason can be fixed,
I fix it and run only the discarded repositories again.

**"Production traffic doubles and your inference quota is cut in half tomorrow."** The limiter's rate is
set to 150 calls per second. The agents wait longer for each call, and nothing fails and nothing is
redone. At 150 calls per second, 150 × 15 = 2,250 attempts run at once. 750,000 × 25 ÷ 2,250 ≈ 8,300
minutes, which is about 6 days. That still fits in two weeks. If the quota were cut much further, I would
make the pre-filter stricter and lower the maximum number of tries, and I would say that this trades
yield for time.

## Rubric

After the round, the mock tool asks you about these one by one. Answer yes only for what you said aloud
or drew.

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
