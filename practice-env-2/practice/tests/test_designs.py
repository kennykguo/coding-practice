"""Interface-level models for the five local design tasks; seed 426."""
from collections import deque
import json
import os
import random

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, ReadOnly, Timer

RNG = random.Random(426)


def value(signal):
    assert signal.value.is_resolvable, f"{signal._name} is {signal.value}; implement/reset the starter"
    return int(signal.value)


def expect(signal, expected, note=""):
    actual = value(signal)
    assert actual == expected, f"{note}: {signal._name}={actual:#x}, expected {expected:#x}"


async def initialize(dut, **inputs):
    dut.clk.value = 0
    dut.rst.value = 1
    for name, data in inputs.items():
        getattr(dut, name).value = data
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await RisingEdge(dut.clk)
    await ReadOnly()
    await FallingEdge(dut.clk)
    dut.rst.value = 0


async def check_stream(dut, capacity, minimum_age, tags=False):
    inputs = dict(in_valid=0, in_data=0, out_ready=0)
    if tags:
        inputs["in_tag"] = 0
    await initialize(dut, **inputs)
    queue = deque()
    pending = None
    sent = received = discarded = 0
    for cycle in range(900):
        await FallingEdge(dut.clk)
        reset = cycle in (80, 243)
        if pending is None and sent < 240 and (cycle < 60 or RNG.random() < .8):
            pending = ((sent * 37 + 11) & 255, sent & 15)
        ready = int(cycle >= capacity + 5 and
                    (cycle < 60 or sent == 240 or RNG.random() < .65))
        dut.rst.value = int(reset)
        dut.in_valid.value = int(pending is not None)
        dut.in_data.value = pending[0] if pending is not None else 0
        if tags:
            dut.in_tag.value = pending[1] if pending is not None else 0
        dut.out_ready.value = ready
        await ReadOnly()
        if reset:
            discarded += len(queue)
            queue.clear()
        else:
            valid = bool(queue and cycle - queue[0][0] >= minimum_age)
            expect(dut.out_valid, int(valid), f"cycle {cycle}: latency/valid")
            if valid:
                expect(dut.out_data, queue[0][1], "ordered head")
                if tags:
                    expect(dut.out_tag, queue[0][2], "tag alignment")
            pop = valid and ready
            expect(dut.in_ready, int(len(queue) < capacity or pop), "available capacity")
            if pop:
                queue.popleft()
                received += 1
            if pending is not None and value(dut.in_ready):
                queue.append((cycle, *pending))
                pending = None
                sent += 1
        await RisingEdge(dut.clk)
        await ReadOnly()
        valid_after = bool(queue and cycle + 1 - queue[0][0] >= minimum_age)
        expect(dut.out_valid, int(valid_after), "post-edge valid")
        if valid_after:
            expect(dut.out_data, queue[0][1], "post-edge head/stall stability")
            if tags:
                expect(dut.out_tag, queue[0][2], "post-edge tag")
        if sent == 240 and not queue:
            assert received + discarded == sent
            return
    raise AssertionError("stream did not drain")


async def check_arbiter(dut):
    await initialize(dut, in0_valid=0, in1_valid=0, in0_data=0, in1_data=0, out_ready=0)
    slot = None
    preferred = 0
    pending = [None, None]
    sent = [0, 0]
    total_in = total_out = discarded = 0
    for cycle in range(850):
        await FallingEdge(dut.clk)
        reset = cycle in (101, 267)
        for client in range(2):
            if pending[client] is None and sent[client] < 180:
                if cycle < 80 or RNG.random() < (.85 if client == 0 else .55):
                    pending[client] = (sent[client] * 29 + client * 101) & 255
            getattr(dut, f"in{client}_valid").value = int(pending[client] is not None)
            getattr(dut, f"in{client}_data").value = pending[client] or 0
        ready = int(cycle > 6 and (cycle < 80 or sum(sent) == 360 or RNG.random() < .65))
        dut.out_ready.value = ready
        dut.rst.value = int(reset)
        await ReadOnly()
        if reset:
            discarded += int(slot is not None)
            slot = None
            preferred = 0
        else:
            expect(dut.out_valid, int(slot is not None), "output occupancy")
            if slot is not None:
                expect(dut.out_data, slot[0], "ordered arbitration output")
                expect(dut.out_source, slot[1], "source travels with data")
            available = slot is None or ready
            winner = None
            if available:
                for client in (preferred, 1 - preferred):
                    if pending[client] is not None:
                        winner = client
                        break
            expect(dut.in0_ready, int(winner == 0), "client 0 selection")
            expect(dut.in1_ready, int(winner == 1), "client 1 selection")
            if slot is not None and ready:
                total_out += 1
                slot = None
            if winner is not None:
                slot = (pending[winner], winner)
                pending[winner] = None
                sent[winner] += 1
                total_in += 1
                preferred = 1 - winner
        await RisingEdge(dut.clk)
        await ReadOnly()
        expect(dut.out_valid, int(slot is not None), "post-edge occupancy")
        if slot is not None:
            expect(dut.out_data, slot[0], "post-edge data/stall stability")
            expect(dut.out_source, slot[1], "post-edge source")
        if sum(sent) == 360 and slot is None:
            assert total_out + discarded == total_in
            return
    raise AssertionError("arbiter did not drain both clients")


