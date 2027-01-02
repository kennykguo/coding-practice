# Key: Rollout collection

Diagram: [diagram.excalidraw](diagram.excalidraw). Open it after your attempt and compare it with your own drawing.

This key is a model answer, written in the order of the 45 minutes. Every design decision comes after the
problem that forces it, so you can follow the reasoning without knowing the answer in advance.
`notes/03-data-pipeline.md`, section 12, explains the same ideas more briefly.

## Clarify

The mock tool reads this list, so its format is fixed. Each line is: words that may appear in your
question | what the interviewer answers.

- scale, how many, tasks, volume | A million tasks. Each is used once. The trainer wants 8 attempts per task, as a group.
- how long, duration, rollout, steps | An attempt takes about 10 minutes and 30 model calls. Some take 40 minutes.
- trainer, consume, batch, rate, step | The trainer takes a batch of 256 groups per training step, about one step every 3 minutes.
- stale, policy, weights, version, on-policy | The model weights change after every step. Attempts made with old weights are worth less. Older than 4 steps is too old.
- inference, model server, gpu | A separate service serves the current weights. Its capacity is fixed: about 2,500 requests per second.
- sandbox, environment, machine | A sandbox platform gives you an isolated machine per attempt, with snapshots. Assume 60,000 at once.
- fail, broken, flaky, crash | Maybe 5 percent of attempts fail for infrastructure reasons. Some tasks have flaky tests.
- reward, verif, test, grade | Tests run after the attempt. The agent must not be able to change them.
- group, complete, partial | A group is only useful when all 8 attempts are there.
- restart, checkpoint, trainer dies | The run lasts weeks. Any part will fail at some time.

## The words of the prompt

The prompt uses words from machine learning. This is what each one means, in the order in which you need
them.

- **Reinforcement learning** is a way to train a model. The model tries tasks. Each try gets a number
  that says how good it was. Then the model is changed so that good tries become more likely.
- The **weights** are the numbers inside the model that training changes. "The current model" in the
  prompt means the newest weights. The model that is being trained is also called the **policy**.
- A **task** is a code repository together with a problem to solve in it, for example a bug to fix. Tests
  that check the solution exist, but the model never gets to see them.
- A **sandbox** is a small isolated machine. The model works inside it, so nothing that it does can harm
  anything else.
- An **attempt** is one try at one task. The model acts in steps. In each step the model is asked what to
  do next, which is one model call, and its answer (a command to run, or an edit to a file) is carried
  out in the sandbox. The usual word for an attempt is **rollout**.
- The **reward** is the number that an attempt gets. Here the tests decide it, for example 1 when they
  pass and 0 when they fail. The program that runs the tests and decides the reward is the **verifier**.
- The **trainer** is the program that changes the weights. It works in **training steps**. In each step it
  reads a batch of finished attempts with their rewards, and it produces the next version of the weights.
- The **inference service** is the service that runs the model. It receives a model call and returns the
  model's answer. "Inference" is the usual word for running a model, as opposed to training it.

## Step 1 (minutes 0 to 5): from the answers to the requirements

The prompt says that the trainer needs a steady supply of attempts. It does not say how many, how fast,
or what can go wrong. So the first task is to ask.

Every answer in the list above changes the design. This table shows how:

| What you learn | What the design therefore needs |
|---|---|
| A million tasks, each used once. The trainer wants the 8 attempts of a task together, as a **group** | A record per group, so that a group reaches the trainer only when all 8 attempts are there |
| An attempt takes about 10 minutes and 30 model calls. Some take 40 minutes | Thousands of attempts running at the same time, and a time limit per attempt |
| The trainer takes 256 groups per training step, about one step every 3 minutes | A producer that delivers at that pace: 256 groups per 3 minutes, not fewer and not many more |
| The weights change after every step. Attempts made with weights that are more than 4 steps old are too old | A note on every attempt of which weights made it, and no large pile of finished attempts that wait |
| The inference service handles about 2,500 requests per second, and no more | A check that all model calls fit under that number |
| 60,000 sandboxes at once, and a sandbox can be saved as a snapshot | A check that the running attempts fit. A **snapshot** is a saved copy of a sandbox from which an identical one can be started later |
| About 5% of attempts fail because of infrastructure | A clear line between "the model failed the task" and "our system failed" |
| Some tasks have tests that sometimes fail without a reason. Such tests are called **flaky** | A check of every task before it is used |
| The model must not be able to change the tests | Grading in a place that the model cannot reach |
| A group is only useful when all 8 attempts are there | A group is stored completely or not at all |
| The run lasts weeks, and any part will fail at some time | Every part can stop and start again without losing finished work |

