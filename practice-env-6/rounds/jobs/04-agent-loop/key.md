# Key: Agent loop

Diagram: [diagram.excalidraw](diagram.excalidraw). Open it after your attempt and compare it with your own drawing.

This key is a model answer, written in the order of the 45 minutes. Every design decision comes after the
problem that forces it, so you can follow the reasoning without knowing the answer in advance.
`notes/02-job-execution.md` builds the same ideas more slowly. The section numbers in brackets point there.

## Clarify

The mock tool reads this list, so its format is fixed. Each line is: words that may appear in your
question | what the interviewer answers.

- scale, how many, concurrent | About 100,000 agent runs alive at once. Millions of steps per day.
- step, how long, tool, duration | A model call takes 5 to 60 seconds. A tool call takes milliseconds to 30 minutes (a test suite).
- tool, side effect, idempot, twice | Some tools have effects: push a commit, open a pull request, send a message.
- watch, stream, live, client, user see | Users see tokens and tool output live in a web page, and can close the page and come back.
- user, message, input, interrupt | A user can send a new message or stop the agent at any time.
- model, provider, outage, inference | The model provider has outages of minutes, a few times a month.
- deploy, upgrade, version, release | We deploy the loop code several times a day.
- where, machine, sandbox, environment | Tools run in a separate sandbox machine per agent. That machine can also be replaced.
- lose, loss, acceptable, repeat | Losing a finished step is not acceptable. Repeating one model call is fine.
- sub, child, parallel, spawn | Agents can start sub-agents that may outlive them.

## Step 1 (minutes 0 to 5): from the answers to the requirements

The prompt says only this: an agent works on a task for hours by calling a model, running a tool, calling
the model again, and so on. Users watch the output live. Today the loop is a process on one server, and
when that server restarts, the task is gone.

Four words first. An **agent** here is a program that works on a task by asking a model what to do next
and then doing it. A **tool** is something the agent can run, for example "run the tests", "edit this
file" or "push a commit". A **step** is one model call or one tool call. A **run** is one agent working on
one task, from its start to its end.

The prompt is not enough to design anything, so the first task is to ask. Every answer in the list above
changes the design. This table shows how:

| What you learn | What the design therefore needs |
|---|---|
| About 100,000 runs are alive at once | Many machines run loops, and any machine must be able to continue any run |
| A model call takes 5 to 60 seconds. A tool call takes from milliseconds to 30 minutes | Different time limits for different kinds of step. One limit for all would be wrong for most |
| Some tools have effects outside: they push a commit, open a pull request or send a message | Repeating such a step must not repeat its effect |
| Users watch tokens and tool output live, and can close the page and come back | The output must be stored with positions, so that a client can continue where it stopped |
| A user can send a new message or stop the agent at any time | A way to get a signal into a run while it is working |
| The model provider is down for minutes, a few times a month | Waiting and retrying for minutes, without failing the run |
| The loop code is deployed several times a day | A run that started under old code must survive new code |
| Tools run in a separate sandbox machine per agent, and that machine can also be replaced | The loop must not depend on one particular machine staying alive |
| Losing a finished step is not acceptable. Repeating one model call is fine | Every finished step is saved before the next one starts. A model call that was cut off is simply made again |
| Agents can start sub-agents that may outlive them | A sub-agent is a run of its own, and who owns it is written down |

Now reduce the table to three requirements and say them aloud:

1. A run survives the loss of any single machine, and continues from the last step that was finished.
2. A step that has an effect outside happens once, as far as the user can see.
3. A client can pick up the live stream again at any time, and the stream stays correct when a step is
   retried.

Then say what you leave out: how the model decides what to do, the model service itself, and the system
that provides the sandboxes (that one is round jobs/02). These are called **non-goals**. Saying them takes
ten seconds, and it shows that you chose the scope on purpose.

## Step 2 (minutes 5 to 10): three numbers

**Why calculate anything?** To find out which part of the system will be under load. The method is in
`notes/04-numbers.md`.

**How many steps finish per second?** Every finished step must be saved, so this is the write load. Take
30 seconds as a typical step. If all 100,000 runs are working at the same moment, 100,000 ÷ 30 ≈ 3,300
steps finish per second. This is the upper limit. Many runs are waiting for their user, and the
interviewer said "millions of steps per day": 10 million a day would be about 120 per second on average.
Design for the upper limit, and say that it is one.