async def check_dot(dut, width):
    inputs = {f"{prefix}{i}": 0 for prefix in ("x", "w") for i in range(4)}
    await initialize(dut, in_valid=0, in_tag=0, **inputs)
    low, high = -(1 << (width - 1)), (1 << (width - 1)) - 1
    mask = (1 << (2 * width + 2)) - 1
    previous = None
    directed = [([low] * 4, [low] * 4), ([low] * 4, [high] * 4),
                ([high] * 4, [high] * 4), ([low, 1, -1, high], [high, -1, low, 0])]
    for cycle in range(270):
        await FallingEdge(dut.clk)
        if cycle < len(directed):
            xs, ws = directed[cycle]
        else:
            xs = [RNG.randint(low, high) for _ in range(4)]
            ws = [RNG.randint(low, high) for _ in range(4)]
        valid = int(cycle < 8 or (cycle < 265 and RNG.random() < .75))
        reset = cycle in (17, 122)
        tag = cycle & 15
        dut.in_valid.value = valid
        dut.in_tag.value = tag
        dut.rst.value = int(reset)
        for prefix, values in (("x", xs), ("w", ws)):
            for i, data in enumerate(values):
                getattr(dut, f"{prefix}{i}").value = data & ((1 << width) - 1)
        await RisingEdge(dut.clk)
        await ReadOnly()
        expect(dut.out_valid, int(previous is not None and not reset), "two-stage valid")
        if previous is not None and not reset:
            expect(dut.result, previous[0] & mask, "full signed dot product")
            expect(dut.out_tag, previous[1], "pipelined tag")
        previous = (sum(a * b for a, b in zip(xs, ws)), tag) if valid and not reset else None


async def check_scratchpad(dut):
    await initialize(dut, cmd_valid=0, cmd_write=0, cmd_addr=0, cmd_data=0,
                     rsp_ready=0, mem_rvalid=0, mem_rdata=0)
    memory = {}
    active = None
    source = None
    sent = completed = discarded = 0
    # The first eight commands initialize the physical-model memory through the DUT.
    commands = [(1, addr, (addr * 31 + 9) & 255) for addr in range(8)]
    commands += [(0, addr, 0) for addr in range(8)]
    commands += [(RNG.randrange(2), RNG.randrange(8), RNG.randrange(256)) for _ in range(100)]
    reset_phases = set()
    for cycle in range(1000):
        await FallingEdge(dut.clk)
        if active is None:
            phase = "idle"
        elif cycle == active["accepted"] + 1:
            phase = "issue"
        elif cycle < active["available"]:
            phase = "wait_read"
        else:
            phase = "response"
        reset = cycle >= 20 and phase not in reset_phases
        if reset:
            reset_phases.add(phase)
        # Retry canceled initialization commands so reads never depend on unknown storage.
        if source is None and sent < len(commands):
            source = commands[sent]
        dut.rst.value = int(reset)
        dut.cmd_valid.value = int(source is not None)
        # Unaccepted fields may change while busy to expose uncaptured live wires.
        cmd = source if source is not None else (1, 7, 0xEE)
        dut.cmd_write.value, dut.cmd_addr.value, dut.cmd_data.value = cmd
        ready = int(cycle % 19 > 6)
        dut.rsp_ready.value = ready
        await ReadOnly()
        read_return = None
        if reset:
            expect(dut.mem_en, 0, "reset suppresses memory side effects")
            if active is not None:
                discarded += 1
                # Retry a canceled initialization command so no unwritten address is read.
                if active["index"] < 8:
                    source = commands[active["index"]]
                    sent = active["index"]
                active = None
        else:
            expect(dut.cmd_ready, int(active is None), "only idle accepts a command")
            memory_due = active is not None and cycle == active["accepted"] + 1
            expect(dut.mem_en, int(memory_due), "one request, in the cycle after acceptance")
            response_due = active is not None and cycle >= active["available"]
            expect(dut.rsp_valid, int(response_due), "specified response latency")
            if response_due:
                expect(dut.rsp_data, active["response"], "response data/stall stability")
            if memory_due:
                write, addr, data = active["command"]
                expect(dut.mem_we, write, "captured write control")
                expect(dut.mem_addr, addr, "captured address")
                if write:
                    expect(dut.mem_wdata, data, "captured write data")
                    memory[addr] = data
                    active["response"] = 0
                else:
                    assert addr in memory, "test must initialize before reading"
                    read_return = memory[addr]
                    active["response"] = read_return
            if response_due and ready:
                completed += 1
                active = None
            # cmd_ready was checked before response removal: no same-edge overlap.
            if source is not None and value(dut.cmd_ready):
                write, addr, data = source
                active = dict(command=source, accepted=cycle,
                              available=cycle + (2 if write else 3),
                              response=None, index=sent)
                source = None
                sent += 1
        await RisingEdge(dut.clk)
        await ReadOnly()
        if reset:
            expect(dut.rsp_valid, 0, "reset clears pending response")
        # The synchronous memory responds AFTER the request edge, for the next edge.
        await Timer(1, unit="ns")
        dut.mem_rvalid.value = int(read_return is not None)
        dut.mem_rdata.value = read_return if read_return is not None else 0xE7
        if sent == len(commands) and active is None and source is None:
            assert completed > 90 and discarded > 0
            assert reset_phases == {"idle", "issue", "wait_read", "response"}
            return
    raise AssertionError("scratchpad controller did not complete commands")


@cocotb.test()
async def design_contract(dut):
    task = os.environ["PRACTICE_ID"]
    parameters = json.loads(os.environ.get("PRACTICE_PARAMS", "{}"))
    if task == "09":
        await check_stream(dut, 2, 2, tags=True)
    elif task == "10":
        await check_stream(dut, parameters["DEPTH"], 1)
    elif task == "11":
        await check_scratchpad(dut)
    elif task == "12":
        await check_arbiter(dut)
    elif task == "13":
        await check_dot(dut, parameters["W"])
    else:
        raise AssertionError(f"unknown design task: {task}")
