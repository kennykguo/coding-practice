# Key: Sandbox fleet

Diagram: [diagram.excalidraw](diagram.excalidraw). Open it after your attempt and compare it with your own drawing.

This key is a model answer, written in the order of the 45 minutes. Every design decision comes after the
problem that forces it, so you can follow the reasoning without knowing the answer in advance.
`notes/02-job-execution.md` builds the same ideas more slowly. The section numbers in brackets point there.

## Clarify

The mock tool reads this list, so its format is fixed. Each line is: words that may appear in your
question | what the interviewer answers.

- scale, how many, concurrent, volume | Up to 200,000 sandboxes alive at once per cluster. Peaks of 500 new ones per second.
- how long, lifetime, duration, idle | From 2 minutes to many hours. Most of the time a sandbox is idle, waiting for the model or the user.
- isolat, security, trust, untrusted | The code is untrusted. Strong isolation between sandboxes: small virtual machines, not plain containers.
- start, latency, boot, cold | A new sandbox should be usable in a few seconds.
- size, resource, cpu, memory | 2 CPUs and 4 GB by default. Real use is bursty: high at start, then low.
- state, disk, persist, snapshot, resume | The filesystem must survive when the user comes back tomorrow.
- image, environment, depend, setup | Each repository has a prepared image with its dependencies installed.
- network, internet, egress | Outbound traffic goes through a proxy that enforces a policy.
- fail, node, host, die | Hosts fail every day at this scale. Losing an agent's work is not acceptable.
- cost, pack, overcommit, utilization | Cost matters a lot. Idle sandboxes should cost almost nothing.

## Step 1 (minutes 0 to 5): from the answers to the requirements

The prompt says only this: every AI coding agent needs its own isolated machine with a repository on it,
and it runs commands there for as long as its task takes.

Two words first. An **agent** here is a program that works on a coding task. It asks a model what to do
next, runs the command that the model chose, and repeats. A **sandbox** is the isolated machine in which
those commands run. The system to design is the one that hands out sandboxes.

The prompt is not enough to design anything, so the first task is to ask. Every answer in the list above
changes the design. This table shows how:

| What you learn | What the design therefore needs |
|---|---|
| Up to 200,000 sandboxes are alive at once, and at peaks 500 new ones are asked for per second | Many host machines, and a way to choose a host for each new sandbox within milliseconds |
| The code that runs in a sandbox is untrusted | Strong walls between sandboxes. Each one is a small virtual machine, not a container |
| A new sandbox should be usable in a few seconds | Something faster than starting a machine from nothing for every request |
| A sandbox has 2 CPUs and 4 GB, but its real use is high at the start and low afterwards | More sandboxes on a host than their full sizes add up to, and a choice of host that looks at real use |
| Most of the time a sandbox is idle, and cost matters a lot | A way to take an idle sandbox off its host without losing it |
| The filesystem must still be there when the user comes back tomorrow | Saved copies of a sandbox's disk, kept outside the host |
| Hosts fail every day, and losing an agent's work is not acceptable | Those saved copies taken often, and the agent's own progress kept outside the sandbox |
| Each repository has a prepared image with its dependencies installed | Nothing to build. A sandbox starts from that image |
| Outbound traffic goes through a proxy that enforces a policy | The network of every sandbox is attached to that proxy when the sandbox starts |

Now reduce the table to three requirements and say them aloud:

1. A new sandbox is placed on a host and is usable within seconds, at 500 new sandboxes per second.
2. When a host dies, the agents whose sandboxes were on it do not lose their work.
3. An idle sandbox costs almost nothing: it can be put to sleep and woken up again.

Then say what you leave out: how the agent decides what to do, and how the repository images are built.
These are called **non-goals**. Saying them takes ten seconds, and it shows that you chose the scope on
purpose.

## Step 2 (minutes 5 to 10): four numbers

**Why calculate anything?** To find out which part of the system will be under load. Here the numbers
decide three parts of the design, as the end of this step shows.

**How much memory is needed if every sandbox gets its full size?** 200,000 sandboxes × 4 GB = 800,000 GB.
That is 800 TB.