Now reduce the table to three requirements and say them aloud:

1. Keep the trainer supplied: about 256 complete groups every 3 minutes, without large swings.
2. Keep the attempts fresh: limit the age of the weights that produced them.
3. A failure of the infrastructure never becomes a reward, and a restart of any part does not lose
   finished groups.

Then say what you leave out: the training method itself, the inference service and the sandbox platform
(both exist already), and the creation of the tasks. These are called **non-goals**. Saying them takes
ten seconds, and it shows that you chose the scope on purpose.

## Step 2 (minutes 5 to 10): what limits this system?

**Why calculate anything?** To find out which part limits the system. The method is in
`notes/04-numbers.md`, section 6. Start from what the trainer needs and work backwards.

**How many attempts must finish per second?** One training step needs 256 groups × 8 attempts = 2,048
attempts. One step takes 3 minutes, which is 180 seconds. 2,048 ÷ 180 ≈ 11.4 attempts per second.

**How many attempts run at the same time?** Use the rule "number in progress = rate × duration". An
attempt takes 10 minutes, which is 600 seconds. 11.4 per second × 600 seconds ≈ 6,800 attempts. Each one
needs a sandbox, so 6,800 sandboxes are in use. 60,000 are available. That is far more than enough.

**How many model calls per second?** One attempt makes 30 calls in 600 seconds, which is one call every
20 seconds. 6,800 attempts ÷ 20 seconds = 340 calls per second. The inference service handles 2,500. That
is also far more than enough.

**So what is the limit?** Time. Look at one attempt that starts with the newest weights. It takes 10
minutes. In those 10 minutes the trainer takes 10 ÷ 3 ≈ 3.3 steps. So when the attempt ends, its weights
are already more than 3 steps old. The limit is 4 steps, which is 12 minutes. That leaves about 2 minutes
for everything else: waiting for the other 7 attempts of the group, grading, and waiting for the trainer.
An attempt of 40 minutes spans about 13 steps and is always too old. The number of steps by which the
weights of an attempt are behind the current weights is called its **staleness**.

**How long does the whole run take?** 1,000,000 tasks ÷ 256 per step ≈ 3,900 steps. 3,900 steps × 3
minutes = 11,700 minutes, which is about 8 days. That is the shortest possible time. Pauses and repeated
attempts make it longer.

**What the numbers tell you.** Machines are not the problem: the system needs about a ninth of the
sandboxes and about a seventh of the inference capacity. Staleness is the problem. Running more attempts
at once does not help, because the trainer cannot use them any faster, and finished attempts that wait
become too old. So the design has to control how many attempts are started, and when.

## Step 3 (minutes 10 to 20): the design, one problem at a time

Start from the simplest thing that could work: one loop. It takes the next task. Eight times, it starts a
sandbox, lets the model work for 10 minutes, runs the tests and notes the reward. Then it hands the group
to the trainer and takes the next task. Now go through what breaks. Each time, add one part.

**3.1 One attempt after the other is far too slow.** The trainer needs 11.4 finished attempts per second,
and the loop delivers one per 10 minutes. So about 6,800 attempts must run at the same time. They are run
by **rollout workers**. A rollout worker drives one attempt: it gets a sandbox, and then it repeats two
things. It asks the inference service for the next action, and it carries that action out in the
sandbox.

**3.2 Somebody must know the state of every attempt.** There are 8 million attempts over more than a
week, and workers crash. Which attempts are running? Which failed? Which groups are complete? If every
worker kept this in its own memory, a crash would lose it. So there is one table in a database with one
row per attempt, and one service that owns the table.

Each group has 8 places for its 8 attempts. One such place is called a **slot**. The row of a slot holds
its state: PENDING (not started), RUNNING (the model is working), VERIFYING (the tests are running) or
DONE (the reward is known). A fifth state, INFRA_FAILED, is explained in 3.6.

The service that owns the table is called the **reconciler**. The name describes how it works. It runs in
a loop. In each round it compares what should be true (the trainer has enough fresh groups, and every
slot moves forward) with what the table says, and it acts on the difference. It starts new groups, it
sends failed slots back to be tried again, and it gives up on groups that cannot be finished.

A worker takes a slot by marking its row with a single write that only one worker can win. The mark runs
out unless the worker keeps reporting that it is alive, so the slot of a dead worker becomes free again.
`notes/02-job-execution.md`, sections 4 and 5, explains this in full.

