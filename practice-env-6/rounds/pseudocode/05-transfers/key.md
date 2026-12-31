# Key: Transfers

Diagram: [diagram.excalidraw](diagram.excalidraw). Open it after your attempt and compare it with your own drawing.

This key is a model answer, in the order you would give it in the round. It starts from code with no
protection, shows what breaks, and adds one piece at a time. Every piece comes after the problem that
makes it necessary.

## Clarify

The mock tool reads this list, so its format is fixed. Each line is: words that may appear in your
question | what the interviewer answers.

- negative, overdraft, below zero, insufficient | A balance must never go below zero. The transfer fails in that case.
- same account, self | A transfer from an account to itself does nothing.
- how many, accounts, threads | A million accounts, 64 threads, transfers are far more common than total.
- total, exact, stale, block | The value must be the true sum at some single moment. It may be a moment a little in the past.
- retry, twice, duplicate, timeout, client | Yes. Callers time out and call again. That must not move the money twice.
- fail, crash, half | A transfer is all or nothing.
- machine, distributed, shard, server | One process for now.
- performance, fast | Correct first.

## Reference

### Step 1: ask, then see what breaks with no protection

Three questions change the pseudocode, so ask them first:

- **"May a balance go below zero?"** No. A transfer that would do that fails, and nothing moves.
- **"What about a transfer from an account to itself?"** It does nothing.
- **"What exactly is the 'true sum'?"** The sum of all balances as they were at one single moment. That
  moment may be a little in the past.

Two words used below: to **debit** an account is to take money out of it, and to **credit** an account is
to put money into it. A transfer is one debit and one credit.

Now write the obvious code with no protection and look at what goes wrong. `balance` is a table from
account id to the amount in that account.

```
transfer(from, to, amount):
    if balance[from] < amount: return INSUFFICIENT
    balance[from] -= amount
    balance[to]   += amount
    return OK
```

Account `a` holds 100. Two threads each transfer 80 out of `a`:

```
1   thread 1: checks balance[a] >= 80      it is 100, so yes
2   thread 2: checks balance[a] >= 80      it is still 100, so yes
3   thread 1: balance[a] = 100 − 80        a = 20
4   thread 2: balance[a] = 20 − 80         a = −60       below zero
```

Each thread did what the code says, and the result breaks the rule. The cause: the check at line 2 was
made on a value that line 3 then changed. A check and the write that depends on it must not be separated
by another thread. Even the single line `balance[from] -= amount` is three steps for the machine: read
the balance, subtract, write it back. Two threads can mix those steps and lose one of the subtractions.

So some lock is needed. A **lock** is an object that only one thread can hold at a time. A thread that
asks for a lock which another thread holds waits until it is released.

### Step 2: version 1, one lock for everything

The interviewer asks for something correct and simple first. So use a single lock, called `big`, for all
balances. `transfer` and `total` both take it. `with big:` means: take the lock, run the indented lines,
and release the lock on every way out of them.

```
big = Mutex()                 # one lock for all balances

transfer(from, to, amount):
    with big:
        if from == to: return OK
        if balance[from] < amount: return INSUFFICIENT
        balance[from] -= amount
        balance[to]   += amount
        return OK

total():
    with big:
        return the sum of all balances
```

**Why it is correct.** Only one thread can be inside the lock at any moment. So every transfer runs
completely before or completely after every other transfer, and no thread ever sees a transfer half
done. `total` runs between two transfers, so it sums a state that really existed.

Say that it is correct, and then say what is wrong with it:

- There are 64 threads and a million accounts. Two transfers almost never touch the same account, and
  still only one of them can run at a time.
- `total` adds up a million balances while it holds the lock. Every transfer waits for all of that time.

### Step 3: version 2, one lock per account, always taken in the same order

**The idea.** A transfer touches exactly two accounts. So give every account its own lock, and let a
transfer take only the locks of its two accounts. Transfers on other accounts then run at the same time.

**The problem this creates.** A transfer needs two locks, and it has to take them one after the other.
Two transfers between the same pair of accounts, in opposite directions, can each get one lock and then
wait for the other:

```
1   T1: transfer(a, b) locks a
2   T2: transfer(b, a) locks b
3   T1: wants b. T2 holds it, so T1 waits
4   T2: wants a. T1 holds it, so T2 waits        each waits for the other, forever
```

This is a **deadlock**: a group of threads in which each one waits for a lock that another one holds, so
none of them can ever continue.

**The fix.** Every transfer takes its two locks in the same order: the account with the smaller id first.
In the example, T2 would also ask for `a` first. It would wait there, and while it waits it holds
nothing, so T1 can finish.