**How much is stored for one run?** Take 500 steps for a long run and about 4 KB of record per step. 500 ×
4 KB = 2,000 KB, which is 2 MB. Large outputs, such as the log of a test run, go into an object store,
which is storage for large files that are found by a path. The record keeps only the path. For all live
runs together: 100,000 × 2 MB = 200 GB. That is small.

**How fast does the live text arrive?** During a model call about 50 tokens arrive per second. A **token**
is a piece of text, roughly three quarters of a word. Storing every token with its own write would be 50
writes per second for one run. Collecting the tokens for 100 milliseconds and storing them as one chunk
gives 10 writes per second, with about 5 tokens in each. A reader does not notice a delay of 100
milliseconds.

**What the numbers tell you.** Saving the steps is a real write load: one database machine handles a few
thousand writes per second, and 3,300 is at that limit. But a write for one run never touches another run,
so the store can be split over several machines by run id. Storage is not a problem. The live text must be
stored in chunks, not token by token.

## Step 3 (minutes 10 to 20): the design, one problem at a time

Start from what exists today. One process runs the loop. It holds the conversation so far in its memory:
the messages of the user, the answers of the model and the results of the tools. When the server restarts,
that memory is empty, and the task is gone.

So the cause is this: the only copy of the progress is in the memory of one process. Everything below
follows from moving the progress out of there.

**3.1 Write down each thing that happens, at the moment it happens.** A record that says "this happened"
is called an **event**. Every run has its own list of events in a store. The list is only ever added to at
the end. It is called the **event history** of the run. These are the events:

| Event | What it records |
|---|---|
| `UserMessage(text)` | The user said something |
| `ModelCallStarted(step)` | The loop is about to call the model |
| `ModelCallDone(step, result)` | The model answered. The answer is stored with the event |
| `ToolCallStarted(id)` | The loop is about to run a tool. The id names this one tool call |
| `ToolCallDone(id, result)` | The tool finished. The result is stored with the event |
| `StopRequested` | The user pressed stop |

Why are there two events per step, one at the start and one at the end? After a crash, a "started" without
a "done" shows exactly which step was cut off. Why is the list only added to? An event that was written is
never changed, so everyone who reads the history sees the same past.

**3.2 After a crash, continue by reading the history.** A process that takes over a run reads the events
from the first to the last and builds the conversation up again from them. This is called **replay**. A
step that has a "done" event is not carried out again. Its stored result is used.

An example. The history of a run holds these five events:

```
1  UserMessage("make the failing test pass")
2  ModelCallStarted(step 1)
3  ModelCallDone(step 1, "run the tests")
4  ToolCallStarted(T1)
5  ToolCallDone(T1, "2 tests failed: ...")
```

After reading them, the process knows the whole conversation, and it knows what comes next: a model call
that gets the test output. It did not call the model again for step 1, and it did not run the tests again.

This meets the answer "losing a finished step is not acceptable": a finished step is in the history. A
step that was cut off is carried out again. For a model call that is fine, as the interviewer said. For a
tool it needs care, and 3.6 deals with that.

**3.3 Any machine can continue any run.** The machines that run loops are the **loop workers**. A worker
knows nothing about a run that is not in its history. A program like this is called **stateless**. So when
a worker dies, nothing is lost, and any other worker can take over.

Two workers must not run the same run at the same time. So a worker takes a run with a **lease**: a claim
on the run that expires after, for example, 30 seconds unless the worker renews it. While it works, the
worker renews the lease with a short "still alive" message, a **heartbeat**. If the worker dies, the lease
expires. Another worker takes the run, replays the history and continues. [Section 5]

One case is left. A worker can be paused for a minute, lose its lease without knowing, and then continue.
Now two workers write to one history. The fix: every write says which position it expects. "Add this as
event 14, but only if the history has 13 events." The other worker has already written event 14, so the
write of the paused worker is refused, and it stops. [Section 7]

**3.4 This has a name, and it can be bought.** Running a long piece of work so that it survives the death
of machines, by recording every step, is called **durable execution**. Programs that provide it are called
workflow engines. In their words the loop is a **workflow**, and every step is an **activity**.

You can build it yourself. The parts are the event history, the leases, timers, retries, and a way to
handle changes of the code. Or you can use an engine, where all of these exist and have been tested for
years. Say both. Then say that you would use an engine, and why: retries, timers, moving work between
machines and code versions are exactly the parts that are hard to get right. [Section 16]