**3.3 How many groups should be started, and when?** Suppose the reconciler started as many attempts as
there are sandboxes. The trainer takes only 256 groups per 3 minutes. All other finished groups would
wait, become too old and be thrown away. Now suppose it starts too few. Then the trainer waits. So the
reconciler has to decide, again and again, how many new groups to start right now. This decision is
called **admission control**.

The rule: start groups at the pace at which the trainer uses them, which is 256 groups per 180 seconds,
about 1.4 groups per second. Then correct that pace with two measurements. The first is the number of
finished groups that wait for the trainer, called the buffer. The second is their staleness. If the
buffer shrinks, start more. If the buffer grows, or the waiting groups get older, start fewer.

**3.4 Which weights made this attempt?** The trainer can only judge the age of an attempt if somebody
wrote it down. So the inference service returns, with every answer, the version number of the weights
that produced it. The worker records that version for every call, and the versions are stored with the
group. The trainer compares them with its current version. A group that is too old is dropped, or it is
given less influence on the training step.

Two more things keep attempts fresh:

- The inference servers load every new version of the weights as soon as it is published, also while
  attempts are in progress. So the later calls of an attempt are answered by newer weights than its first
  calls, and the attempt as a whole is fresher.
- Every attempt has a time limit of 20 minutes, which is twice the usual length. An attempt that is still
  running then is stopped, and its sandbox is freed. Two things here depend on the training method, so
  say them as assumptions. First, the limit can be above the 12 minutes of step 2 only because the later
  calls of a long attempt use newer weights. Second, an attempt that is stopped counts as a failed try by
  the model, because taking too long is the model's own behaviour.

**3.5 The model must not be able to influence its own reward.** The model has full control of its
sandbox. If the tests were inside it, the model could change them so that they always pass. Getting the
reward without doing the task is called **reward hacking**. So the tests are not in the sandbox while the
model works. When the attempt is over, the worker takes a snapshot of the sandbox. The verifier is a
separate service. It starts a fresh sandbox from that snapshot, copies the tests in from a place that the
model never had access to, runs them, and returns the reward.

**3.6 About 5% of attempts fail through no fault of the model.** The sandbox crashes, or the network
drops, or a call to the inference service times out. Suppose such an attempt were recorded with reward 0.
Then the trainer would learn that whatever the model did in that attempt was bad. That is false
information, and it harms the training. So these attempts get a state of their own, INFRA_FAILED, and no
reward at all. The reconciler sets the slot back to PENDING, and the attempt is made again in the same
slot. Only the verdict of the verifier ever becomes a reward.

A slot is tried again up to 3 times. If it still fails, the whole group is dropped together with its
task. Ask the interviewer whether the training method could also use a group of 7.

**3.7 A group is only useful when it is complete.** If the trainer read attempts as they finish, it would
see groups of 3 or 5. So finished groups go into a **group store**, which is shared storage that survives
crashes. A group is written there once, in a single step, when all 8 of its slots are DONE. It is stored
with its rewards and its weights versions. The trainer reads only from the group store, so it sees a group
completely or not at all.

**3.8 Some tasks have tests that fail at random.** Such a task gives random rewards, and the trainer
learns nothing from them. So every task is checked once, before the run starts. Each task comes with a
known correct solution, called its **reference solution**. The verifier is run on the reference solution
5 times, and it must pass 5 times out of 5. A task that does not is removed.

**3.9 The run lasts weeks, so every part will fail at some time.** Two rules keep one failure from
ending the run.

- The parts are separate services: the trainer, the environments (the sandboxes and the rollout workers),
  the inference service, and evaluation. **Evaluation** measures how good each new version of the weights
  is, on tasks that are kept out of training. The services exchange work only through stored state: the
  slot table, the group store and the weight store. So when one of them is down, the others wait. A
  failure causes a pause, not a crash of the whole run. Each service can also be given more machines
  without touching the others.
- Finished work is saved at three levels. A saved state from which work can continue is called a
  **checkpoint**. The first level is the attempt: the snapshot of its sandbox, so that the grading can be
  repeated without repeating the attempt. The second level is the group, in the group store. The third
  level is the weights: every training step publishes its weights to a **weight store**.

**The picture.** These are the parts from above. The reconciler also reads how full the group store is,
and how old its groups are, for the decision in 3.3.

```
TASK POOL ─▶ RECONCILER ─▶ ROLLOUT WORKERS ─▶ VERIFIER ──────▶ GROUP STORE ─▶ TRAINER
             (slot table,    │         │      (fresh copy,     (complete         │
              admission)     ▼         ▼       hidden tests)    groups)          ▼
                          SANDBOX  INFERENCE SERVICE ◀── loads new ─────── WEIGHT STORE
                                   (weights version K)   weights
```

