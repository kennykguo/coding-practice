# Five focused RTL design exercises

Do **09 → 10 → 11** first, then 12 and 13. These are original practice tasks, not claimed interview questions. Keep your RTL explicit: ordinary arrays, signed signals, `if`/`case`, named states, and intermediate values. Starters contain ports only; implement the logic yourself.

From `systemverilog-review/`, use the existing Python environment and Icarus:

```sh
.venv/bin/python practice/run.py --list
.venv/bin/python practice/run.py 09 --syntax-only
.venv/bin/python practice/run.py 09
```

Change the ID for each task. All modules are `top_module`; each builds alone. Empty starters compile but fail behavioral checks until implemented. The runner also checks FIFO depths 1/3/8 and dot-product widths 4/8 automatically. The tests use fixed-seed traffic; add a directed test of your own before reading them.

**Shared rules:** rising-edge clock; synchronous active-high reset; reset discards in-flight work. Outside reset, a ready/valid transfer occurs when both signals are high at an edge. Senders preserve valid/data/metadata until accepted. Data is irrelevant when its valid is low. No special casting, packed array ports, assertion language, or verification framework is required.

## 09 — Two-stage elastic pipeline

[Starter](starters/09_pipeline.sv) · target: 45–60 minutes.

- Forward 8-bit data and a 4-bit tag through **two registered stages**.
- With empty stages, input accepted at E0 becomes output-valid after E1; the receiver can accept it at E2. No combinational input-to-output bypass.
- Sustain one transfer per cycle once filled. Hold data, tag, and valid during an output stall. Capacity is two items.
- Accept a replacement while an output leaves, including when full. Ready may depend combinationally on downstream ready; this is not a registered-ready skid buffer.
- Reset clears both valid bits. Write the enable rule for each stage before coding.

**Test:** fill under a stall, release, bubbles, consecutive tags, reset while occupied. **Explain:** what extra storage is needed if backpressure takes another cycle to reach the source?

## 10 — Byte FIFO with boundary cases

[Starter](starters/10_fifo.sv) · target: 45–60 minutes.

- `DEPTH` is 1..8; default 3. Store bytes in order using an array, two pointers, and occupancy.
- Head read is combinational. Empty means no valid output; a newly accepted input cannot also leave through an empty bypass.
- When full, accept an input only if the old head is accepted at that same edge. Simultaneous push/pop leaves occupancy unchanged.
- Wrap pointers explicitly at `DEPTH-1`, including non-power-of-two depths. Reset empties the FIFO; do not reset every stored byte.

**Test:** empty/full transitions, full replacement, depth 1, wrap, long stalls. **Explain:** what changes when the storage has a synchronous read port?

## 11 — Single-outstanding scratchpad controller

[Starter](starters/11_scratchpad.sv) · target: 60–90 minutes.

Accept a read/write command, access an external eight-byte **1RW synchronous memory**, then return one ready/valid response. Capture command fields once. Addresses are word indices 0..7.

| Edge / following cycle | Required behavior |
|---|---|
| E0 | Accept command in idle. |
| E0→E1 | Assert `mem_en` for exactly this one request cycle. Present captured address, write flag, and write data. |
| E1 | Memory accepts the request. A write commits; a read returns `mem_rvalid` and data after this edge, stable through E2. |
| After E1, write | Assert `rsp_valid` with response data 0 as the write acknowledgement. |
| After E2, read | Assert `rsp_valid` with the captured read response. |
| Until response accepted | Hold response valid/data; accept no new command. |
| Cycle after response acceptance | Ready for a new command. No same-edge response/new-command overlap. |

The testbench supplies the memory; implement only its controller. Keep `mem_en=0` while reset is asserted. Reset cancels pending responses but does not undo committed writes or erase memory. Other handshake signals are ignored during reset.

**Test:** write/read all addresses, changing live command wires while busy, stalled responses, reset in each phase. **Explain:** which state must wait if memory response latency becomes variable?

## 12 — Buffered two-client round-robin merge

[Starter](starters/12_arbiter.sv) · target: 45–60 minutes.

- Merge two byte streams into one registered output, carrying `out_source` (0 or 1) with each byte. Capacity is one item; no empty bypass.
- A slot is available when empty or when the current output is accepted. Select only when a slot is available.
- With both inputs valid, choose the preferred client. Reset prefers client 0. After **each input acceptance**, prefer the other client.
- With one input valid, choose it. Assert ready only for the selected valid client; if neither is valid, both ready outputs are zero.
- Accept at most one input per edge. Preserve output data/source while stalled; allow replacement on an output transfer.

**Test:** persistent ties alternate, one active client, a new contender during a stall, reset, full-rate replacement. **Explain:** how would you route delayed memory responses back to the winning client?

## 13 — Pipelined four-term signed dot product

[Starter](starters/13_dot.sv) · target: 45–60 minutes.

- Compute `x0*w0 + x1*w1 + x2*w2 + x3*w3` for signed W-bit integers. `W>=2`; default 8. Output width is `2*W+2`, enough for all four full products.
- Two registered stages: capture products/tag at E0; produce their sum and matching tag after E1. No ready input: the receiver accepts every valid result.
- Accept a new vector every cycle with `in_valid=1`; propagate bubbles. Reset clears valid state and discards the preceding in-flight vector.
- Use signed intermediate signals and widen products before addition. No fixed-point rescaling or saturation in this task.

**Test:** negative operands, all minimum values, mixed signs, adjacent distinct tags, bubbles, reset between stages. **Explain:** if another register splits the adder tree, which data and control signals need matching delays?

## Short review after each task

Draw a reset pulse between clock edges and state which registers change immediately and which wait. Identify one register-to-register setup path and one possible hold path. If a signal crosses a clock domain, name the required level/event/word transfer protocol. RTL simulation alone does not prove metastability safety or physical timing closure.

[Resource shortlist](../resources/README.md) · [Warm-ups 01–08](README.md)