**Why this always works.** With this rule, a thread that waits for a lock holds only locks with smaller
ids. For a deadlock, the waiting must go round in a circle. Somewhere in that circle a thread would have
to hold a larger id while it waits for a smaller one, and the rule forbids exactly that. A rule like this
is called a **global lock order**.

The rule is possible here because a transfer knows both of its accounts before it takes any lock. In
round 02 a transaction did not know its keys in advance, so this fix was not available there.

### Step 4: the check and the debit under the same locks, and the locks released on every path

**The check.** Step 1 showed what happens when the balance check and the debit are separated. In version
2 both happen while the thread holds the lock of the `from` account. Nobody can change that balance
between the check and the debit. Trace 3 shows it with numbers.

**The release.** The code has several ways out: the transfer succeeds, the balance is too low, or
something raises an error. If one of these paths left without releasing the two locks, both accounts
would stay locked forever, and every later transfer on them would wait forever. So the release is written
once, in a block that runs on every way out. In the pseudocode this is the `finally` block. The locks are
released in the reverse order of taking them. That is a habit, and it does not affect correctness.

### Step 5: a call that is sent twice

**The problem.** A caller sends a transfer and gets no answer in time, for example because the thread was
slow. The caller does not know whether the money moved, so it sends the same transfer again. If the first
call did succeed, the money now moves twice.

**The fix.** The caller makes up an id for each transfer that it wants, and sends that id with every
attempt. This is the **request id**. The store keeps a table, `done`, that maps a request id to the
result of that request. A transfer first looks up its id. If the id is there, the request was already
handled: return the stored result and move nothing. If it is not there, do the transfer and store the
result under the id.

**Why the lookup must be inside the account locks.** Suppose that it were outside. Two threads arrive
with the same id. Both look in `done` and find nothing. Both then do the transfer, and the money moves
twice. Inside the locks this cannot happen. Two calls with the same id name the same two accounts, so
they need the same two locks, and one of them runs completely before the other. The second one finds the
id in `done`.

**`done` needs protection of its own.** Transfers on other accounts run at the same time, and they also
write into `done`. An ordinary hash table breaks when two threads change it at once. So `done` gets a
small lock of its own that is held just for one lookup or one insert, or it is a hash table that is built
for use by several threads. The account locks keep two calls with the same id apart. The small lock only
keeps the table itself intact.

### Step 6: the whole pseudocode of transfer

`lock(x)` takes the lock of account `x`, and `unlock(x)` releases it. `done` is the table of step 5.

```
transfer(from, to, amount, request_id):
    if from == to: return OK                    # a transfer to the same account does nothing
    first  = the one of (from, to) with the smaller id
    second = the other one
    lock(first)                                 # always the smaller id first: no deadlock (step 3)
    lock(second)
    try:
        if request_id in done:                  # this request was handled before (step 5)
            return done[request_id]             # the same answer as the first time. No money moves
        if balance[from] < amount:              # the check ...
            result = INSUFFICIENT
        else:
            balance[from] -= amount             # ... and the debit, under the same locks (step 4)
            balance[to]   += amount
            result = OK
        done[request_id] = result               # remember the answer before the locks are released
        return result
    finally:                                    # runs on every way out, also on a return or an error
        unlock(second)
        unlock(first)
```

A transfer is all or nothing here. Either both balance lines run, or neither does, and no other thread
can look at the two accounts in between.

Keep talking while you write. Say which problem each line solves. If the interviewer gives a hint, use it
at once and say what it changes.

### Step 7: total()

**The wrong way.** The first idea is to walk over all accounts and add them up without any lock. A
transfer that runs during the walk can move money from an account that the walk has not reached yet into
an account that it has already passed. That money is then counted in neither place. `a = 100` and
`b = 100`:

```
1   total:    reads a = 100
2   transfer: moves 50 from b to a        now a = 150, b = 50
3   total:    reads b = 50
4   total:    returns 150                 the true sum is 200 at every moment
```

In the other direction the money is counted twice: `total` reads `a = 100`, a transfer moves 50 from `a`
to `b`, and `total` reads `b = 150` and returns 250. Have this trace ready, with numbers.

A correct `total` must read all balances as they were at one single moment. There are three ways to get
that.

**Way A: lock every account.** `total` takes the lock of every account, in order of account id, then adds
up the balances, then releases all the locks. It takes them in id order because that is the same global
order as the transfers use, so no deadlock is possible. It must hold all of them until the sum is
finished. If it released each lock right after reading that account, it would be the wrong way again.
The result is exact. The cost: a million lock operations, and by the end every transfer in the system is
stopped.