**Who calls whom.** Each call comes from one of the problems above.

| From → to | Call | Why it exists |
|---|---|---|
| Rollout worker → reconciler | `claim_slot()`, `report(slot, result)` | One worker per slot, and the state of every slot in one place (3.2) |
| Rollout worker → sandbox platform | `start(task)`, `run(action)`, `snapshot()` | One isolated machine per attempt, and a saved copy for the grading (3.5) |
| Rollout worker → inference service | `next_action(history) → action, weights version` | The model decides every step, and the version is needed to judge the age (3.4) |
| Reconciler → verifier | `grade(snapshot, task) → reward` | The reward is decided out of the model's reach (3.5) |
| Trainer → group store | `take(256)` | The trainer sees only complete groups (3.7) |
| Trainer → weight store | `publish(weights, version)` | The inference servers load the newest version, and the trainer can restart from it (3.9) |

**What is stored.**

| Record | Fields | Purpose |
|---|---|---|
| Slot row | group, task, slot number (1 to 8), state, tries, owner, snapshot, reward, weights versions, reason of the last failure | The state of every attempt (3.2), kept apart from the reward (3.6) |
| Group record | group, task, the 8 attempts with their rewards, weights versions, the step that used it | Complete groups for the trainer (3.7), with their age (3.4) |
| Weights | version number, the weights | The newest model for inference, and the restart point of the trainer (3.9) |

## One request end to end

Trace one group through every part. Interviewers ask for this, and it is the fastest way to find a hole
in your own design.

1. **Start.** The reconciler sees that the buffer of finished groups is below its target. It takes the
   next task T from the task pool and creates group G: 8 slot rows, all PENDING.
2. **Claim.** A rollout worker claims one of the slots. The row becomes RUNNING. The worker gets a sandbox
   that is started from the prepared environment of task T.
3. **Act.** About 30 times, the worker sends what has happened so far to the inference service, gets the
   next action and the weights version back, carries the action out in the sandbox, and records both. The
   time limit is 20 minutes.
4. **Grade.** The attempt is over. The worker takes a snapshot of the sandbox, and the row becomes
   VERIFYING. The verifier starts a fresh sandbox from the snapshot, copies the hidden tests in, runs
   them, and returns the reward.
5. **Complete.** The row becomes DONE with its reward. When 8 of 8 slots are DONE, the group is written to
   the group store in one step, together with its weights versions.
6. **Train.** The trainer takes 256 groups, does one training step, and publishes the weights with the
   next version number. The inference servers load them, and the next model calls are answered by the new
   version.

## Failure drill

Go through the parts one by one and let each of them fail. For each failure say three things: what is
observed, what the system does, and why the result is still correct.

**A sandbox dies in the middle of an attempt.** The worker reports it, or the worker's mark on the slot
runs out. The slot becomes INFRA_FAILED and then PENDING, and a new attempt is made in the same slot. The
attempt does not get a reward of 0, because the model did nothing wrong.

**The attempt finished, and then the verifier crashed.** The snapshot of the sandbox was taken before the
grading started, and it still exists. So only the verifier runs again, on that snapshot. The 10 minutes
of the attempt are not repeated.

**One of the 8 attempts of a group keeps failing.** The slot is tried again up to 3 times. After that the
whole group is dropped together with its task, because the trainer cannot use a group of 7. If the
training method allows smaller groups, accept the group of 7. This is a question for the interviewer.

**The inference service is down.** The model calls fail. The workers keep their attempts open and try the
calls again. The reconciler stops starting new groups. The trainer waits for groups. Nothing is recorded
as a failure of the model. An attempt that waits longer than its time limit is marked INFRA_FAILED and is
made again later.

**The trainer crashes.** It starts again from the newest version in the weight store. The finished groups
are safe in the group store. For each of them, the reconciler compares its weights versions with the
version from which the trainer continues, and it drops the groups that are too old.

**The reconciler crashes.** It keeps nothing important in memory: the state of every slot is in the
database. A new reconciler reads the table and continues the loop.

**The tests of a task are flaky.** This is caught before training by the check in 3.8: the reference
solution must pass 5 times out of 5, and tasks that do not are removed.

**The model learns to edit the tests.** It cannot. The tests are not in the sandbox during the attempt.
They are copied into a fresh copy afterwards, by the verifier.

**The trainer is slower than the producers.** Finished groups pile up in the buffer and get older. The
reconciler sees both and starts fewer groups. A slow consumer that slows down its producers is called
**backpressure**. Here the signal for it is the staleness of the waiting groups.

## Curveballs

