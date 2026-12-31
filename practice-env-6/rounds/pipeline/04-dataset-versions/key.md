# Key: Dataset versions

Diagram: [diagram.excalidraw](diagram.excalidraw). Open it after your attempt and compare it with your own drawing.

## Clarify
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

## Requirements
1. A dataset version is immutable and reproducible: same inputs, code and config give the same bytes.
2. A variant recomputes only the changed step and the steps after it.
3. The nightly build is incremental: work is proportional to what changed.

## Estimates
- Full quality scoring: 2 × 10^9 ÷ 5,000/s = 400,000 s ≈ **4.6 days**. A full rerun cannot be nightly.
- Nightly change: 1% = 20 million records ÷ 5,000/s ≈ 67 minutes. Fine.
- Variant on the filter: no GPU. Filter, tokenize and pack over 4 TB: I/O bound, a few hours on 100 CPU
  workers, less if shards whose filter result did not change are reused.
- 40 researchers × 3 variants × 4 TB is too much to copy: share unchanged shards between versions.

## Design
```
sources ─▶ SNAPSHOT (immutable, per night) ─▶ step 1 ─▶ ... ─▶ step 8 ─▶ MANIFEST = dataset version
                                                 │
                 ARTIFACT STORE: content-addressed shards    key = hash(step code version, config, input keys)
                 METADATA: versions, lineage graph, who built what
```
- **Snapshot the inputs first.** The build reads the snapshot, never the live sources. This removes
  "a source changed during the run".
- Every step is a pure function. Its output key is `hash(code version, config, keys of its inputs)`.
  If the key exists in the store, skip the step for that shard. This one rule gives resume, variants and
  the incremental nightly build.
- A **dataset version is a manifest**: a list of shard keys plus the lineage. Two variants share every
  shard that has the same key. No copies.
- Stable sharding: assign a record to a shard by hash of its id, so 1% of new data touches few shards for
  per-record steps. (Or keep a per-record cache for the costly step: `hash(record, model version) → score`.)
- Deduplication is global, so it cannot be per shard. Keep an index of content hashes. New records are
  checked against the index. The result must not depend on arrival order: keep the record with the
  smallest id.
- Pin everything: container image for each step, model weights, tokenizer files, random seeds.
- Variant = a config that differs from the base in one step. The planner walks the graph and finds which
  keys are missing.

## One request end to end
1. Researcher: `build(base=nightly-0412, override filter.rules=v9)`.
2. Planner computes keys. Steps 1 to 5 (through quality score): all keys exist. Step 6 (filter) is new.
3. Filter runs on 100 workers over the scored shards, writes new shards. Tokenize and pack follow.
4. Manifest `nightly-0412+filter-v9` is written, with lineage. Time: an hour or two, no GPU.
5. A training job reads the manifest and streams the packed files.

## Failure drill
- A worker dies mid-shard → the output is written to a temporary key and committed by rename. The shard
  is retried. Nothing partial is visible.
- The build fails at step 7 → a rerun finds steps 1 to 6 in the store and continues.
- Two people build the same variant at once → same keys. The second finds the shards, or both write equal
  bytes. A lock per key avoids the double work.
- Two builds give different results → compare lineage: the first difference in (snapshot, code, config) is
  the cause. If the lineage is equal and the bytes differ, a step is not deterministic: find it by
  comparing shard keys per step.
- The quality model is replaced → new keys from step 5 on. 4.6 days of GPU. So: build it in the
  background with a lower priority, publish when ready, and keep the old version serving.
- A source must be removed → new snapshot without it, rebuild (mostly cache hits), and mark old versions
  as withdrawn in the metadata so training refuses them. Delete their unique shards.
- The store grows without limit → reference counts from manifests. Garbage-collect shards that no kept
  manifest points to. Keep versions that trained a released model.

## Curveballs
- [13] Why do two people get different datasets from the same build today?
- [19] A researcher changes one filter rule. What runs, and how long does it take?
- [25] Deduplication looks at the whole dataset. How is that incremental?
- [30] The quality model is retrained. Now what?
- [35] Forty researchers, three variants each, four terabytes. How much storage?
- [39] Legal says one source has to go, from everything.

## Rubric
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
