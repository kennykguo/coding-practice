"""Original practice checks; not HDLBits' hidden grader or worked RTL solutions."""
import os
import random

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, ReadOnly, Timer

RNG = random.Random(426)


def expect(signal, expected, context=""):
    value = signal.value
    assert value.is_resolvable, f"{context}: {signal._name} is {value}; implement/initialize the starter"
    actual = int(value)
    assert actual == expected, f"{context}: {signal._name}: got {actual:#x}, expected {expected:#x}"


async def drive(dut, **values):
    await Timer(1, unit="ns")  # Leave any previous read-only phase before driving.
    for name, value in values.items():
        getattr(dut, name).value = value
    await Timer(1, unit="ns")
    await ReadOnly()


async def tick(dut, before=None, **values):
    await FallingEdge(dut.clk)
    for name, value in values.items():
        getattr(dut, name).value = value
    await Timer(1, unit="ns")
    await ReadOnly()
    if before is not None:
        before()
    await RisingEdge(dut.clk)
    await ReadOnly()


async def mux_slice(dut):
    for lane in range(256):
        await drive(dut, **{"in": 15 << (4 * lane), "sel": lane})
        expect(dut.out, 15, f"active lane {lane}")
        await drive(dut, sel=(lane + 1) % 256)
        expect(dut.out, 0, "neighbor lane must not leak")
    for _ in range(4):
        lanes = [RNG.randrange(16) for _ in range(256)]
        packed = sum(v << (4 * i) for i, v in enumerate(lanes))
        for i, value in enumerate(lanes):
            await drive(dut, **{"in": packed, "sel": i})
            expect(dut.out, value, f"random lane {i}")


async def decode(dut):
    codes = (0xE06B, 0xE072, 0xE074, 0xE075)
    # Exhaustive input values plus explicit recognized-to-unrecognized changes.
    for code in [v for c in codes for v in (c, 0, c, 0xFFFF)] + list(range(65536)):
        await drive(dut, scancode=code)
        for port, match in zip((dut.left, dut.down, dut.right, dut.up), codes):
            expect(port, int(code == match), f"scancode {code:04x}")


async def byte_enable(dut):
    await tick(dut, resetn=0, byteena=3, d=0xFFFF)
    q = 0
    expect(dut.q, q, "reset overrides enabled write")
    patterns = [(1, m, d) for m in range(4) for d in (0xA53C, 0x5AC3)]
    patterns += [(0, 3, 0xFFFF), (1, 0, 0x1234)]
    patterns += [(int(i % 41 != 0), RNG.randrange(4), RNG.randrange(65536)) for i in range(200)]
    for resetn, mask, data in patterns:
        old = q
        await tick(dut, before=lambda: expect(dut.q, old, "must hold until rising edge"),
                   resetn=resetn, byteena=mask, d=data)
        if not resetn:
            q = 0
        else:
            for lane in range(2):
                bits = 0xFF << (8 * lane)
                if mask & (1 << lane):
                    q = (q & ~bits) | (data & bits)
        expect(dut.q, q, f"resetn={resetn}, byteena={mask:02b}")


async def overflow(dut):
    for a in range(256):
        for b in range(256):
            mathematical = (a if a < 128 else a - 256) + (b if b < 128 else b - 256)
            await drive(dut, a=a, b=b)
            expect(dut.s, mathematical & 255, f"a={a:02x}, b={b:02x}")
            expect(dut.overflow, int(not -128 <= mathematical <= 127), "signed range")


async def counter(dut):
    await tick(dut, reset=1, slowena=1)
    q = 0
    expect(dut.q, q, "reset")
    # Reach 9, pause there, then wrap; later reset while enabled and disabled.
    patterns = [(0, 1)] * 9 + [(0, 0)] * 4 + [(0, 1), (1, 0), (1, 1)]
    patterns += [(int(i % 53 == 0), RNG.randrange(2)) for i in range(250)]
    for reset, enable in patterns:
        old = q
        await tick(dut, before=lambda: expect(dut.q, old, "synchronous state"),
                   reset=reset, slowena=enable)
        q = 0 if reset else (q + enable) % 10
        expect(dut.q, q, f"reset={reset}, enable={enable}")


