# Key: Sandbox fleet

Diagram: [diagram.excalidraw](diagram.excalidraw). Open it after your attempt and compare it with your own drawing.

## Clarify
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

## Requirements
1. Place and start a sandbox in seconds, at 500 per second.
2. A host failure does not lose the work of the agents on it.
3. Idle sandboxes are cheap: hibernate and resume.

Non-goals: the agent logic itself, building the repository images.

## Estimates
- 200,000 sandboxes × 4 GB nominal = 800 TB of memory if fully reserved. Real use ~25% → overcommit 3-4×.
- Host with 64 CPUs and 256 GB: ~200 sandboxes with overcommit → ~1,000 hosts.
- 500 placements/s: a decision must take about 2 ms if one scheduler does it. So several schedulers.
- A snapshot of 4 GB memory + changed disk blocks: store only the difference from the base image.

## Design
```
agent service ─▶ SANDBOX API ─▶ STATE STORE (sandbox: desired state, actual state, host, snapshot)
                                   ▲                 ▲
                        SCHEDULERS (several)     HOST AGENT on every host ─▶ small VMs
                                   │  placement      │ reports live CPU, memory, disk pressure
                                   ▼                 ▼
                             HOST INVENTORY      SNAPSHOT STORE (object store, copy-on-write layers)
```
- Control loop style: the API writes **desired state** ("sandbox S should be RUNNING"). Host agents and
  managers **reconcile** actual state to it. A crash anywhere just means the loop runs again.
- Sandbox states: REQUESTED → PLACED → STARTING → RUNNING ⇄ HIBERNATED → DELETED.
- Placement: filter hosts (enough room by live pressure, right CPU type, image cached), then score
  (bin-pack tightly, prefer a host that has the image). Several schedulers pick in parallel with
  **optimistic concurrency**: each commits "S on host H" with a conditional write on the host's version.
  A conflict means retry on another host.
- Fast start: keep a pool of **prewarmed** VMs per popular image. Start from a memory snapshot instead of
  booting.
- Hibernate: write memory and changed disk blocks to the snapshot store, free the host. Resume on any host.
- The agent loop does **not** live in the sandbox. It lives in a durable workflow outside, and talks to
  the sandbox by RPC. So the sandbox can be replaced under it.

## One request end to end
1. Agent service: `create(repo_image, key)`. API writes the row REQUESTED and returns an id.
2. A scheduler takes it, picks host H, commits PLACED with a conditional write on H's capacity version.
3. H's agent sees a sandbox assigned to it, takes a prewarmed VM or restores the image snapshot, attaches
   the network through the egress proxy, reports RUNNING with an address.
4. The agent workflow runs commands by RPC: `exec(sandbox, cmd, exec_id)`.
5. No activity for 5 minutes → HIBERNATED: snapshot, free the host.
6. Next message → placement again, restore from the snapshot, RUNNING in a few seconds.

## Failure drill
- Host dies → its agent stops reporting. Manager marks the host unschedulable, and each sandbox on it goes
  back to REQUESTED with its last snapshot. Work since the last snapshot is lost, so snapshot at
  checkpoints the agent chooses (after each tool call that changed files) plus a timer.
- Two schedulers pick the last free slot on one host → one conditional write wins, the other retries.
- Host is overloaded because overcommitted sandboxes all got busy → host agent reports pressure, manager
  **live-migrates** or hibernates some sandboxes to other hosts. Placement uses live pressure, not nominal size.
- `exec` call times out → the caller does not know whether the command ran. Retry with the same `exec_id`:
  the sandbox keeps a table of exec ids and returns the stored result.
- Scheduler dies → the rows are in the store. Another scheduler picks them up.
- State store slow → no new placements. Running sandboxes are not affected, because hosts keep their VMs.
- Snapshot upload half done → snapshots are written as new objects and become current by one pointer
  update. The old snapshot stays valid.

## Curveballs
- [15] Where does the agent's own loop run? Inside this machine?
- [21] 500 placements a second. Is one scheduler enough? What if two pick the same host?
- [27] A host dies with 200 sandboxes on it. What does each agent experience?
- [32] The user comes back after 3 days. What do you have to have kept?
- [37] Everything is overcommitted 4 times and Monday morning all sandboxes wake up. Now what?

## Rubric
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
