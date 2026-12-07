# Resource catalog

Organized 2026-10-28. Supplied links were checked; existing guide references are retained below. The [shortlist](README.md) is the preparation order.

## Practice and verification

| Resource | Use |
|---|---|
| [Original HDLBits](https://hdlbits.01xz.net/wiki/Main_Page) | Source of the eight existing local warm-ups. |
| [HDLbits.com problem bank](https://www.hdlbits.com/problems/) | A separate website; its current index includes FIFO, handshake, pipeline, CDC, and memory exercises. The local warm-ups use the original 01xz site. |
| [OpenTitan synchronous FIFO](https://github.com/lowRISC/opentitan/blob/master/hw/ip/prim/rtl/prim_fifo_sync.sv) | Optional comparison after exercise 10: examine full/empty, acceptance, and reset. Parameter cases and assertion macros are production details, not syntax to memorize. |
| [ZipCPU skid-buffer explanation](https://zipcpu.com/blog/2019/05/22/skidbuffer.html) | Reason about storage needed when a stall signal is delayed. |
| [ZipCPU skid-buffer RTL](https://github.com/ZipCPU/wb2axip/blob/master/rtl/skidbuffer.v) | Optional implementation comparison; keep its different interface/options separate from the local exercise contracts. |
| [cocotb timing model](https://docs.cocotb.org/en/v2.0.0/timing_model.html) · [runner](https://docs.cocotb.org/en/v2.0.0/runner.html) · [API](https://docs.cocotb.org/en/v2.0.0/library_reference.html) | Local tests use version 2.0.0. |

## Supplied role and architecture background

These public pages describe a role and a product. They do not establish the content of an interview screen. The exercise selection is an inference about useful general skills. Keep this background separate from the company-neutral refresher and exercises.

| Supplied resource | Read for |
|---|---|
| [Silicon engineering role](https://www.ycombinator.com/companies/zettascale-computing/jobs/E3xe53H-founding-silicon-engineer) | Stated expectations: synthesizable RTL, pipelines, clocks/resets, verification, timing, CDC, and bandwidth/latency. |
| [Architecture announcement](https://zscc.ai/announcing-xpu-grasshopper) | Local scratchpads, compute tiles, and data movement. |
| [FPGA development kit](https://zscc.ai/grasshopper) | Host control, buffers, deterministic kernel execution. |
| [Programming-model overview](https://zscc.ai/) | Explicit buffer placement and kernel execution. |

## Existing projects and technical references

| Resource | Read for |
|---|---|
| [tiny-tpu snapshot](https://github.com/tiny-tpu-v2/tiny-tpu/tree/04ad69238072369ac3b5c43c495a3124b62a95aa) | Trace a weight, activation, partial sum, valid, and buffer write through one implementation. |
| [veri-nn matrix controller](https://github.com/kennykguo/veri-nn/blob/main/fpga_demo/matrix_multiply.v) · [memory](https://github.com/kennykguo/veri-nn/blob/main/fpga_demo/mm1_memory.v) | Familiar syntax and control/datapath structure. |
| [lowRISC coding style](https://github.com/lowRISC/style-guides/blob/master/VerilogCodingStyle.md) · [AMD always procedures](https://docs.amd.com/r/2025.2-English/ug901-vivado-synthesis/Always-Procedures) | Ownership and assignment rules. Use the guide's simple syntax for practice. |
| [Intel reset guidance](https://www.intel.com/content/www/us/en/docs/programmable/683082/25-1/use-synchronous-resets.html) · [design recommendations](https://www.intel.com/programmable/technical-pdfs/683323.pdf) | Reset and memory inference. |
| [IHP SRAM macros](https://ihp-open-pdk-docs.readthedocs.io/en/latest/contents/reference_libraries/sram.html) | Real ports, pin polarities, and macro views. |
| [DDR timing parameters](https://onlinedocs.microchip.com/oxy/GUID-AFCB5DCC-964F-4BE7-AA46-C756FA87ED7B-en-US-21/GUID-A29420D1-4E36-4920-B9BB-DD0B63F5E787.html) | Check a timing term; building a DRAM PHY is outside this practice set. |
| [AMD CDC guidance](https://docs.amd.com/r/2023.2-English/ug949-vivado-design-methodology/Asynchronous) | Recognize crossings and choose a transfer protocol. |
| [Stanford CGRA overview](https://aha.stanford.edu/research/cgra-architecture-and-tools) | Compute, memory, and configurable interconnect. |

The guide's original source citations remain in place so individual claims stay traceable.