async def shift(dut):
    mask = (1 << 64) - 1
    await tick(dut, load=1, ena=0, amount=0, data=0)
    q = 0
    expect(dut.q, q, "load without shift enable")
    patterns = []
    for data in (0x8000000000000001, 0x7FFFFFFFFFFFFFFF, mask, 0x96A53CC3695AF00F):
        for amount in range(4):
            patterns += [(1, 1, amount, data), (0, 0, amount, 0), (0, 1, amount, 0)]
    patterns += [(int(RNG.random() < .2), RNG.randrange(2), RNG.randrange(4), RNG.getrandbits(64))
                 for _ in range(200)]
    for load, enable, amount, data in patterns:
        old = q
        await tick(dut, before=lambda: expect(dut.q, old, "hold before edge"),
                   load=load, ena=enable, amount=amount, data=data)
        if load:
            q = data
        elif enable:
            distance = 1 if amount % 2 == 0 else 8
            signed = q if q < (1 << 63) else q - (1 << 64)
            q = ((q << distance) if amount < 2 else (signed >> distance)) & mask
        expect(dut.q, q, f"load={load}, ena={enable}, amount={amount:02b}")


async def edge(dut):
    await tick(dut, **{"in": 0})  # Establish previous sample; no reset port.
    await tick(dut, **{"in": 0})
    previous = pulse = 0
    expect(dut.pedge, pulse, "warm-up")
    samples = [0, 2, 2, 2, 14, 14, 0, 2, 0, 255, 255, 0]
    samples += [RNG.randrange(256) for _ in range(200)]
    for value in samples:
        old = pulse
        await tick(dut, before=lambda: expect(dut.pedge, old, "registered pulse must not change early"),
                   **{"in": value})
        pulse = sum(1 << bit for bit in range(8) if (value >> bit) & 1 and not (previous >> bit) & 1)
        previous = value
        expect(dut.pedge, pulse, f"sample={value:02x}")


async def serial(dut):
    # Each tuple annotates an input sample with its independently known completion.
    samples = [(1, 0, None, 1), (1, 0, None, 0), (1, 0, None, 0)]

    def frame(byte, stop=1):
        samples.append((0, 0, None, 0))
        samples.extend(((byte >> bit) & 1, 0, None, 0) for bit in range(8))
        samples.append((stop, int(stop == 1), byte if stop else None, 0))

    for byte in (0x96, 0x00, 0xFF, 0x01, 0x80):
        frame(byte)  # No extra idle sample between valid frames.
    frame(0xA5, stop=0)
    samples.extend([(0, 0, None, 0)] * 13)
    samples.append((1, 0, None, 0))  # Recovery, not a valid completion.
    frame(0x3C)
    samples.extend([(0, 0, None, 0), (1, 0, None, 0), (0, 0, None, 0)])
    samples.extend([(0, 0, None, 1), (1, 0, None, 0)])  # Abort during payload.
    frame(0x62)
    for _ in range(50):
        samples.extend([(1, 0, None, 0)] * RNG.randrange(4))
        frame(RNG.randrange(256))
    # Reset at the stop edge suppresses completion.
    samples.append((0, 0, None, 0))
    samples.extend([(1, 0, None, 0)] * 8)
    samples.extend([(1, 0, None, 1), (1, 0, None, 0)])
    frame(0x4B)
    samples.extend([(1, 0, None, 0)] * 3)
    for cycle, (bit, done, byte, reset) in enumerate(samples):
        await tick(dut, **{"in": bit, "reset": reset})
        expect(dut.done, done, f"sample {cycle}; bit={bit}, reset={reset}")
        if done:
            expect(dut.out_byte, byte, f"completed frame at sample {cycle}")


@cocotb.test()
async def exercise_contract(dut):
    case = os.environ["PRACTICE_ID"]
    if case in {"03", "05", "06", "07", "08"}:
        dut.clk.value = 0
        cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await {"01": mux_slice, "02": decode, "03": byte_enable, "04": overflow,
           "05": counter, "06": shift, "07": edge, "08": serial}[case](dut)