**Way B: one extra lock with two modes.** A **readers-writer lock** can be held in two ways. Many threads
can hold it in *shared* mode at the same time. Only one thread can hold it in *exclusive* mode, and then
nobody else holds it at all. Every `transfer` takes it in shared mode, in addition to its two account
locks. `total` takes it in exclusive mode.

```
rw = ReadersWriterLock()

transfer(from, to, amount, request_id):
    with rw held in shared mode:           # many transfers can be in here together
        ... the code of step 6 ...

total():
    with rw held in exclusive mode:        # waits until no transfer is inside, and keeps new ones out
        return the sum of all balances
```

The names are misleading here. The transfers take the shared side although they write, because they may
run next to each other. `total` takes the exclusive side although it only reads, because it must run
alone. While `total` holds the lock, no transfer is in progress, so the balances are those of a single
moment. The cost: `total` first waits until the transfers that are running have finished, and then all
transfers wait while a million balances are added up. One more point: if new transfers kept getting in
while `total` waits, `total` could wait forever. So the lock must let no new transfer in once `total` is
waiting.

**Way C: read old values.** Keep, for every balance, its recent old values, each labelled with the number
of the transfer that wrote it. `total` picks a point in that numbering and reads, for every account, the
value as it was at that point. It takes no lock that a transfer needs, so it never stops a transfer. The
result is the true sum at a moment slightly in the past, and the interviewer said that this is allowed.
The cost is more memory and more code. A frozen picture like this is called a **snapshot**, and round 04
builds it.

**Which one to offer.** Give B as the answer, because it is a few lines and its correctness is easy to
explain. Name C as the choice when transfers must never be stopped. A is the simplest to describe and the
most expensive to run.

## Traces to do by hand

**Trace 1: the deadlock, and the same calls with the lock order.**

```
Without an order:
1   T1: transfer(a, b)     locks a
2   T2: transfer(b, a)     locks b
3   T1: wants b            T2 holds b, so T1 waits for T2
4   T2: wants a            T1 holds a, so T2 waits for T1.   Neither can continue

With "smaller id first", and a < b:
1   T1: transfer(a, b)     locks a
2   T2: transfer(b, a)     wants a first.   T1 holds a, so T2 waits.   T2 holds nothing
3   T1:                    locks b, moves the money, unlocks b, unlocks a
4   T2:                    locks a, locks b, moves the money, unlocks b, unlocks a
```

It shows that the order rule removes the circle: the waiting thread holds no lock that the other needs.
The file `diagram.excalidraw` in this folder draws both halves.

**Trace 2: a total without locks returns a sum that never existed.** This is the trace in step 7:
`total` reads `a = 100`, a transfer moves 50 from `b` to `a`, `total` reads `b = 50` and returns 150. The
true sum is 200 at every moment.

**Trace 3: two transfers of 80 out of an account that holds 100.** `a = 100`. Thread 1 runs
`transfer(a, b, 80)`, and thread 2 runs `transfer(a, c, 80)`. The ids are in the order a, b, c.

```
1   thread 1: locks a, locks b
2   thread 2: wants a            thread 1 holds a, so thread 2 waits
3   thread 1: checks 100 >= 80   yes.   a = 20, b gets 80.   result OK
4   thread 1: unlocks b, unlocks a
5   thread 2: locks a, locks c
6   thread 2: checks 20 >= 80    no.   result INSUFFICIENT.   nothing moves
7   thread 2: unlocks c, unlocks a
```

It shows that the second check sees the balance after the first debit, because the check and the debit
are under the same lock. Compare it with the trace in step 1, where `a` went to −60.

**Trace 4: the same call twice.** Two threads both run `transfer(a, b, 30, request_id = 7)`. `a = 100`.

```
1   thread 1: locks a, locks b
2   thread 2: wants a                  thread 1 holds a, so thread 2 waits
3   thread 1: 7 is not in done.   a = 70, b gets 30.   done[7] = OK.   returns OK
4   thread 1: unlocks b, unlocks a
5   thread 2: locks a, locks b
6   thread 2: 7 is in done             returns done[7] = OK.   no money moves
7   thread 2: unlocks b, unlocks a
```

It shows exactly one debit, and both callers get the answer OK.

## Follow-ups

Questions that the interviewer may ask next, each with the reasoning.

- **"Account a lives on one machine and account b on another."** Now there is no lock that both machines
  share, and one machine can crash between the debit and the credit. The transfer still has to happen on
  both machines or on neither. The classic answer is **two-phase commit**. One process, the
  **coordinator**, runs the transfer in two phases. In phase 1 it asks both machines to *prepare*. A
  machine that prepares checks the balance, locks the account, and writes the intended change to its
  disk, so that it can still carry it out after a restart. Then it answers "prepared". That answer is a
  promise. In phase 2, if both machines are prepared, the coordinator tells both to *commit*, and they
  apply the change and unlock. If one of them said no, the coordinator tells both to abort. (Do not
  confuse this with two-phase locking from round 02. The names are similar, and the ideas are
  different.)