**How many hosts is that?** Take a host with 64 CPUs and 256 GB of memory. 256 GB ÷ 4 GB = 64 sandboxes
per host. 200,000 ÷ 64 ≈ 3,100 hosts.

**How many hosts if you use what the interviewer said about real use?** A sandbox uses much less than its
4 GB for most of its life. Assume that the average real use is 25%, which is 1 GB. Then 256 sandboxes
would fit on a host by memory. Leave room for the moments when several are busy together, and plan with
about 200 per host. 200,000 ÷ 200 = 1,000 hosts.

Putting more sandboxes on a host than would fit if all of them used their full size is called
**overcommit**. Here a host promises 200 × 4 GB = 800 GB and has 256 GB, so it promises about 3 times what
it has. At an average real use of 25% the upper limit would be 4 times. Overcommit takes the fleet from
about 3,100 hosts to about 1,000. Cost matters a lot, so it is needed.

**How fast must one placement be?** At the peak, 500 sandboxes per second need a host. If one program
chooses the hosts one after the other, it has 1 second ÷ 500 = 2 milliseconds for each choice. In that
time it must compare hosts and write its choice to a database, and one database write alone takes about 1
millisecond. That is too tight for one program. So several programs must choose hosts at the same time.

**How big is a saved copy of a sandbox?** It holds 4 GB of memory and the disk. The disk starts as the
repository's image, which all sandboxes of that repository share, and a sandbox changes only a small part
of it. So a saved copy should hold only what differs from the image.

**What the numbers tell you.** Three things, and each one shapes step 3:

- Overcommit is needed. So a host can run out of room when many of its sandboxes get busy at once. The
  choice of host must look at real use, and there must be a way to relieve a host that is full.
- Several programs choose hosts in parallel. So two of them can pick the same free place, and that
  conflict needs a rule.
- Saved copies must be differences from the image, not full copies.

## Step 3 (minutes 10 to 20): the design, one problem at a time

Start from the simplest thing that could work: one server receives "give me a sandbox", starts a virtual
machine on some host, and remembers in its own memory which sandbox is where. Then go through the
requirements. Each time one of them fails, add one part.

**3.1 The code is untrusted, so the walls must be strong.** There are two common ways to keep programs
apart on one host. A **container** is a group of processes that the host's operating system keeps separate
from the others. All containers on a host share that one operating system, so a single bug in it can let
code from one container reach another. A **virtual machine** (VM) brings its own operating system and
talks to the host only through a much smaller interface. For code that nobody trusts, each sandbox is
therefore a small virtual machine. The price is that a virtual machine takes longer to start than a
container. 3.6 deals with that.

**3.2 The record of where each sandbox is must survive a crash.** If that list lives in the memory of one
server, a restart loses all 200,000 entries. So there is a database with one row per sandbox. This
database is the **state store**. The servers that the agent service talks to are the **sandbox API**. The
API inserts the row first and answers with the sandbox id afterwards.

The call is `create(repo_image, key)`. The key is an id that the caller made up, and its column is unique.
Why: if the answer gets lost in the network, the caller sends the same call again. The second insert is
refused because of the unique column, and the API returns the id of the sandbox that already exists. So a
repeated call never creates a second sandbox. A key used like this is an **idempotency key**. [Section 9]

**3.3 An order to start a sandbox can get lost.** Suppose the API sent the message "start sandbox S" to a
host and stored nothing else. If the message is lost, or the host restarts while it handles the message,
nobody knows any more that S should be running. So the system does not rely on orders. It records what
should be true, and every part keeps working until that is the case.

The row of a sandbox has two fields for this. `desired_state` is what should be true, for example RUNNING.
`actual_state` is what is true now. On every host runs a small program called the **host agent**. Be
careful with the word: the host agent is ordinary software that starts and stops virtual machines, and it
has nothing to do with the AI agents. Every few seconds the host agent compares the two fields for the
sandboxes on its host. Where they differ, it acts: it starts a virtual machine, stops one, or saves one.
Then it writes the new actual state. This cycle of comparing and acting is called **reconciliation**.

Its strength is that no step can be lost for good. If anything crashes halfway, the next comparison finds
the same difference and acts again.