**3.5 Steps are very different, so each kind gets its own limits.** A model call takes up to a minute. A
test run takes up to 30 minutes. A file read takes milliseconds. One time limit for all would either kill
the test run or wait half an hour for a file read that hangs. So every step is an activity with its own
time limit and its own rule for retries:

| Kind of step | What is known about it | Time limit and retries |
|---|---|---|
| Model call | 5 to 60 seconds. The provider is sometimes down for minutes | A limit a little above a minute. Retry for a long time, with a longer wait before each new try. Waiting longer each time is called **backoff** |
| Short tool | Milliseconds to seconds | A short limit and a few retries |
| Long tool, such as a test suite | Up to 30 minutes | A long limit. The tool also sends a heartbeat while it works, so that a tool that hangs is noticed in seconds and not after 30 minutes |

**3.6 A tool with an effect outside must not happen twice.** The hard case is this. The tool ran. Then the
worker died before it wrote `ToolCallDone`. The next worker finds `ToolCallStarted(T9)` without a "done".
It cannot know whether the tool ran. There are two layers of protection:

- Tools run in the sandbox of the agent, which is a separate isolated machine. The worker calls it with
  `exec(T9, cmd)`. A call to a function on another machine is a remote procedure call, or RPC. The id T9
  was written into the history before the call, so the next worker uses the same id. The sandbox keeps a
  table from id to result. When it sees T9 a second time, it returns the stored result and does not run
  the command again.
- For an effect at another service, such as opening a pull request or sending a message, T9 is passed on
  to that service as an **idempotency key**: an id by which the service recognises a repeated request and
  ignores it. If the service has no such thing, the tool checks first whether the effect is already there.
  For a push the question is: "does the branch already have this commit?"

This gives requirement 2.

**3.7 Users watch live, and they can leave and come back.** Suppose the worker sent the text straight to
the browser. A user who closes the page would lose everything that was sent meanwhile. And a worker that
dies would cut the connection. So the worker writes the output into a store, and clients read from the
store. This is the **stream store**: one list per run that is only added to. Every chunk in it has a
position, called its **offset**. A client remembers the last offset it received. When it reconnects, it
asks for "everything from offset 8,410". Nothing is lost, and nothing is shown twice. [Section 9]

A retried step needs one more thing. Suppose the worker dies while the model is in the middle of a
sentence in step 12. The stream holds half a sentence. The next worker calls the model again, and the
model may write a different sentence. Adding that after the half sentence would show nonsense. So every
chunk is tagged with its step and its try, for example (step 12, try 1). When a step starts again, the
worker first adds a marker "step 12 restarted". A client that receives the marker removes the text of step
12, try 1, and shows try 2 in its place. This is called a **rewind**.

**3.8 A user can send a message or press stop at any time.** The API adds `UserMessage` or `StopRequested`
to the history of the run. It also marks the run as having work to do, so that a worker takes it if no
worker holds it at that moment. This key calls that "waking the run". A worker that is in the middle of a
long tool learns of `StopRequested` at the next heartbeat of that tool, and cancels the tool.

**3.9 Three kinds of state, kept in three places.** The design now has three things that must survive:

| What | Where it lives | What happens when something fails |
|---|---|---|
| The loop: what happened and what comes next | The event history | A loop worker dies. Another one replays the history and continues |
| The machine: the files the agent works on | The sandbox and its snapshots. A snapshot is a saved copy of the sandbox | The sandbox is replaced. It is restored from its last snapshot, and the loop only sees a tool call that failed |
| The conversation: what the user sees | The stream store | A client disconnects. It reads on from its offset |

Because the three are apart, each of them can fail and be replaced without the other two.

**3.10 New loop code is deployed while runs are in progress.** Replay only works if the code that reads a
history makes the same decisions as the code that wrote it. An example of what goes wrong: the old code
ran tool A and then tool B after a certain answer of the model. The new code runs B first. A history
written by the old code says `ToolCallStarted(A)` at that place. The new code expects B there, and the two
no longer fit. There are two measures, and both are used:

- **Keep workflows short.** One workflow handles one task of the user. Then it ends, and the next task
  starts a new workflow that begins with a summary of the state. A new workflow always starts on the
  current code, so few workflows are open across a deploy.
- **Version the code paths.** The history records which version of the logic the workflow started with.
  The new code keeps the old path for those workflows until they end.

The same move solves another problem. The history of one run would grow without limit, and replaying
10,000 events takes long. So after a set number of events, the workflow ends and continues as a new one
that starts from a snapshot of the state.

