# Key: Dataset versions

Diagram: [diagram.excalidraw](diagram.excalidraw). Open it after your attempt and compare it with your own drawing.

This key is a model answer, written in the order of the 45 minutes. Every design decision comes after the
problem that forces it, so you can follow the reasoning without knowing the answer in advance.
`notes/03-data-pipeline.md` builds the same ideas more slowly. The section numbers in brackets point there.

## Clarify

The mock tool reads this list, so its format is fixed. Each line is: words that may appear in your
question | what the interviewer answers.

- scale, size, how big, volume | About 2 billion records, 4 TB. Roughly 1 percent is new or changed each night.
- step, stage, what do | Parse, normalize, deduplicate, language detection, a quality score from a model on our own GPUs, filter, tokenize, pack into training files.
- slow, expensive, bottleneck, gpu | The quality model is the slow step: 20 GPUs, about 5,000 records per second in total.
- change, experiment, variant, which step | Mostly they change the filter rules or the tokenizer. Sometimes the quality model.
- different, reproduc, same build, why | Nobody knows why. Maybe code versions, maybe a source changed during the run.
- researcher, user, how many | About 40 researchers, a few variants each per week.
- storage, cost, keep, retain | Storage is cheap compared with GPU time and people's time. Not free.
- consume, training, read, format | Training jobs read packed files by dataset name and version.
- dedup, global, across | Deduplication is across the whole dataset, not inside one shard.
- delete, remove, legal, takedown | Yes. Sometimes a source must be removed from every future version.

## The words of the prompt

- A **record** is one item of the dataset, for example one document.
- A **source** is a place where raw records come from, for example a collection of web pages or an
  internal database.
- A **build** is one run of all the processing steps. It turns the sources into a dataset that training
  can read.
- A **variant** is a dataset that is built like another one, except that one step is changed.

The answers below name eight steps. This is what each one does:

| Step | What it does |
|---|---|
| 1. Parse | Reads the raw files and turns them into records |
| 2. Normalize | Brings every text into one form, for example one character encoding |
| 3. Deduplicate | Removes records that have the same content as another record |
| 4. Language detection | Labels each record with its language |
| 5. Quality score | A model gives each record a score. It runs on GPUs and is the slow step |
| 6. Filter | Keeps or drops records by rules on the language, the score and other fields |
| 7. Tokenize | Turns the text into the numbers that a model reads |
| 8. Pack | Writes the result into large files in the format that training reads |

## Step 1 (minutes 0 to 5): from the answers to the requirements

The prompt names two complaints. A dataset with one changed step takes most of a day. And two people get
different results from what they think is the same build. It gives no sizes and no speeds. So the first
task is to ask.

Every answer in the list above changes the design. This table shows how:

| What you learn | What the design therefore needs |
|---|---|
| 2 billion records, 4 TB. About 1% is new or changed each night | A nightly build whose work depends on the 1%, and not on the other 99% |
| Eight steps, one after the other | The output of every step is kept, so that a later step can start from it |
| The quality model is the slow step: 20 GPUs, about 5,000 records per second in total | A record is never scored twice by the same model |
| Mostly the filter rules or the tokenizer change. Sometimes the quality model changes | A change in a late step must not run the steps before it again |
| Nobody knows why two builds differ. Perhaps the code versions, perhaps a source changed during the run | Everything that a build depends on is fixed and written down |
| About 40 researchers, a few variants each per week | A variant is cheap in time and in storage, and a researcher can start one alone |
| Storage is cheap compared with GPU time and people's time, but not free | Results of steps are kept and shared, and there is a rule for cleaning up |
| Training jobs read packed files by dataset name and version | A version is a fixed list of files that never changes |
| Deduplication is across the whole dataset | One step cannot be done piece by piece. It needs its own solution |
| Sometimes a source must be removed from every future version | A way to build without one source, and to mark old versions as not to be used |

Now reduce the table to three requirements and say them aloud:

1. A dataset version never changes, and it can be reproduced: the same inputs, code and config give the
   same bytes.
2. A variant computes only the changed step and the steps after it.
3. The nightly build is **incremental**, which means that its work is in proportion to what changed.

Then say what you leave out: the training itself, how good the quality model is, and how the sources are
collected. These are called **non-goals**. Saying them takes ten seconds, and it shows that you chose the
scope on purpose.