- **"The coordinator dies right after both machines said 'prepared'."** This is the weak point of
  two-phase commit. Each machine has promised, and neither knows the decision. Neither may decide alone:
  if one aborted and the other later committed, money would be created or destroyed. So both keep their
  account locked and wait until the coordinator is back and tells them the outcome. Until then no other
  transfer can use those two accounts.
- **"Is there a way without locks across machines?"** Yes, a **saga**. A saga is a sequence of steps that
  are each complete on one machine, together with an undo step for each of them. Here: debit on machine
  1, with the request id. Then credit on machine 2, with the same id. Each step is repeated until it
  succeeds, and the request id makes the repeats harmless. If the credit can never happen, for example
  because account `b` was closed, the saga runs the undo step: it credits the amount back on machine 1.
  The undo step is called a *compensating* step. What a saga gives up: between the debit and the credit,
  the money is in neither balance, so the sum of the balances is too low for a moment. `total` has to add
  the amounts that are on their way, and for that the system keeps a record of transfers in progress.
- **"The table of request ids grows forever."** Every request adds an entry. But a caller repeats a
  request only for a limited time. So store the time with each entry, and delete entries that are older
  than the longest time for which a caller may still retry.
- **"A million locks is a lot of memory."** Use fewer locks than accounts. Keep 1,024 locks, and let
  account `x` use lock number `x mod 1,024`. This is called **lock striping**, and each of the 1,024
  locks is a stripe. Sometimes two transfers on different accounts now share a lock and wait for each
  other without need, but with 1,024 stripes and 64 threads that is rare. The order rule becomes: take
  the stripe with the smaller number first. If both accounts fall on the same stripe, take that lock
  once. Taking it twice would make the thread wait for itself.
- **"Where does the request id appear in the design rounds?"** In the question "a worker finished the job
  and died before it could report". The work was done, the caller cannot know that, and so the work is
  done again. The answer has the same shape as step 5: the effect carries an id, so that a repeat changes
  nothing.

## Curveballs

The mock tool asks these during the round. The number in brackets is the minute. Model answers follow in
the next section.

- [8] Start as simple as you can. I want something correct on the board first.
- [15] Two threads: transfer a to b, and transfer b to a. Go.
- [22] total walks the accounts while transfers run. Show me a wrong answer.
- [28] The caller timed out and sent the same transfer again.
- [34] Account a lives on one machine and account b on another.
- [40] The coordinator dies right after both machines said "prepared".

## Answers to the curveballs

**"Start as simple as you can. I want something correct on the board first."** Write version 1: one lock
that `transfer` and `total` both take. Say why it is correct: only one thread is inside at a time, so
every transfer is completely before or completely after every other one. Then name its two weaknesses and
move on. (Step 2.)

**"Two threads: transfer a to b, and transfer b to a. Go."** With one lock per account and no order, the
first thread locks `a`, the second locks `b`, and each waits for the other's lock forever. That is a
deadlock. The fix is to always lock the account with the smaller id first. Then both ask for `a` first,
and the one that waits holds nothing. (Step 3 and trace 1.)

**"total walks the accounts while transfers run. Show me a wrong answer."** `a = 100` and `b = 100`.
`total` reads `a = 100`. A transfer moves 50 from `b` to `a`. `total` reads `b = 50` and returns 150,
while the true sum is 200 at every moment. Then give a correct design: the readers-writer lock, or a
snapshot. (Step 7.)

**"The caller timed out and sent the same transfer again."** Every transfer carries a request id that the
caller chose. The result of each request is stored under its id. A repeated call finds its id, returns
the stored result, and moves no money. The lookup and the insert happen inside the account locks, so two
calls with the same id cannot both get past the lookup. (Step 5 and trace 4.)

**"Account a lives on one machine and account b on another."** There is no shared lock any more. Describe
two-phase commit: a coordinator asks both machines to prepare, and each one checks, locks and writes its
intent to disk. Then the coordinator tells both to commit. Offer a saga as the alternative: a debit and
then a credit with the same request id, and a credit back if the second step can never happen. Say what
the saga gives up: the sum is too low while money is on its way. (First and third follow-up.)

**"The coordinator dies right after both machines said 'prepared'."** Both machines are stuck. Each has
promised and neither knows the decision, so each keeps its account locked until the coordinator returns.
This blocking is the known weakness of two-phase commit, and it is the reason to consider a saga. (Second
follow-up.)

## Rubric

After the round, the mock tool asks you about these one by one. Answer yes only for what you said aloud
or drew.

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
