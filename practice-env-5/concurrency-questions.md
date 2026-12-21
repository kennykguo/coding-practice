# Spoken questions for the systems round

Reports say that operating-system and concurrency questions come after the code (threads, locks, memory).
Cover the answer, say yours aloud, then compare. Each answer here is 2 to 4 sentences: that is the right
length in the session too.

## Threads and processes

**Process and thread: what is the difference?**
A process has its own address space, file table and one or more threads. Threads of one process share the
heap, the globals and the open files; each thread has its own stack, registers and program counter. A thread
is cheaper to create and to switch, but one bad thread can damage the data of all the others.

**What happens in a context switch? Why does it cost time?**
The kernel saves the registers of the running thread and loads those of the next one. Between processes it
also changes the page table. The direct cost is small; the larger cost is cold caches and a cold TLB.

**When do threads make a program faster, and when not?**
They help when the work waits (disk, network, sleep) or when there are free cores and the work is
independent. They do not help when all threads need the same lock, or when the work is serial by nature.
In CPython, threads do not speed up pure Python computation because of the global interpreter lock; use
processes, or a library that releases the lock (NumPy, I/O).

**What is the global interpreter lock? Do you still need locks in Python?**
It is one lock that lets one thread at a time run Python bytecode. You still need locks: a switch can come
between any two bytecodes, so "read, change, write" on shared data is still a race.

## Races and locks

**What is a race condition? A data race?**
A race condition: the result depends on the order in which threads run. A data race: two threads use the
same memory at the same time, one of them writes, and there is no synchronization. `count += 1` from two
threads is the standard example: both read 5, both write 6.

**What is a critical section?**
Code that uses shared state and must not run in two threads at the same time. Keep it short, and never
block or call unknown code (a callback) inside it.

**Mutex, semaphore, condition variable: when do you use each?**
A mutex gives exclusive access; the thread that locks it unlocks it. A semaphore is a counter of permits;
any thread can release it, so it is good for "at most N at a time" and for signals between threads. A
condition variable lets a thread sleep until a condition on shared state is true; it always works with a
mutex and a `while` loop.

**Why is `wait()` in a `while` loop?**
Because the condition can be false again when the thread runs: another thread took the item first,
`notify_all` woke more threads than there are items, or the wake-up was spurious. The loop checks the
condition again with the lock held.

**Why does `wait()` release the lock? What is a lost wake-up?**
If the waiter kept the lock, no thread could change the state. Release-and-sleep is atomic, so a notify
cannot come between the check and the sleep. A lost wake-up happens when the check and the sleep are not
atomic (for example, a flag that is checked without the lock): the notify arrives first and the thread
sleeps forever.

**`notify` or `notify_all`?**
`notify` when all waiters wait for the same condition and one of them can use the change. `notify_all` when
waiters wait for different conditions on the same variable, or when the state change lets many continue
(close, shutdown). `notify_all` is always safe with a `while` loop; it is only slower.

**Spinlock and mutex?**
A spinlock loops until the lock is free: no sleep, no context switch. It is good only for very short
critical sections on a multicore machine. A mutex puts the thread to sleep, which costs a switch but does
not burn a core.

**What is a readers-writer lock? What is the risk?**
Many readers can hold it together; a writer holds it alone. It helps when reads are frequent and long.
The risk is starvation: a stream of readers can keep a writer out, so most designs give waiting writers
priority.

**What is an atomic operation? What is compare-and-swap?**
An operation that other threads see as not started or as complete. Compare-and-swap writes a new value only
if the current value is the expected one, in one step. Lock-free code reads, computes, and tries the swap in
a loop.

## Deadlock

**What are the four conditions for a deadlock?**
Mutual exclusion, hold and wait, no preemption, and a circular wait. Remove one and there is no deadlock.

**How do you prevent a deadlock in practice?**
Take locks in one fixed order everywhere. Hold one lock at a time where you can. Do not call a callback or
block with a lock held. Use a timeout on the lock as a last line of defence.

**Deadlock, livelock, starvation?**
Deadlock: threads wait for each other and none runs. Livelock: threads run and react to each other but make
no progress. Starvation: one thread never gets the resource because others always get it first.

**What is priority inversion?**
A low-priority thread holds a lock that a high-priority thread needs, and a medium-priority thread keeps the
low one from running. The fix is priority inheritance: the lock holder runs at the priority of the waiter.

## Memory

**Stack and heap?**
The stack holds the frames of the calls of one thread: fast, fixed order, freed on return. The heap holds
objects with any lifetime; allocation is slower and the program (or a collector) must free them. Each thread
has its own stack; all threads share the heap.

**What is virtual memory? What is a page fault?**
Each process sees its own address space. The page table maps virtual pages to physical frames, and the TLB
caches that mapping. A page fault happens when a page is not mapped: the kernel loads it (or stops the
process if the address is not valid).

**How does Python manage memory?**
Each object has a reference count and is freed when the count is 0. A cycle collector finds groups of
objects that only refer to each other. A leak in Python is usually a reference that is still alive: a global
list, a cache with no limit, a callback that was never removed.

**What is a memory leak? A dangling pointer? A double free?** (C and C++)
A leak: memory that is allocated and never freed. A dangling pointer: a pointer to memory that was already
freed. A double free: `free` two times on one pointer. In C++, `unique_ptr` (one owner) and `shared_ptr`
(counted owners) prevent most of these.

**What is false sharing?**
Two threads write different variables that are on the same cache line. The line moves between the cores on
each write, and the program is slow although no data is shared. The fix is padding or separate allocations.

## About your own code

Have an answer ready for each of these, for each problem that you wrote:

1. Which state is shared, and which lock guards it?
2. Where can each thread block, and what wakes it up?
3. What happens at shutdown? Can a thread stay blocked forever?
4. What is held while the user's code or a slow call runs?
5. What is the first thing that breaks with 1,000 threads or 1,000,000 items?
6. How do you test it? (Many threads and many repeats, a fake slow dependency, a timeout around each test,
   and a thread sanitizer in C++.)