## Step 2 (minutes 5 to 10): what is expensive here?

**Why calculate anything?** To find out which step must never be repeated. The method is in
`notes/04-numbers.md`, section 3.

**How long does it take to score every record?** 2,000,000,000 records ÷ 5,000 per second = 400,000
seconds. Divide by 3,600 to get hours: 111 hours. That is about **4.6 days**. So the quality step cannot
be run on everything each night. It does not even fit into one night.

Compare this with the prompt, which says that running everything takes "most of a day". Scoring alone
would take 4.6 days. So the process of today must already reuse old scores in some way. Say that aloud:
the reuse exists, but as a habit of the people who run it, and not as a rule of the system. The design
below turns it into a rule.

**How long does it take to score one night's changes?** 1% of 2 billion is 20 million records. 20,000,000
÷ 5,000 per second = 4,000 seconds. That is about 67 minutes. This is fine, as long as only the new and
changed records are scored.

**How long does a variant of the filter take?** It needs no GPU. Steps 6, 7 and 8 read and write the data
on CPU machines. With 100 workers, each one handles 4 TB ÷ 100 = 40 GB. Assume that a worker gets 10 MB
per second through these three steps. 40,000 MB ÷ 10 MB per second = 4,000 seconds, a little more than an
hour. So a variant takes an hour or two, and not most of a day. The 10 MB per second is an assumption, so
say it as one.

**How much storage if every variant is a full copy?** 40 researchers × 3 variants × 4 TB = 480 TB of new
data every week. That is too much. Variants have to share everything that is the same.

**What the numbers tell you.** The GPU step is the thing to protect: repeating it costs 4.6 days. And
copying is not possible. So the whole design aims at two things: never compute the same result twice, and
never store the same result twice.

## Step 3 (minutes 10 to 20): the design, one problem at a time

Start from the simplest thing, which is the process of today. A person starts a script. It reads the
sources, runs the eight steps one after the other, and writes the packed files. For a variant, the person
changes one step and runs all of it again. Now go through what breaks. Each time, add one part.

**3.1 Two builds that should be the same give different results.** The output of a build is decided by
its inputs. So if two builds differ, some input was different and nobody noticed. These are the inputs
that are easy to miss:

- The sources. A build reads them for hours. A source that changes at 2:00 gives one build the old data
  and another build the new data.
- The code of each step, and the libraries that the code uses.
- The files of the quality model and of the tokenizer.
- Random numbers.
- The order in which records arrive. This matters for deduplication, see 3.7.

Each of them gets fixed:

- **Snapshot the inputs first.** Before the build starts, tonight's state of every source is copied to
  storage, and that copy is never changed. The build reads only this **snapshot**, never the live
  sources.
- **Pin everything else.** To pin means to name one exact version, and not "the newest". Each step runs
  in a fixed **container image**, which is a frozen package of the step's code together with all of its
  libraries. The model files and the tokenizer files are named by exact version. The starting values of
  the random numbers, called **seeds**, are written in the config.

After this, a build depends on exactly three things, and all three are written down: the snapshot, the
pinned versions, and the config. This gives requirement 1.

**3.2 A change in one step runs everything again.** That happens because nothing from the earlier steps
was kept. So the output of every step is stored. To be able to redo only a part of the data, the data is
cut into pieces. A piece is called a **shard**. Each step reads one input shard and writes one output
shard.

One condition makes stored outputs safe to reuse. The output of a step must depend only on three things:
its input shard, the version of its code, and its config. It must not depend on the time, on random
numbers that are not fixed, or on what ran before. A step with this property is called a **pure
function**. [Section 3]

**3.3 How does the system know that a stored output can be reused?** By the name under which it is
stored. Every output shard is stored under a key that is computed from everything that decides its
content:

```
key = hash(version of the step's code, config of the step, keys of the step's input shards)
```

A **hash** is a function that turns any data into a short fingerprint of fixed length. The same data
always gives the same fingerprint. The place where the outputs are kept is called the **artifact store**.
It is **content-addressed**: the name of an entry is computed from what decides its content, and not
chosen by a person.

The rule is: before a step runs on a shard, compute the key. If the store already has an entry under that
key, skip the step for that shard.

