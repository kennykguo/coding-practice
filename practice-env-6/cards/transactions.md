Q: Define serializable in one sentence.
A: The result equals the result of running the committed transactions one at a time, in some order.

Q: Serializable and strict serializable: what is the difference?
A: Serializable allows any serial order. Strict also respects real time: if T1 commits before T2 begins,
T1 comes first in the order.

Q: How do you test whether a schedule is serializable?
A: Draw an edge T1 → T2 for each pair of operations on the same item where T1's comes first and at least
one is a write. Serializable if the graph has no cycle.

Q: What is a dirty read?
A: Reading a value that another transaction wrote and has not committed. If that one rolls back, you used
a value that never existed.

Q: What is a lost update? Give the example.
A: Two transactions read the same value, both compute from it, both write. One write is overwritten.
Counter at 10: both read 10, both write 11.

Q: What is write skew? Give the example.
A: Two transactions read the same items, then write different items. Each is valid alone, together they
break a rule. Two doctors on call: each sees two on call and goes off call.

Q: What does snapshot isolation stop, and what does it allow?
A: Stops dirty reads, non-repeatable reads, lost updates. Allows write skew. It is not serializable.

Q: What does read committed still allow?
A: Non-repeatable reads, lost updates, phantoms, write skew.

Q: Name four ways to implement serializable.
A: Run one at a time. Strict two-phase locking. Optimistic validation at commit. Serializable snapshot isolation.

Q: What are the two phases of two-phase locking, and what does "strict" add?
A: A growing phase that only takes locks, then a shrinking phase that only releases. Strict: hold all
locks until commit or abort, which stops dirty reads and cascading aborts.

Q: Four ways to handle deadlock.
A: Take locks in one global order. Timeout and retry. Detect a cycle in the wait-for graph and abort one.
Timestamps: wait-die or wound-wait.

Q: Optimistic concurrency control: what happens at commit?
A: Under one short lock: check that every key that was read still has the version that was seen. If so,
apply the writes and raise the versions. If not, abort and retry.

Q: Why is optimistic validation serializable, and in what order?
A: Validation and apply are one step, so a committed transaction saw exactly the state at its commit
instant. The order is the commit order.

Q: MVCC: how does a read choose a version?
A: Its own buffered write, else the newest version with commit timestamp at or below the transaction's
start timestamp.

Q: MVCC: what does "first committer wins" check?
A: At commit, for each key written: if a version newer than my start timestamp exists, abort.

Q: When can an old version be removed?
A: When no active transaction can read it: keep, per key, the newest version at or below the oldest active
start timestamp, and everything newer.

Q: When is optimistic the wrong choice?
A: When conflicts are common. Retries waste more work than waiting, and long transactions starve.

Q: What is a phantom, and what stops it?
A: A row that appears in a repeated query on a condition, because another transaction inserted it.
Stopped by range locks, a table lock, or serializable validation of the condition.

Q: Three ways to fix write skew under snapshot isolation.
A: Validate the read set at commit. Make both write a shared item (or lock the rows read). Serializable
snapshot isolation.

Q: What is two-phase commit, and its weakness?
A: Coordinator asks all participants to prepare (durably promise), then tells all to commit. If the
coordinator dies after prepare, participants are blocked holding locks.