A second program does the same for whole hosts. It is called the **manager** here. It reads the reports of
the host agents and reacts when a host is silent or overloaded (3.8 and 3.10). One more term: the parts
that decide and record are together called the **control plane**. Here they are the API, the state store,
the schedulers of 3.4 and the manager. The hosts are where the work itself happens.

The actual state of a sandbox goes through these values:

| State | Meaning |
|---|---|
| REQUESTED | The row exists. No host is chosen yet |
| PLACED | A host is chosen |
| STARTING | The host agent is starting the virtual machine |
| RUNNING | The sandbox is usable |
| HIBERNATED | The sandbox is saved and is on no host (3.7). It can go back to RUNNING, any number of times |
| DELETED | The sandbox is gone for good |

**3.4 Which host gets a new sandbox?** A program called a **scheduler** takes the REQUESTED rows and
chooses a host for each one. Choosing a host is called **placement**. It has two steps:

- **Filter.** Drop every host that cannot take the sandbox: it has too little free room, or it has the
  wrong type of CPU.
- **Score.** Among the hosts that are left, prefer two things. Prefer a host that is already well filled,
  so that the sandboxes sit tightly on few hosts and the other hosts stay empty. Packing tightly like this
  is called **bin-packing**. And prefer a host that already has the repository image on its disk, because
  then the start does not have to fetch it.

What does "free room" mean on an overcommitted host? The full sizes say nothing: on paper, a host with 200
sandboxes of 4 GB is full three times over. So every host agent reports every few seconds how much CPU,
memory and disk are really in use on its host, and the filter uses those numbers. This key calls them
**live pressure**. The reports are kept in the **host inventory**, which has one record per host.

**3.5 One scheduler is too slow, and several schedulers can collide.** Step 2 gave one scheduler 2
milliseconds per placement, which is too tight. So several schedulers run in parallel. That creates a new
problem. Two schedulers look at host H at the same moment. Both see one free place, both put a sandbox
there, and H is too full.

The fix: the record of every host has a version number that goes up by 1 with each placement on that host.
A scheduler reads H at version 41 and decides to use it. Then it does one database transaction: "set
sandbox S to PLACED on host H and raise H's version to 42, but only if H's version is still 41". The
database runs this as one indivisible step. For the first scheduler the condition holds. For the second
one the version is already 42, so nothing changes, and it chooses another host for its sandbox.

A write that only happens when a condition still holds is a **conditional write**. Working without locks
and checking only at the moment of the write is called **optimistic concurrency**: it assumes that
collisions are rare, and it pays only when one happens. [Section 4] For one transaction to cover both
records, the host inventory is a table in the same database as the sandbox rows.

**3.6 A sandbox must be usable in a few seconds.** Starting a virtual machine from nothing means starting
its operating system and then the programs of the image. That takes too long. There are two fixes, and
they are used together:

- For repository images that are asked for often, some virtual machines are started in advance. They wait
  without an owner, and a new sandbox simply takes one. A pool of machines like this is called
  **prewarmed**.
- For the other images, the machine is not started from nothing. Once, when the image is prepared, a
  machine is started from it and a copy of its memory is saved. A new sandbox loads that copy and
  continues from that point. A saved copy of memory is a **memory snapshot**, and loading one is much
  faster than starting an operating system.

**3.7 An idle sandbox must cost almost nothing.** An idle sandbox still holds memory on its host.
Sandboxes are idle most of the time, so most of the memory of the fleet would be held by sandboxes that do
nothing.

The fix: when a sandbox has had no activity for 5 minutes, the manager sets its desired state to
HIBERNATED. The host agent sees the difference. It saves the sandbox and then removes it from the host.
Saving means writing two things to an object store, which is storage for large files that are found by a
path. The first is the memory. The second is the blocks of the disk that changed since the sandbox started
from its image. A saved copy like this is a **snapshot**, and the object store that holds them is the
**snapshot store**. Putting a sandbox to sleep like this is called **hibernating** it.

When the next command for the sandbox arrives, its desired state becomes RUNNING again. A scheduler places
it on any host that has room, usually not the one it was on. That host's agent loads the snapshot, and the
sandbox is usable within a few seconds. This is called a **resume**.