**3.11 Sub-agents.** An agent can start a sub-agent, and the sub-agent may run longer than its parent. So
a sub-agent cannot be a part of the parent's run. It is a run of its own, with its own history, its own
lease and its own stream. The history of the parent only records the id of the child. Each run stores who
owns it, and the owner is the user's conversation, not the parent run.

**The picture.** These are the parts from above.

```
client ◀── stream (offsets) ── STREAM STORE (append-only log per run)
   │                                  ▲
   └─ message / stop ─▶ API ─▶ RUN HISTORY (append-only events per run) ◀─▶ LOOP WORKERS (stateless)
                                                                              │         │
                                                                         MODEL API   SANDBOX (tools by RPC)
```

"Append-only" means that entries are only ever added at the end.

**The calls of the API.** Each one comes from an answer in step 1.

| Call | Why it exists |
|---|---|
| `send_message(run_id, text, key)` | The user gives the agent a task or adds to it. The key is an idempotency key, so a message that is sent twice is added to the history once |
| `stop(run_id)` | The user can stop the agent at any time |
| `stream(run_id, from_offset)` | The user watches live, and continues after a break from the last offset |

**What is stored for a run,** next to its events and its stream chunks:

| Field | Purpose |
|---|---|
| `run_id` | The name of the run |
| `owner` | The conversation of the user that the run belongs to (3.11) |
| `parent_run` | Filled for a sub-agent. Only for information: the parent does not own the child |
| `code_version` | The version of the loop logic that the workflow started with (3.10) |
| `lease_owner`, `lease_until` | Which worker holds the run, and until when (3.3) |
| `event_count` | The number of events in the history, for the condition on every write (3.3) |

A stream chunk holds its offset, its step, its try, and either text or a marker such as "step 12
restarted".

## One request end to end

Trace one step through every part. Interviewers ask for this, and it is the fastest way to find a hole in
your own design.

1. **Message.** The user sends a message. The API adds `UserMessage` to the history and wakes the run.
2. **Replay.** A worker takes the run with a lease and replays the history. It decides that the next step
   is a model call, and adds `ModelCallStarted(step 12)`.
3. **Stream.** Tokens arrive from the model. Every 100 milliseconds the worker adds a chunk to the stream
   store, tagged (step 12, try 1). The client shows them.
4. **Tool.** The model call ends, and the worker adds `ModelCallDone(step 12, result)`. The model asked
   for a tool. The worker adds `ToolCallStarted(T9)` and calls the sandbox with `exec(T9, cmd)`.
5. **Result.** The result comes back. It is large, so it goes into the object store, and the worker adds
   `ToolCallDone(T9, result_ref)` with its path. The loop continues with the next model call.
6. **Reconnect.** The client was away for a while. It reconnects with "stream from offset 8,410" and gets
   everything it missed.

## Failure drill

Go through the parts one by one and let each of them fail. For each failure say three things: what is
observed, what the system does, and why the result is still correct.

**A worker dies during a model call.** The lease expires. A new worker replays the history and finds
`ModelCallStarted(step 12)` without a "done". It calls the model again, as try 2. It adds the marker "step
12 restarted" to the stream, and the client rewinds: it removes the partial text of try 1 and shows try 2.
One model call was repeated, which the interviewer said is fine.

**A worker dies after the tool ran, before `ToolCallDone` was written.** The new worker finds
`ToolCallStarted(T9)` without a "done" and calls `exec(T9, cmd)` again. The sandbox has T9 in its table
and returns the stored result, so the command does not run twice. For an effect outside the sandbox, such
as a push or a pull request, T9 is passed on as the idempotency key, or the tool checks first whether the
effect is already there.

**The model provider is down for 10 minutes.** The model call is an activity that retries with backoff for
a long time. The run does not fail. It waits, and the user sees "waiting for the model". When the provider
is back, the next try succeeds and the loop goes on.

**The sandbox machine is replaced.** It is restored from its last snapshot. The loop lives outside the
sandbox, so it only sees a tool call that failed, and it retries. Files that changed after the snapshot
are lost. So a snapshot is taken after every tool that writes files.

**New loop code is deployed while runs are in progress.** Replay must give the same decisions as before.
That is what the two measures of 3.10 are for: short workflows, so that few are open across a deploy, and
versioned code paths for those that are.