The important part of the key is "keys of the input shards". It links the steps into a chain. The key of
the filter output for shard 17 contains the key of the quality output for shard 17. That key contains the
key of the language output, and so on back to the snapshot. Two examples show what follows:

- The filter rules change. The keys of steps 6, 7 and 8 change. The keys of steps 1 to 5 stay the same, so
  their outputs are found in the store.
- The snapshot of tonight changes shard 17 only. All eight keys of shard 17 change. No key of any other
  shard changes.

So this one rule gives three things at once. A build that crashed finds everything that it had finished
and continues from there. A variant computes only the changed step and the steps after it, which is
requirement 2. And a nightly build computes only the shards whose input changed. [Section 6]

**3.4 What is a dataset version, if nothing is copied?** It is a list. A **manifest** holds the keys of
the final packed shards, together with a record of what the build depended on: the snapshot, the pinned
versions and the config. That record is called **lineage**. A manifest is written once and never changed.
A training job asks for a dataset by name and version, gets the manifest, and reads the files that it
lists.

Two versions that have a shard in common point at the same stored file. Nothing is copied. This is what
makes 40 researchers with 3 variants each possible.

**3.5 A researcher asks for a variant.** A variant is a config that differs from a base version in one
step. A service called the **planner** takes that config and computes the key of every step and every
shard. It looks up which keys exist in the store, and it schedules work only for the keys that are
missing. For a change of the filter rules, it finds everything for steps 1 to 5 and schedules steps 6
to 8.

One refinement saves more. A new filter rule often leaves the output of many shards exactly as it was. So
the store also records, for each entry, a hash of the bytes of the output. The next step uses that hash
as the key of its input. Then the tokenizer sees the same input as before for those shards, and its old
output is found.

**3.6 The nightly build must do work only for the 1% that changed.** With the rule of 3.3, a shard whose
input did not change costs nothing. So the question is how many shards the new and changed records touch.
That depends on how records are put into shards.

- Suppose the records are sorted and cut every million records. Then one new record near the front moves
  every boundary after it, and every shard changes. This is the worst choice.
- So a record is assigned to a shard by its source and a hash of its id. A record then always lands in
  the same shard, and a new record never moves another one. This is called **stable sharding**.

Stable sharding alone is not enough, and it is worth saying why. Tonight's 20 million new and changed
records are spread over nearly all shards. So nearly every shard has new content and a new key, and every
step runs on it again. For the fast steps that is CPU work of a few hours, which a night allows. For the
quality step it would be 4.6 days.

So the quality step gets a second, finer store, with one entry per record:

```
hash(content of the record, version of the quality model) → score
```

When the quality step runs on a shard, it looks up every record there first, and only the records without
an entry go to the GPUs. A shard that was touched by a few new records then costs GPU time for those few
records only. The GPU work of a night is 20 million records, which is the 67 minutes of step 2. This
gives requirement 3 for the step where it matters.

If the fast steps ever become too slow as well, each night's new records can be written as new shards of
their own, so that the old shards keep their keys.

**3.7 Deduplication looks at the whole dataset.** Two records with the same content can sit in different
shards, so this step cannot work on one shard alone. And comparing all 2 billion records with each other
every night would break requirement 3. So the step keeps an **index**: a table that holds, for the content
hash of every record seen so far, the id of the record that is kept. Each night only the new records are
looked up. If the content hash is already in the index, the new record is a copy. If not, it is added.
The work is in proportion to the new records.

One more rule is needed. Suppose the rule were "the copy that arrives first is kept". Then two builds
that read the sources in a different order would keep different copies, and their datasets would differ.
That is one of the hidden inputs of 3.1. So the rule is: of all copies, keep the record with the smallest
id. This gives the same result in any order. It also means that the index, although it is updated night
by night, gives the same result as a deduplication of the whole snapshot from the start. So the step
still depends only on the snapshot.

**3.8 A worker can die while it writes a shard.** Half a shard under a valid key would be reused forever.
So a worker writes under a temporary name first, and renames the entry to its key when it is complete. A
rename happens completely or not at all, which is called **atomic**. A key therefore holds a complete
shard or nothing. [Section 5]

**3.9 The store grows without limit.** Every variant adds shards. So the system counts, for every shard,
how many manifests that are still kept point at it. This number is called a **reference count**. A shard
whose count is 0 can be deleted. Deleting what nothing points at is called **garbage collection**. Which
manifests are kept is a policy: the nightly versions of the last weeks, variants for a limited time, and
without a time limit every version that trained a released model.

