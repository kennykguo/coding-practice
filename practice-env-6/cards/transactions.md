Q: What does "serializable" mean? Say it in one sentence.
A: The result is the same as if the committed transactions had run one at a time, in some order. "Some
order" means any order: the store does not promise which one.

Q: What does strict serializable add to serializable?
A: Serializable allows any one-at-a-time order. Strict serializable also respects the clock: if one
transaction finished before another one began, it comes first in the order.

Q: Two transactions overlap. How do you check by hand whether the result is serializable?
A: Find every pair of operations from different transactions on the same key where at least one is a
write. In each pair, the transaction whose operation came first must come first in the order, so draw an
arrow from it to the other one. If the arrows form a loop, no order fits, and the result is not
serializable.

Q: What is a dirty read, and why is it harmful?
A: A transaction reads a value that another transaction has written but not committed. If that other
transaction rolls back, the reader has used a value that officially never existed.

Q: What is a lost update? Give the smallest example.
A: Two transactions read the same value, and each writes a new value computed from what it read. The
second write replaces the first one without ever having seen it. Example: a counter is 10, both read 10,
both write 11, and one of the two additions is gone.

Q: What is write skew? Give the example.
A: Two transactions read the same data, each makes a decision from it, and then they write different
keys. Each write is fine alone, but together they break a rule. Example: two doctors are on call. Each
transaction sees "2 on call" and takes one doctor off call. Nobody is left.

Q: What does snapshot isolation prevent, and what does it still allow?
A: Under snapshot isolation every transaction reads from a frozen picture of the store, taken when the
transaction began. That prevents dirty reads, non-repeatable reads and lost updates. It still allows
write skew, so it is not serializable.

Q: What does the isolation level "read committed" still allow?
A: Read committed promises only that you never read uncommitted data. A value can still change between
two reads inside one transaction, which is a non-repeatable read. Lost updates, phantoms and write skew
are possible too.

Q: Name four ways to build a serializable store, simplest first.
A: One lock for the whole store, so that transactions really run one at a time. One lock per key, held
until the transaction ends (strict two-phase locking). No locks, with a check at commit that nothing the
transaction read has changed (optimistic). Snapshots plus a check for the dangerous pattern
(serializable snapshot isolation).

Q: What are the two phases of two-phase locking, and what does "strict" add?
A: In the first phase a transaction only takes locks. In the second it only releases them. It never takes
a lock after it has released one. Strict means that it holds every lock until commit or rollback. Then
nobody can read a value before it is committed.

Q: What is a deadlock, and what are four ways to handle it?
A: Transactions wait for each other's locks in a loop, so none of them can continue. One: everyone takes
locks in the same fixed order, so no loop can form. Two: a transaction that waits too long gives up and
retries. Three: the store records who waits for whom and aborts one transaction when that forms a loop.
Four: age rules that allow waiting in one direction only (wait-die and wound-wait).

Q: In the optimistic design, what happens at commit?
A: While it runs, the transaction notes the version number of every key it reads and keeps its writes in
a private buffer. At commit, under one short lock, it checks that every key it read still has the version
it saw. If so, it applies its writes and raises those versions. If not, it fails, and the client runs it
again from the start.

Q: Why is the optimistic design serializable, and what is the order?
A: The check and the write are one indivisible step. If the check passes, nothing that the transaction
read has changed. So the result is the same as if the whole transaction had run at the instant of its
commit. The order is the order of the commits.

Q: A store keeps several versions of every key. How does a read choose one?
A: The transaction first looks in its own buffered writes. Otherwise it takes the newest version that was
committed at or before the moment the transaction began. Everything committed later is ignored.

Q: What does "first committer wins" check, and which problem does it solve?
A: At commit, for every key that the transaction wrote, it asks: has someone else committed a newer
version of this key since I began? If so, the transaction fails and is retried. This catches the lost
update, where two transactions write the same key starting from the same old value.

Q: In a store with several versions per key, when can an old version be removed?
A: When no open transaction can read it any more. Take the oldest start time among the open
transactions. For each key, keep the newest version at or before that time and everything newer. Remove
the rest.

Q: When is the optimistic design the wrong choice?
A: When conflicts are common. Transactions then fail and are redone again and again, which wastes more
work than waiting for a lock would. A long transaction may never get through.

Q: What is a phantom, and what prevents it?
A: A transaction asks the same question about many rows twice, for example a count. It gets two answers,
because another transaction inserted a matching row in between. Locks on the rows that were read do not
help, since the new row did not exist yet. It takes a lock on the whole range or table, or a check at
commit that the answer to the question is unchanged.

Q: Name three ways to fix write skew under snapshot isolation.
A: One: at commit, check the keys that the transaction read, not only the keys it wrote. Two: make both
transactions write one common key, or lock the rows they read, so that the existing check catches them.
Three: serializable snapshot isolation, where the store itself detects the dangerous pattern and aborts
one of the transactions.

Q: What is two-phase commit, and what is its weakness?
A: It makes one transaction commit on several machines, on all of them or on none. A coordinator first
asks every machine to prepare, which means to promise durably that it is able to commit. When all have
promised, the coordinator tells all of them to commit. The weakness: if the coordinator dies after the
promises, the machines must wait with their locks held, because they may neither commit nor give up on
their own.

Q: The store is in memory and the process crashes. How do you keep committed data?
A: Keep a file that only grows, called a write-ahead log. On commit, add one record with the
transaction's writes to the end of the file, force it onto the disk, then change the store in memory,
and only then answer OK. After a crash, rebuild the store by reading the file from the start.

Q: After a crash, the last record in the log is only half written. What do you do with it?
A: Ignore it. Every record carries a checksum, a small number computed from its bytes, and a half-written
record does not match its checksum. Ignoring it is correct: that commit never answered OK, so no client
was promised anything.

Q: Forcing the log onto the disk on every commit is slow. What are the two choices?
A: One: let commits that arrive close together share a single disk write, and answer each of them only
after it. This is called group commit, and nothing promised can be lost. Two: answer before the disk
write. That is faster, but a crash loses the commits of the last few milliseconds.

Q: Without locks, which conflicts must a transaction detect at commit?
A: Every key has a version number that goes up on each committed write. The transaction remembers the
version of each key it read. At commit it checks, under one short lock, that those versions are
unchanged. Checking only the keys it wrote is not enough: a lost update would pass.