The mock tool asks these during the round. The number in brackets is the minute. Model answers follow in
the next section.

- [14] How many sandboxes do you need? And how many model calls per second?
- [20] If compute is not the limit, what is?
- [25] The attempt ran for ten minutes, then the grading step crashed. What do you redo?
- [30] Five percent of attempts die because of infrastructure. What reward do they get?
- [35] The trainer crashes at step 2,000 of 3,900.
- [39] I give you ten times the sandboxes. Does training get faster?

## Answers to the curveballs

**"How many sandboxes do you need? And how many model calls per second?"** Say step 2 aloud. The trainer
needs 256 × 8 = 2,048 attempts every 180 seconds, which is 11.4 per second. An attempt lasts 600 seconds,
so 11.4 × 600 ≈ 6,800 attempts run at once, and that is 6,800 sandboxes. Each attempt makes one model
call every 20 seconds, so 6,800 ÷ 20 = 340 calls per second.

**"If compute is not the limit, what is?"** Staleness. An attempt of 10 minutes spans more than 3
training steps, and attempts whose weights are more than 4 steps old are too old. So the system has almost
no slack in time, although it has plenty of machines. That is why the main part of the design is the
reconciler with admission control, and the weights version on every model call.

**"The attempt ran for ten minutes, then the grading step crashed. What do you redo?"** Only the grading.
The worker took a snapshot of the sandbox before the grading started. The slot is still VERIFYING, so the
verifier is run again on the same snapshot. This is one of the three levels of checkpoint in 3.9.

**"Five percent of attempts die because of infrastructure. What reward do they get?"** None. They are
marked INFRA_FAILED and made again in the same slot. A reward of 0 would tell the trainer that the model
did something bad, and that would be false. Only the verifier's verdict becomes a reward. (See 3.6.)

**"The trainer crashes at step 2,000 of 3,900."** Every step publishes its weights to the weight store,
so the trainer starts again from the newest version there and loses at most the step that was in
progress. While it is down, the inference service keeps serving the last version, the running attempts
finish, and the reconciler stops starting groups once the buffer is full. A group is marked as used only
when the step that used it has published its weights, so the groups of a lost step can be used again.
After the restart, groups whose weights are too far behind are dropped.

**"I give you ten times the sandboxes. Does training get faster?"** No. The system uses about 6,800 of
the 60,000 it already has. The trainer takes 256 groups every 3 minutes, whatever is produced. More
attempts at once would only make more finished groups wait, become too old and be dropped. Training gets
faster only if a training step gets faster, or if attempts get shorter.

## More follow-ups to answer aloud

These come from public write-ups of real training systems. The mock tool does not ask them. Answer each
one aloud in about two minutes, then compare.

**"You drop a group when one slot fails three times. What does that do to the data?"** It changes the
mix of tasks. A long, hard task runs for more minutes, so it has more chances to hit a crash or a time
limit. Dropped groups therefore come more often from hard tasks, and the trainer sees an easier mix than
intended. Nobody notices, because a dropped group leaves no trace. So every drop is recorded with its
task and its reason, and the drop rate is watched per kind of task. A dropped task is tried again later
instead of being removed for good. And the time limit grows with the size of the task.

**"Why not simply remove every attempt that went wrong?"** Two kinds of "went wrong" must be kept apart.
If the infrastructure failed, the attempt says nothing about the model, so it gets no reward and is made
again (3.6). If the model itself did something bad, for example it sent a command that cannot be run,
that attempt must stay in the data with a low reward. If it were removed, the model would never be told
that the action was bad, and it could even learn to use it as a way out of hard tasks.

**"How do you tell 'the environment is broken' from 'the model did badly'?"** Three signs. The check
before the run: the known correct solution must pass 5 times out of 5 (3.8). The place of the failure: a
failure before the model's first action cannot be the model's fault. And the history of the task: a task
on which every attempt fails, across several versions of the weights, is more likely broken than hard.
Such a task is set aside for a person to look at.

## Rubric

After the round, the mock tool asks you about these one by one. Answer yes only for what you said aloud
or drew.

- Stated 2 or 3 key requirements early
- Estimated attempts in flight and model calls per second from the trainer's demand
- Found that staleness, not compute, is the limiting factor
- A central owner of sample state (reconciler) with admission control
- Weights version recorded on samples
- Infrastructure failure separated from task failure
- Verification outside the agent's reach
- Checkpoint at more than one level (attempt snapshot, group, weights)
- Group is complete or absent
- Services decoupled so one outage pauses and does not kill
- Screening of flaky tasks before training
- Traced one group end to end
- Asked before assuming, and took the nudges