Why are only the changed blocks saved? The disk of a sandbox starts as the image, and all sandboxes of one
repository share that image. A block of the disk is copied for one sandbox only at the moment when that
sandbox first changes it. This is called **copy-on-write**. So a snapshot is small. It also meets the
answer "the filesystem must still be there tomorrow": the snapshot stays in the store as long as it is
wanted.

**3.8 A host can die.** Its sandboxes are gone with it, both memory and disk. What survives is what is in
the snapshot store. So the snapshot is also the unit of recovery: after a host failure every sandbox comes
back as its latest snapshot, and the work since that snapshot is lost.

That makes the time of the snapshot the important choice. Take a snapshot after every command that changed
files, and also on a timer. Then a host failure costs at most the command that was running when the host
died.

One detail keeps a snapshot from being half written. An upload is written as a new object under a new
path. When it is complete, one write changes the pointer in the sandbox's row to the new path. If the
upload stops halfway, the pointer still names the previous snapshot, and that one is complete.

**3.9 Where does the agent's own loop run?** The loop is the program that asks the model for the next step
and sends the command. Suppose it ran inside the sandbox. Then a dead host would take the loop with it,
together with everything the loop had in memory. The untrusted code in the sandbox could also interfere
with it.

So the loop runs outside the sandbox, in a system that records every finished step. Such a system is
called a durable workflow, and round jobs/04 is about building one. The loop sends each command to the
sandbox with the call `exec(sandbox, cmd, exec_id)`. A call to a function that runs on another machine is
a **remote procedure call**, or RPC. Because the loop is outside, the sandbox under it can be hibernated,
moved or restored. The loop only notices that one call took longer or failed.

A remote call has one hard case. The call times out, and the caller cannot know whether the command ran.
Sending it again might run it twice. So every call carries an id that the caller chose, the `exec_id`. The
sandbox keeps a table from exec id to result. When it sees an id for the second time, it returns the
stored result and does not run the command again. So sending a call again is always safe. An operation
that is safe to repeat is called **idempotent**. [Section 8] The table is kept on the sandbox's own disk.
So it is part of every snapshot, and the files and the table always belong to the same moment.

**3.10 An overcommitted host can run out of room.** Many of the 200 sandboxes on one host get busy at the
same time. The host agent reports high pressure. The manager then does three things, in this order:

- It hibernates sandboxes on that host that are idle.
- It moves busy sandboxes to hosts with room while they keep running. This is called **live migration**:
  the memory is copied to the other host while the machine works, and there is only a short pause at the
  end.
- When the whole fleet is short of room, new sandboxes and resumes wait in a queue. They are not pushed
  onto hosts that are full. Holding work back at the entrance like this is called **admission control**.

**3.11 Traffic that leaves a sandbox.** When the host agent starts a virtual machine, it attaches the
network so that everything the sandbox sends out passes through one server, the **egress proxy**. "Egress"
means traffic that goes out. The proxy checks every connection against rules about which destinations are
allowed. So untrusted code cannot reach whatever it wants.

**The picture.** These are the parts from above.

```
agent service ─▶ SANDBOX API ─▶ STATE STORE (sandbox: desired state, actual state, host, snapshot)
                                   ▲                 ▲
                        SCHEDULERS (several)     HOST AGENT on every host ─▶ small VMs
                                   │  placement      │ reports live CPU, memory, disk pressure
                                   ▼                 ▼
                             HOST INVENTORY      SNAPSHOT STORE (object store, copy-on-write layers)
```

**The calls.** Each one comes from a problem above.

| Call | Why it exists |
|---|---|
| `create(repo_image, key) → sandbox_id` | An agent needs a machine. The key makes a repeated call harmless (3.2) |
| `resume(sandbox_id) → address` | The loop needs to know where its sandbox is now. For a hibernated sandbox this sets the desired state to RUNNING and answers when it is up (3.7) |
| `exec(sandbox, cmd, exec_id) → result` | The loop runs a command. This call goes straight to the sandbox at its address, not through the API. The id makes a repeated call harmless (3.9) |
| `delete(sandbox_id)` | The task is over. The desired state becomes DELETED, and the host agent removes the machine |

**The sandbox row.** Each field was introduced by one of the problems above.