**The user presses stop during a tool that takes 30 minutes.** The API adds `StopRequested` to the
history. The worker sees it at the next heartbeat of the tool, cancels the tool, and the loop ends.

**The history of one run grows without limit.** The workflow ends and continues as a new workflow that
starts from a snapshot of the state (3.10).

## The weakest part

The rubric asks you to name the weakest part of your own design. Here it is the tools with effects
outside. The design can promise "once" only when the other side helps: it accepts an idempotency key, or
it lets the tool check whether the effect is already there. A tool that sends a message through a service
that offers neither can still act twice when a worker dies at the wrong moment. What to do about it: keep
the list of such tools short, and when one of them has a "started" without a "done", ask the user before
repeating it.

A second weak part is replay across changes of the code (3.10). It depends on discipline in how the loop
code is changed, and a mistake there shows up only when an old run is replayed.

## Curveballs

The mock tool asks these during the round. The number in brackets is the minute. Model answers follow in
the next section.

- [14] Would you build this yourself, or is there something that exists?
- [20] The worker dies while the model is streaming half a sentence to the user. What does the user see?
- [26] The tool was "git push". It ran, then the worker died before recording it.
- [31] We deploy new loop code five times a day. Some agents have been running for six hours.
- [37] The parent agent finishes. Its sub-agent is still running. Who owns it?

## Answers to the curveballs

**"Would you build this yourself, or is there something that exists?"** It exists. The name is durable
execution, and workflow engines provide it. Building it means an event history, leases, timers, retries
and a way to handle code versions. All of that is on this page, so it can be done, but those are exactly
the parts that are hard to get right. I would use an engine and build only what it does not know about:
the stream store, the idempotency of the tools and the handling of the sandbox. A public engineering
write-up from a team that runs coding agents for hours reports that this move took them from about 90%
reliability to above 99%. (See 3.4.)

**"The worker dies while the model is streaming half a sentence to the user. What does the user see?"**
The half sentence stops. When the lease has expired, another worker replays the history, finds the model
call without a "done", and calls the model again as try 2. It first adds the marker "step 12 restarted" to
the stream. The client removes the half sentence and shows the new answer from its beginning. So the user
sees a pause, then the partial text is replaced. Nothing from the finished steps changes. (See 3.7.)

**"The tool was 'git push'. It ran, then the worker died before recording it."** The history shows
`ToolCallStarted(T9)` and no "done". The new worker calls `exec(T9, "git push")` again with the same id.
If the sandbox still has T9 in its table, it returns the stored result and nothing is pushed twice. If the
sandbox was replaced in the meantime, the tool checks first: does the branch on the server already have
this commit? If so, the worker records `ToolCallDone` without pushing. A push happens to be forgiving,
because pushing a commit that is already there changes nothing. Opening a pull request or sending a
message is not forgiving, so those need the idempotency key or the check. (See 3.6.)

**"We deploy new loop code five times a day. Some agents have been running for six hours."** The danger is
replay: new code that reads an old history must make the same decisions as the code that wrote it. Two
measures. Workflows are short: one task of the user per workflow, and a long task is cut at natural
points, where the workflow ends and continues as a new one from a snapshot of the state. A new workflow
starts on the current code. For a workflow that is open across a deploy, the history records the version
of the logic it started with, and the new code keeps that path until the workflow ends. (See 3.10.)

**"The parent agent finishes. Its sub-agent is still running. Who owns it?"** Not the parent. A sub-agent
is a run of its own with its own history, and the parent's history only holds its id. So nothing of the
child is lost when the parent ends. The owner that is stored with every run is the user's conversation.
The child therefore stays visible to the user: the user can read its stream and stop it. Two things keep a
forgotten child from running forever: every run has a limit on its total time, and all runs of a
conversation can be listed. (See 3.11.)

## Rubric

After the round, the mock tool asks you about these one by one. Answer yes only for what you said aloud
or drew.

- Stated 2 or 3 key requirements early
- State of the loop moved out of process memory into a durable history
- Stateless workers with leases that rebuild from history
- Named durable execution and discussed build against buy
- Per-step timeouts and retry policies that differ by step type
- Separated loop state, machine state and conversation stream
- Stream with offsets, and client rewind on retry
- Idempotency for tools with outside effects
- Handled a provider outage without failing the run
- Handled code upgrades for long runs (short workflows, versioning)
- Traced one step end to end
- Named the weakest part of the design
- Asked before assuming, and took the nudges