**3.10 A source must be removed.** A new snapshot is made without that source, and the dataset is built
from it. Shards are cut per source (see 3.6), so the shards of the other sources keep their keys and are
found in the store. Old versions that contain the source are marked as **withdrawn** in the metadata, and
a training job that asks for a withdrawn version is refused. Shards that only withdrawn versions point at
are deleted.

**3.11 The quality model is replaced.** The model version is part of the key of step 5 and of the
per-record store. So every score is missing, and everything from step 5 on has to be computed: 4.6 days
of GPU time. This cannot be avoided, because a new model gives new scores. But it must not block anybody.
The new scores are computed in the background, with a lower priority than the nightly scoring. When they
are complete, a new version is published. Until then, training keeps reading the old version.

**The picture.** These are the parts from above.

```
sources ─▶ SNAPSHOT (per night, never changed) ─▶ step 1 ─▶ step 2 ─▶ ... ─▶ step 8 ─▶ MANIFEST = dataset version

PLANNER:        for a config, computes all keys and schedules only the missing ones
ARTIFACT STORE: every output shard, under key = hash(step code version, step config, input keys)
SCORE STORE:    hash(record content, model version) → score
DEDUPE INDEX:   content hash → id of the record that is kept
METADATA:       versions, lineage, who built what, which versions are withdrawn
```

**The calls of the platform.** Each one comes from an answer in step 1.

| Call | Why it exists |
|---|---|
| `build(base, overrides) → version` | A researcher starts a variant alone, for example `build(base=nightly-0412, override filter.rules=v9)` |
| `status(build)` | How many shards were found in the store, how many are being computed, and which step is running |
| `get(name, version) → manifest` | Training jobs read a dataset by name and version |
| `compare(version A, version B)` | Shows the first difference in the lineage of two versions, for the question "why do these two differ?" |
| `withdraw(source)` | A source must be removed from future versions, and old versions with it must be refused |

**What is stored.** Each record was introduced by one of the problems above.

| Record | Fields | Purpose |
|---|---|---|
| Artifact | key, the bytes of one output shard, a hash of those bytes | Reuse of every step's output (3.3, 3.5) |
| Manifest | name, version, keys of the final shards, lineage (snapshot, container image of each step, model version, tokenizer version, seeds, config), who built it, withdrawn or not, whether it trained a released model | What a dataset version is (3.4), and what may be deleted (3.9, 3.10) |
| Score entry | hash of record content and model version, score | No record is scored twice by the same model (3.6) |
| Index entry | content hash, id of the kept record | Deduplication over the whole dataset, night by night (3.7) |

## One request end to end

Trace one variant through every part. Interviewers ask for this, and it is the fastest way to find a hole
in your own design.

1. **Ask.** A researcher calls `build(base=nightly-0412, override filter.rules=v9)`.
2. **Plan.** The planner computes the keys. For steps 1 to 5, up to and including the quality score, every
   key exists in the store. The keys of step 6, the filter, are new, and so are the keys of steps 7 and 8.
3. **Run.** The filter runs on 100 workers over the scored shards. Each worker writes its output under a
   temporary name and renames it. Tokenize and pack follow in the same way.
4. **Publish.** The manifest `nightly-0412+filter-v9` is written, with its lineage. The whole variant took
   an hour or two, and no GPU.
5. **Use.** A training job asks for that name and version, gets the manifest, and reads the packed files.

## Failure drill

Go through the parts one by one and let each of them fail. For each failure say three things: what is
observed, what the system does, and why the result is still correct.

**A worker dies in the middle of a shard.** Its output was under a temporary name and was never renamed,
so nothing partial can be found under a key. The shard is given to another worker and computed again.

**The build fails at step 7.** The build is started again. The planner finds every output of steps 1 to 6
in the store, and also the shards of step 7 that were finished. Work continues with what is missing.

**Two people build the same variant at the same time.** Their configs are equal, so their keys are equal.
Either the second build finds the shards of the first, or both compute a shard and write the same bytes
under the same key. Neither case gives a wrong result. To avoid the double work, a worker takes a lock on
a key before it computes it.

