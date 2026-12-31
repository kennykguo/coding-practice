# Key: Agent loop

Diagram: [diagram.excalidraw](diagram.excalidraw). Open it after your attempt and compare it with your own drawing.

## Clarify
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

## Requirements
1. A run survives the loss of any single machine and continues from the last finished step.
2. A step with an outside effect happens once from the user's point of view.
3. The live stream can be resumed by a client, and stays correct when a step is retried.

## Estimates
- 100,000 runs, one step each ~30 s → ~3,300 step completions per second to record.
- History per run: 500 steps × ~4 KB of metadata = 2 MB, large payloads in the object store.
- Stream: tokens at ~50/s per active model call. Batch them into chunks of ~100 ms.

## Design
```
client ◀── stream (offsets) ── STREAM STORE (append-only log per run)
   │                                  ▲
   └─ message / stop ─▶ API ─▶ RUN HISTORY (append-only events per run) ◀─▶ LOOP WORKERS (stateless)
                                                                              │         │
                                                                         MODEL API   SANDBOX (tools by RPC)
```
- The loop is **not** a process with state in memory. Its state is an **event history** in a store:
  `ModelCallStarted, ModelCallDone(result), ToolCallStarted(id), ToolCallDone(id, result), UserMessage ...`.
- A loop worker takes a run (lease), **rebuilds state from the history**, performs the next step, appends
  the result, repeats. If it dies, another worker does the same from the same history.
- This is durable execution. You can build it (event log plus leases) or use a workflow engine. Say both,
  and say you would buy it: retries, timers, scheduling across machines and versioning are already solved.
- Each step is an **activity** with its own timeout and retry policy: model call (retry for a long time,
  outages happen), short tool (few retries), long tool (heartbeat, long timeout).
- Three kinds of state, kept apart: the loop (history), the machine (sandbox with snapshots), the
  conversation (stream store).

## One request end to end
1. User message → API appends `UserMessage` to the history, wakes the run.
2. Worker claims the run, replays history, decides: call the model. Appends `ModelCallStarted(step 12)`.
3. Tokens arrive. Worker appends chunks to the stream store tagged `(step 12, try 1)`. Client shows them.
4. Model asks for a tool. Worker appends `ToolCallStarted(id=T9)`, calls the sandbox `exec(T9, cmd)`.
5. Result comes back, `ToolCallDone(T9, result_ref)` appended. Loop continues.
6. Client reconnects after a break: "stream from offset 8,410". Nothing is lost.

## Failure drill
- Worker dies during a model call → lease expires, new worker replays, sees `ModelCallStarted` without
  `Done`, calls the model again as try 2. The stream gets a marker "step 12 restarted", and the client
  **rewinds** the partial text of try 1 and shows try 2.
- Worker dies after the tool ran, before `ToolCallDone` was written → new worker calls `exec(T9)` again.
  The sandbox has a table of ids and returns the stored result. For outside effects (push, open a pull
  request) pass T9 as the idempotency key, or check first ("does the branch already have this commit?").
- Model provider down for 10 minutes → the activity retries with backoff. The run is not failed. The user
  sees "waiting for the model".
- Sandbox machine is replaced → restore from its last snapshot. The loop is outside, so it only sees a
  tool error and retries. Files changed since the snapshot are lost: snapshot after each tool that writes.
- Deploy of new loop code while runs are in flight → replay must give the same decisions as before.
  Keep workflows **short** (one user task each, then end and start a new one with a summary of state) and
  version the code paths.
- User presses stop during a 30-minute tool → `StopRequested` in the history, the worker sees it at the
  next activity heartbeat and cancels the tool.
- History of one run grows without limit → end the workflow and continue as a new one, carrying a snapshot
  of the state.

## Curveballs
- [14] Would you build this yourself, or is there something that exists?
- [20] The worker dies while the model is streaming half a sentence to the user. What does the user see?
- [26] The tool was "git push". It ran, then the worker died before recording it.
- [31] We deploy new loop code five times a day. Some agents have been running for six hours.
- [37] The parent agent finishes. Its sub-agent is still running. Who owns it?

## Rubric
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