| Field | Purpose |
|---|---|
| `id` | The name of the sandbox |
| `key` | The idempotency key of `create` (3.2) |
| `image` | The repository image it starts from |
| `desired_state` | What should be true (3.3) |
| `actual_state` | What is true now, written by the host agent (3.3) |
| `host` | The host it is placed on. Empty while it is REQUESTED or HIBERNATED |
| `address` | Where `exec` calls are sent. The host agent reports it when the sandbox is RUNNING |
| `snapshot_ref` | The path of the latest complete snapshot (3.7 and 3.8) |
| `last_activity` | The time of the last command, for the rule of 5 minutes |

**The host record.**

| Field | Purpose |
|---|---|
| `id` | The name of the host |
| `version` | Goes up with every placement, for the conditional write (3.5) |
| live CPU, memory and disk in use | Reported by the host agent, for the filter (3.4) |
| images on disk | For the score (3.4) |
| `schedulable` | Set to false when no new sandbox may be placed on the host |

## One request end to end

Trace one sandbox through every part, from the first call to a resume. Interviewers ask for this, and it
is the fastest way to find a hole in your own design.

1. **Create.** The agent service calls `create(repo_image, key)`. The API inserts the row with desired
   state RUNNING and actual state REQUESTED, and returns the id.
2. **Place.** A scheduler takes the REQUESTED row. It filters and scores the hosts and picks host H, which
   it read at version 41. In one transaction it sets the sandbox to PLACED on H and raises H's version to
   42, on the condition that the version is still 41.
3. **Start.** The host agent of H sees a sandbox that is placed on its host and is not running. It takes a
   prewarmed machine with that image, or loads the memory snapshot of the image. It attaches the network
   through the egress proxy. Then it writes the actual state RUNNING and the address.
4. **Use.** The loop of the agent sends `exec(sandbox, "run the tests", E17)`. The sandbox runs the
   command, stores the result under E17 and returns it.
5. **Hibernate.** No command arrives for 5 minutes. The desired state becomes HIBERNATED. The host agent
   writes a snapshot as a new object, moves the pointer in the row to it, and removes the machine. The
   host has room again.
6. **Resume.** The next command arrives, and the loop calls `resume`. The desired state becomes RUNNING. A
   scheduler places the sandbox on any host with room. That host's agent loads the snapshot. The sandbox
   is RUNNING again within a few seconds, at a new address, and the loop sends its command.

## Failure drill

Go through the parts one by one and let each of them fail. For each failure say three things: what is
observed, what the system does, and why the result is still correct.

**A host dies.** Its host agent stops reporting. After a set time without reports, for example 30 seconds,
the manager marks the host as not schedulable, so that no scheduler places anything there. For every
sandbox that was on the host, the manager sets the actual state back to REQUESTED. The row still holds the
path of the last snapshot. A scheduler places the sandbox on another host, and that host's agent loads the
snapshot. What is lost is the work since that snapshot. That is why snapshots are taken after every
command that changed files, and on a timer.

There is one more case. The host may be alive and only cut off from the network. Then its sandboxes would
run twice: once on the old host and once on the new ones. So a host agent that could not report for longer
than that time stops its own sandboxes. [Section 7]

**Two schedulers pick the last free place on one host.** Both read the host at version 41. The conditional
write of the first one succeeds and makes the version 42. The write of the second one changes nothing, and
it places its sandbox on another host. The host is never too full.

**A host is overloaded because many of its sandboxes got busy at once.** The host agent reports high
pressure. The manager hibernates idle sandboxes on that host and moves busy ones to other hosts by live
migration. No new sandbox is sent there in the meantime, because the filter uses live pressure and not the
full sizes.

**An `exec` call times out.** The caller does not know whether the command ran. It sends the call again
with the same `exec_id`. If the command had run, the sandbox finds the id in its table and returns the
stored result. If the first call never arrived, the command runs now. In both cases it runs once.

**A scheduler dies.** It held nothing of its own. The REQUESTED rows are in the state store, and another
scheduler takes them. A placement that it was in the middle of was one transaction, so it happened
completely or not at all.

**The state store is slow or down.** No sandbox can be created, placed, hibernated or resumed. Sandboxes
that are running are not affected: their machines keep running on the hosts, and `exec` calls go straight
to them.

