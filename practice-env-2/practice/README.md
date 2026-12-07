# RTL practice

Start with [five design exercises, 09–13](designs.md). Prioritize **09 pipeline → 10 FIFO → 11 scratchpad controller**; then do arbitration and the dot product. Each has a port-only starter and local tests. [Resource shortlist](../resources/README.md).

## HDLBits warm-ups 01–08

Eight exercises, in the suggested order below. Each trains a different skill used in a small RTL design. These are practice problems; the solved examples in `../examples/` are references.

For each problem, state what is combinational, what is stored, and what happens at an edge. Implement the starter, test it, then answer the transfer question aloud. Use the linked HDLBits statement and waveforms as the authority. The summaries below are paraphrases; they do not replace the originals.

| Done | ID | HDLBits problem / local starter | Main skill | Refresher section |
|---|---|---|---|---|
| [ ] | 01 | [256-to-1, 4-bit mux](https://hdlbits.01xz.net/wiki/Mux256to1v) · [starter](starters/01_mux_slice.sv) | Packed vectors and variable selection | 2 |
| [ ] | 02 | [Avoiding latches](https://hdlbits.01xz.net/wiki/Always_nolatches) · [starter](starters/02_decode.sv) | Complete combinational assignments | 3 |
| [ ] | 03 | [DFF with byte enable](https://hdlbits.01xz.net/wiki/Dff16e) · [starter](starters/03_byte_enable.sv) | Register hold, reset, independent enables | 3, 7 |
| [ ] | 04 | [Signed addition overflow](https://hdlbits.01xz.net/wiki/Exams/ece241_2014_q1c) · [starter](starters/04_overflow.sv) | Widths and two's-complement range | 2, 9 |
| [ ] | 05 | [Slow decade counter](https://hdlbits.01xz.net/wiki/Countslow) · [starter](starters/05_counter.sv) | Enable, wrap, update priority | 3, 4 |
| [ ] | 06 | [Arithmetic shift register](https://hdlbits.01xz.net/wiki/Shift18) · [starter](starters/06_shift.sv) | Signed shifts and load priority | 2, 9 |
| [ ] | 07 | [Detect an edge](https://hdlbits.01xz.net/wiki/Edgedetect) · [starter](starters/07_edge.sv) | Previous state and registered pulses | 3, 10 |
| [ ] | 08 | [Serial receiver and datapath](https://hdlbits.01xz.net/wiki/Fsm_serialdata) · [starter](starters/08_serial.sv) | FSM, counting, data capture, completion | 4, 10, 13 |

For a short syntax refresh, prioritize **03 and 05** before the design exercises. Use 08 as the longer design exercise: recover a contract, sketch state/datapath, implement, and test within 90 minutes. The serial protocol is a compact vehicle for control/datapath practice; there is no need to study UART electrical details or baud-rate generation here.

## Run locally

Use the parent folder's Python environment, `requirements.txt` (cocotb 2.0.0), and Icarus Verilog. From `systemverilog-review/`:

```sh
# Create .venv and install requirements first if needed; see README.md.
.venv/bin/python practice/run.py --list
.venv/bin/python practice/run.py 03 --syntax-only
.venv/bin/python practice/run.py 03
.venv/bin/python practice/run.py --all  # All warm-ups and design exercises
```

Edit only the matching starter. All modules are named `top_module`, so the runner builds each in isolation. **The empty starters compile but intentionally fail behavioral tests until you solve them.** `--syntax-only` checks compilation, not circuit correctness. Generated simulator files stay in temporary directories.

The starters use SystemVerilog. When submitting online, preserve the original interface and use the syntax supported by the site's selected compiler mode. A Verilog-only template uses `wire`/`reg` instead of `logic`, `always @(*)` instead of `always_comb`, and `always @(posedge clk)` instead of `always_ff`.

Local cocotb checks are independently written practice checks, not HDLBits' hidden grader. Submit on HDLBits as a further check. The local runner checks settled outputs after rising edges; it also checks relevant behavior between edges. Seed: 426.

## 01 — Select a packed lane

From 256 packed 4-bit lanes, select one using `sel`. Lane 0 occupies bits 3:0; lane 255 occupies bits 1023:1020. No clock or storage is involved.

**Check:** every selector; one active lane at a time; distinct randomized lane values. Do not let a selector test pass merely because several lanes contain the same data.

**Transfer:** how would you select a byte-enable lane or an instruction field from a wider bus? How can single-bit indexing and a small loop select the desired bits without special part-select shorthand?

## 02 — Decode without remembering the previous input

Map scancodes `e06b`, `e072`, `e074`, and `e075` to left, down, right, and up. Each recognized input asserts only its corresponding output; every other input makes all four outputs zero.

**Check:** recognized → unrecognized and left → right transitions. A decoder must not retain a previous output just because the new input does not assign it.

**Transfer:** apply the same assignment discipline to an instruction decoder, routing mux, or FSM next-state block. What would need to change if remembering the previous command were actually required?

## 03 — Update only the enabled bytes

Store 16 bits on rising edges. `byteena[0]` updates the low byte; `byteena[1]` updates the high byte. Other bytes hold. `resetn=0` synchronously clears the entire register and overrides both enables.

**Check:** all four enable combinations; reset with both enables high; reset asserted between edges. Active-low does not mean asynchronous.

**Transfer:** explain how this resembles SRAM write masks. Which behavior belongs to the external interface, and which depends on the memory macro?

## 04 — Distinguish signed overflow from carry

Add two 8-bit two's-complement inputs. Return the low eight sum bits and indicate whether the mathematical sum lies outside -128 through 127.

**Check:** `127+1`, `-128+(-1)`, opposite signs, and `-1+1`. The tests check all 65,536 input pairs. Do not use unsigned carry-out as signed overflow.

**Transfer:** if the destination widens, how does the legal range change? If it saturates instead of wrapping, what extra decision must occur before narrowing?

## 05 — Count accepted enable events

Count 0 through 9, then wrap to 0. Advance only on a rising edge with `slowena=1`; otherwise hold. Synchronous active-high reset sets 0 regardless of enable.

**Check:** pause at 9, resume through wrap, reset while paused, and reset coinciding with increment.

**Transfer:** replace `slowena` with an accepted ready/valid transfer. Why does a burst counter need to count accepted items rather than elapsed clocks?

## 06 — Shift a signed value without losing its sign

Store 64 bits. Load `data` when `load=1`; loading overrides shifting, even if `ena=0`. Otherwise shift only when enabled: `amount=00` left 1, `01` left 8, `10` arithmetic right 1, `11` arithmetic right 8. There is no reset port: load before expecting a known value.

**Check:** negative and positive right shifts, all shift amounts, hold, and simultaneous load/enable. Declare the value being shifted as signed, or copy its bits into a signed 64-bit temporary before the right shift.

**Transfer:** use this reasoning for fixed-point rescaling. What rounding behavior does an arithmetic right shift produce for a negative value that is not divisible by the scale factor?

## 07 — Compare samples, not asynchronous edges

At each rising edge, compare the current 8-bit input sample against the previous sample. Register a one-cycle pulse for each bit that changed from 0 to 1. A bit held high must not keep pulsing. There is no reset port; the local test establishes input history before checking.

**Check:** held-high input, falling transitions, consecutive rises on different bits, and changes between rising edges. `pedge` is a registered output, not a combinational function of a changing live input.

**Transfer:** use a previous-value register to detect a command transition or create an event pulse. Why does this circuit alone not solve clock-domain crossing or guarantee capture of a narrow asynchronous pulse?

## 08 — Combine control, a counter, and captured data

Read the [serial framing rules](https://hdlbits.01xz.net/wiki/Fsm_serial) as well as the linked datapath problem. The input is already synchronous: one sample per rising edge. Idle is 1; a frame has start 0, eight data bits **least significant first**, then stop 1. Assert `done` for one cycle after a valid stop is sampled. `out_byte` matters only while `done=1`. Reset is synchronous and active-high.

If the expected stop is 0, discard the frame and wait for a 1 before looking for another start. The recovery 1 is not a successful completion. Permit the next frame's start immediately after a valid stop; do not require an extra idle bit.

**Check:** asymmetric bytes such as `0x96` to expose reversed bit order; back-to-back frames; malformed stop followed by several zeros and recovery; reset during data capture. Do not require any particular `out_byte` when `done=0`.

**Transfer:** the same structure handles a bounded packet or a memory response sequence: detect a transaction boundary, count accepted payload, store it, validate completion, and recover from an invalid transaction. Identify which state tracks progress and which registers hold payload.

## After the warm-ups

Continue with [design exercises 09–13](designs.md). Revisit the existing ready/valid register, FIFO, synchronous RAM, and MAC examples in `../examples/`. Explain how the exercise skills compose into those blocks; then change one requirement and trace the consequences. HDLBits' selected exercises do not replace practice with memory latency and backpressure.

Source statements and interfaces checked on 2026-10-27. Original problems belong to HDLBits and their credited authors. The warm-ups retain their original HDLBits sources. Exercises 09–13 are original local tasks. This folder contains starters and original practice checks; it does not include worked RTL solutions.
