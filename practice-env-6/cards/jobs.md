Q: Name the five parts of a job system and say what each one is for.
A: The API takes requests from clients and runs no jobs itself. The job store is a database with one row
per job, and that row is the truth about the job. The workers are the machines that run the jobs. The
reaper is a background process that finds jobs whose worker has died and makes them available again. The
object store holds the large files: output, logs and saved progress.

Q: A worker finishes a job and dies before it reports. What happens, and why is that safe?
A: The row still says RUNNING. The worker's claim on the job expires, and another worker runs the job
again. So a job may be executed more than once, which is called at-least-once execution. It is safe
because a second run changes nothing: each attempt writes into its own folder, only one attempt can
record the result, and calls to other services carry an id that is the same in every attempt.

Q: What is a lease, and why is it not enough?
A: A lease is a claim on a job that expires unless the worker keeps extending it with regular "still
alive" messages, the heartbeats. It lets the system notice a dead worker. But a worker that was only
paused can wake up after its lease has expired and still write, because it does not know that the lease
is over. So every write needs a second check.

Q: What is a fencing token?
A: A number that goes up each time a job is handed to a worker. Here it is the attempt number. Every
write by a worker has that number in its condition. A worker that was replaced holds an old number, so
its write changes nothing.

Q: Two workers ask for work at the same moment. How do you keep them from taking the same job?
A: Taking a job is a single write with a condition: set the state to RUNNING where the state is still
PENDING. The database runs it as one indivisible step. The first worker changes the row. The second one
changes nothing, and so it knows that it lost.

Q: A client sends the same submit twice because the first answer got lost. How do you avoid two jobs?
A: The client makes up an id for the request and sends it with both tries. The job store accepts each
such id only once. The second insert is refused, and the API returns the id of the job that already
exists. That id is called an idempotency key.

Q: Should workers pull jobs, or should a scheduler push jobs to them? Why?
A: Pull by default, which means that each worker asks for work. A full worker simply does not ask, a dead
worker stops asking, and nobody needs to connect to the workers. To avoid a delay, the worker's question
is held open until a job arrives, which is called a long-poll. Push is better when it matters which
machine gets a job, for example with GPUs.

Q: Can a job be executed exactly once?
A: No. The system cannot tell a worker that died just before the end from one that died just after it,
so it has to run the job again. What can be built is at-least-once execution with effects that are safe
to repeat. The result is then the same as if the job had run once.

Q: Do you put a queue between the API and the workers?
A: Not at first. Workers claim rows straight from the database, so there is one system with one truth. A
separate queue is for much higher rates. Even then a message is only a hint that a job may be ready. The
worker still claims the job on the database, so a duplicate or outdated message does no harm.

Q: Which failures do you retry, and how?
A: Retry the failures that may go away by themselves: a timeout, "too many requests", a service that is
briefly down, a worker that died. Wait longer before each retry, add a random amount to each wait, and
stop after a fixed number of attempts. A failure that will happen again every time, such as bad input or
an error in the job's own code, fails the job at once.

Q: What is a poison job, and how do you contain it?
A: A job that crashes every worker that runs it, for example by using all the memory. The worker dies
before it can report a failure, so counting reported failures would never stop the job. Count the attempt
at the moment the job is claimed, and set the job to FAILED after a limit.

Q: In a worker, the thread that does the work hangs, but the heartbeat thread keeps running. How is that noticed?
A: The heartbeat alone would say "alive" forever. So every heartbeat also carries a progress counter that
the work thread increases as it advances. If the counter stands still for longer than the time allowed
for one step, the system treats the job as stuck.

Q: A worker is told to shut down, for example for a deploy. What does it do?
A: It stops asking for new jobs. It lets its running jobs save their progress. It gives back its claims at
once, so that those jobs do not have to wait until the claims expire. Then it exits.

Q: A job runs for hours. How does the client learn its status?
A: The submit returns a job id at once, and the client asks for the status with that id. The usual way is
a question that the server holds open until something changes (long-poll). The other ways are plain
repeated asking, a stream for live logs in which the client says from which position it continues, and a
call from the system to a URL of the client when the job ends (webhook).

Q: The load grows 100 times. What breaks first, and what do you do?
A: The writes to the job store, and most of those are heartbeats: every running job writes every 10
seconds. Three fixes: send heartbeats less often, keep them in memory and write to the database only now
and then, or split the jobs over several databases.

Q: The reaper dies. What happens to the jobs?
A: Jobs that are running continue. But nobody notices expired claims any more, and nothing is retried. A
standby copy of the reaper takes over. Only one copy may be active, which the copies settle with a lease
of their own. The new active copy then scans the job store.

Q: A worker cannot reach the rest of the system any more. What should it do?
A: Once it has been unable to extend its claim for longer than the claim lasts, it has to assume that the
job was given to another worker. So it stops the job by itself.

Q: What tells you to add more workers?
A: The age of the oldest job that is still waiting, because it shows whether users are waiting. The
number of waiting jobs is a second such signal. CPU load is not: it only shows how busy the existing
workers are.

Q: What is durable execution?
A: A ready-made engine for long-running work. You write the job as ordinary code that consists of steps,
and the engine records the result of every finished step. After a crash it starts the same code on
another machine, feeds it the recorded results, and continues at the next step.

Q: A job runs 6 hours and fails in hour 5. How do you avoid starting from zero?
A: The job saves its progress every few minutes to the object store, and the job's row holds the path.
Such a save is called a checkpoint. The next attempt loads the last checkpoint and continues from there.

Q: One team submits 50,000 jobs. How do you keep the other teams from waiting for hours?
A: Do not hand out jobs in the order in which they arrived. Take the next job from each team in turn,
which is called round-robin. And limit how many jobs one team may have running at the same time.

Q: Some jobs must run every night. What do you add, and how do you avoid creating a run twice?
A: A table with one row per schedule, holding the rule and the next run time. A loop inserts a job when
that time has passed and moves the time forward, in one transaction. The job's idempotency key is the
schedule id plus the planned time, so a second loop or a restart cannot create the same run again.

Q: The scheduling loop was down for three hours. What happens to the runs that were missed?
A: There are three possible rules: run once now, run every missed time, or skip. The right one depends on
the job, so it is a field of the schedule. "Run once now" is the usual default: a job that refreshes
every 5 minutes should run once, not 36 times.

Q: The queue in front of the workers loses all its messages. How do you recover?
A: Nothing is lost, because a job is accepted when its row is written to the database, before the API
answers. A message is only a hint. A sweeper reads all waiting rows and sends a new message for each. A
message sent twice is harmless, because the worker must still win the claim on the database.

Q: The system was down for an hour and thousands of jobs are waiting. What keeps it from falling over?
A: Workers pull jobs and claim only as many as they have free slots, so they cannot be flooded. Retries
come back at different times because of the random extra wait. The fairness rule still takes each team
in turn. And the number of workers follows the age of the oldest waiting job.

Q: How do you release new worker code while jobs of several hours are running?
A: A worker that must shut down stops claiming. It does not wait hours for its jobs: each job saves a
checkpoint and is set back to waiting, and another worker continues it. Workers are replaced a few at a
time. A checkpoint carries a format version, because new code must read what old code wrote.

Q: A job needs something that the claiming worker does not have, such as a GPU. What do you do?
A: The job row says what the job needs, and a worker says what it has when it claims, so the claim only
matches jobs that fit. A job that fits no worker would wait forever, so a job that waits too long with
no matching worker raises an alarm.
