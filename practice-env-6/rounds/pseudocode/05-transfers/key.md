# Key: Transfers

Diagram: [diagram.excalidraw](diagram.excalidraw). Open it after your attempt and compare it with your own drawing.

## Clarify
- negative, overdraft, below zero, insufficient | A balance must never go below zero. The transfer fails in that case.
- same account, self | A transfer from an account to itself does nothing.
- how many, accounts, threads | A million accounts, 64 threads, transfers are far more common than total.
- total, exact, stale, block | The value must be the true sum at some single moment. It may be a moment a little in the past.
- retry, twice, duplicate, timeout, client | Yes. Callers time out and call again. That must not move the money twice.
- fail, crash, half | A transfer is all or nothing.
- machine, distributed, shard, server | One process for now.
- performance, fast | Correct first.

## Reference
**Version 1: one lock.** `transfer` and `total` both take it. Correct. Say so, write it in four lines, move on.

**Version 2: one lock per account, taken in order of account id.**
```
transfer(from, to, amount, request_id):
    if from == to: return OK
    first, second = sorted by id (from, to)           # one global order → no deadlock
    lock(first); lock(second)
    try:
        if request_id in done: return done[request_id]        # duplicate call (see note)
        if balance[from] < amount: result = INSUFFICIENT
        else:
            balance[from] -= amount
            balance[to]   += amount
            result = OK
        done[request_id] = result
        return result
    finally:
        unlock(second); unlock(first)
```
Note: `done` is shared, so it needs its own lock or must be a concurrent map. The check and the insert
must be inside the account locks, so two calls with the same id cannot both pass.

**`total()`**, three ways:
```
A. lock every account in id order, sum, unlock.          Exact. Stops all transfers for O(n).
B. readers-writer lock: transfer takes it shared (plus its two account locks),
   total takes it exclusive.                             Simple. total waits for transfers to drain.
C. keep versions (snapshot): total reads at a timestamp. Never blocks. More memory. See round 04.
```
The wrong way: sum without locks. A transfer that runs during the walk can move money from an account
that is not yet read to one that is already read. That money is missed (trace 2). The other direction
counts it twice.

## Traces to do by hand
1. Deadlock without ordering: T1 `transfer(a, b)` locks a. T2 `transfer(b, a)` locks b. Both wait.
   With ordering both lock a first.
2. Unlocked total. Balances a=100, b=100. total reads a=100. Transfer 50 from b to a completes. total
   reads b=50. Sum 150. The true sum is 200 at every moment.
3. Two transfers from an account with 100, each of 80. Second one must get INSUFFICIENT. Show that the
   check and the debit are under the same lock.
4. Duplicate call: `transfer(a, b, 30, id=7)` twice in two threads. Exactly one debit.

## Follow-ups
- The accounts are on two machines → no shared lock. **Two-phase commit**: a coordinator asks both to
  *prepare* (check the balance, lock the account, write the intent to disk), then tells both to *commit*.
  If the coordinator dies after prepare, the participants are stuck holding locks until it returns.
- Alternative: a **saga**. Debit at machine 1 (with the request id), then credit at machine 2 (same id).
  If the credit can never happen, run a compensating credit at machine 1. No locks across machines, but
  the sum is briefly wrong: money is "in flight". `total` must count an in-flight ledger.
- `request_id` table grows → expire entries after the client's maximum retry window.
- Lock per account for a million accounts is heavy → lock striping: 1,024 locks, account id mod 1,024.
  Order by stripe index. Same stripe for both → take it once.
- This is the same shape as "worker finished and died before the acknowledgement" in the design rounds:
  the effect must carry an id so that a repeat is harmless.

## Curveballs
- [8] Start as simple as you can. I want something correct on the board first.
- [15] Two threads: transfer a to b, and transfer b to a. Go.
- [22] total walks the accounts while transfers run. Show me a wrong answer.
- [28] The caller timed out and sent the same transfer again.
- [34] Account a lives on one machine and account b on another.
- [40] The coordinator dies right after both machines said "prepared".

## Rubric
- Asked about overdraft, self-transfer and what "true sum" means
- Wrote the single-lock version first and said it is correct
- Per-account locks taken in one global order
- Balance check and debit under the same lock
- Locks released on every path, including the failure path
- Showed a wrong total from an unlocked sum, with numbers
- Gave at least two correct designs for total and their costs
- Request id makes a repeated call harmless, checked inside the locks
- Two-phase commit described, with the blocked-participant problem
- Offered a saga or a similar alternative and what it gives up
- Traced the deadlock by hand
- Talked the whole time, and took the nudges