**Two builds give different results.** Compare their lineage records. The first difference in the
snapshot, the code versions or the config is the cause. If the lineage is equal and the bytes still
differ, then some step is not a pure function. To find it, compare the hashes of the output bytes of the
two builds, step by step. The first step whose outputs differ although its inputs were equal is the one
to fix. A typical cause is a seed that was not set, or an order that was not fixed.

**The quality model is replaced.** This is 3.11: all keys from step 5 on are new, which costs 4.6 days of
GPU time. It is built in the background at a low priority and published when it is ready, and the old
version stays in use until then.

**A source must be removed.** This is 3.10: a new snapshot without the source, a rebuild that finds the
shards of the other sources in the store, old versions marked as withdrawn so that training refuses them,
and deletion of the shards that only those versions point at.

**The store grows without limit.** This is 3.9: reference counts from the manifests, and garbage
collection of shards that no kept manifest points at. Versions that trained a released model are kept.

## Curveballs

The mock tool asks these during the round. The number in brackets is the minute. Model answers follow in
the next section.

- [13] Why do two people get different datasets from the same build today?
- [19] A researcher changes one filter rule. What runs, and how long does it take?
- [25] Deduplication looks at the whole dataset. How is that incremental?
- [30] The quality model is retrained. Now what?
- [35] Forty researchers, three variants each, four terabytes. How much storage?
- [39] Legal says one source has to go, from everything.

## Answers to the curveballs

**"Why do two people get different datasets from the same build today?"** Because "the same build" is not
written down anywhere. A build has inputs that nobody fixed: the live sources, which change while the
build reads them, the versions of the code and its libraries, the model and tokenizer files, random
numbers, and the order in which records arrive at the deduplication step. Any of these can differ between
two people. I fix each one: a snapshot of the sources, pinned versions, seeds in the config, and a
deduplication rule that does not depend on order. And I store the lineage, so that two versions can be
compared. (See 3.1.)

**"A researcher changes one filter rule. What runs, and how long does it take?"** Steps 6, 7 and 8 run:
filter, tokenize and pack. Steps 1 to 5 are found in the store, because their keys did not change. No
GPU is used. With 100 CPU workers it takes an hour or two, and the result is a new manifest. (See 3.3 and
3.5.)

**"Deduplication looks at the whole dataset. How is that incremental?"** With an index of the content
hashes of all records seen so far. Each night only the new records are looked up in it, so the work is in
proportion to the new records. Of several copies, the record with the smallest id is kept, so the result
does not depend on the order of arrival. (See 3.7.)

**"The quality model is retrained. Now what?"** The model version is part of the keys, so every score is
missing and everything from step 5 on is computed again. That is 2 billion records at 5,000 per second,
about 4.6 days of GPU time. I run it in the background, below the nightly scoring in priority, and publish
a new version when it is complete. Training keeps reading the old version until then. (See 3.11.)

**"Forty researchers, three variants each, four terabytes. How much storage?"** Not 480 TB. A version is
a manifest, and two versions share every shard that has the same key. A variant of the filter stores
nothing new for steps 1 to 5. It stores new shards for steps 6 to 8 only, and only where the output
really differs. So one variant costs at most the output of the last three steps, and often much less.
What is no longer used is removed by garbage collection. (See 3.4 and 3.9.)

**"Legal says one source has to go, from everything."** Three actions. Make a new snapshot without the
source and build from it; the shards of the other sources are found in the store. Mark every old version
that contains the source as withdrawn, so that training refuses it. Delete the shards that only withdrawn
versions point at, and the entries of that source in the score store and in the index. One thing to add:
the metadata also says which versions trained which models, and that is the next question legal will
ask. (See 3.10.)

## Rubric

After the round, the mock tool asks you about these one by one. Answer yes only for what you said aloud
or drew.

- Stated 2 or 3 key requirements early
- Computed the cost of a full rerun of the slow step and the nightly increment
- Snapshot of inputs before the build
- Steps as pure functions with content-addressed outputs
- A version is a manifest, and variants share shards
- Recompute only the changed step and those after it
- Handled the global step (deduplication) with an index and a stable rule
- Pinned code, model and seeds, and recorded lineage
- Explained how to find the cause of two different builds
- Atomic shard writes and resume
- Garbage collection of old versions
- Removal of a source from future and past versions
- Asked before assuming, and took the nudges