**The upload of a snapshot stops halfway.** The new object is incomplete, but the pointer in the row was
not moved yet. It still names the previous snapshot, which is complete. The next snapshot simply starts
again as another new object.

## Curveballs

The mock tool asks these during the round. The number in brackets is the minute. Model answers follow in
the next section.

- [15] Where does the agent's own loop run? Inside this machine?
- [21] 500 placements a second. Is one scheduler enough? What if two pick the same host?
- [27] A host dies with 200 sandboxes on it. What does each agent experience?
- [32] The user comes back after 3 days. What do you have to have kept?
- [37] Everything is overcommitted 4 times and Monday morning all sandboxes wake up. Now what?

## Answers to the curveballs

**"Where does the agent's own loop run? Inside this machine?"** No. If the loop ran inside the sandbox, a
dead host would destroy the loop and everything it had in memory, and the untrusted code could interfere
with it. The loop runs outside, in a system that records every finished step, and it sends commands to the
sandbox with `exec` calls. So the sandbox can be hibernated, moved or restored under the loop, and the
loop only sees one slow or failed call. (See 3.9.)

**"500 placements a second. Is one scheduler enough? What if two pick the same host?"** One scheduler
would have 2 milliseconds for each placement, and a single database write already takes about 1
millisecond. That is too tight, so several schedulers run in parallel. When two of them pick the same
host, the version number of the host decides: each placement is a conditional write on that version, the
first one wins, and the second one changes nothing and chooses another host. To keep such collisions rare,
a scheduler can choose at random among the few best hosts and not always take the single best one. (See
3.5.)

**"A host dies with 200 sandboxes on it. What does each agent experience?"** The loop of each agent runs
outside the sandbox, so the loop itself is alive. Its current `exec` call fails or times out. Meanwhile
the manager notices the missing reports and sets the 200 sandboxes back to REQUESTED. Placing 200
sandboxes is less than one second of work at 500 placements per second, and each one is restored from its
last snapshot within a few seconds. The loop calls `resume`, gets the new address, and sends its command
again with the same `exec_id`. So the agent experiences a pause of under a minute. It loses the work since
the last snapshot, which is at most the command that was running, because a snapshot is taken after every
command that changed files. (See 3.8.)

**"The user comes back after 3 days. What do you have to have kept?"** Three things. The row of the
sandbox, with the pointer to its latest snapshot. The changed disk blocks of that snapshot. And the
repository image that those blocks are a difference from, because the difference is useless without it.
The host and the virtual machine are not kept. The requirement is about the filesystem. The memory in the
snapshot only makes the resume fast, so after some days it can be dropped to save storage. The sandbox is
then started on its saved disk, which takes longer but loses no files. The conversation of the agent is
kept by the system that runs the loop, not here. (See 3.7.)

**"Everything is overcommitted 4 times and Monday morning all sandboxes wake up. Now what?"** With 4 times
overcommit the fleet has room only while the average sandbox uses a quarter of its size. If all of them
are busy together, they cannot all fit, so the aim is to stay in control. Resumes are placements, and
placement uses live pressure, so a host that is filling up stops getting new sandboxes. On hosts that are
too full, the manager hibernates the idle sandboxes and moves busy ones away by live migration. When no
host has room, admission control makes new sandboxes and resumes wait in a queue. Those users see
"starting" for longer, and the sandboxes that already run keep working. Meanwhile hosts are added. Monday
morning comes every week, so they should be added before it. If this happens often, the overcommit should
be lower, which trades cost against this risk. (See 3.10.)

## Rubric

After the round, the mock tool asks you about these one by one. Answer yes only for what you said aloud
or drew.

- Stated 2 or 3 key requirements and non-goals early
- Did the memory and host-count estimate, and saw that overcommit is needed
- Desired state and actual state with reconciliation
- A sandbox state machine that includes hibernate
- Placement as filter then score, using live pressure
- Several schedulers with a conditional write to resolve conflicts
- Prewarmed pool or snapshot restore for fast start
- Snapshots as the unit of recovery, and said how much work is lost
- Agent loop kept outside the sandbox
- Idempotent exec with a request id
- Handled the overcommit storm (migrate, hibernate, admission control)
- Traced one sandbox from create to resume
- Asked before assuming, and took the nudges
