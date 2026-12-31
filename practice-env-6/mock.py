#!/usr/bin/env python3
"""Mock timer for whiteboard and pseudocode rounds. No code is graded: you talk and draw.

  python3 mock.py list                      rounds and whether you have done them
  python3 mock.py jobs/01                   one 45-minute round
  python3 mock.py deep-dive                 15-minute talk, then 30 minutes of questions
  python3 mock.py onsite jobs/04 deep-dive pseudocode/05 pipeline/04
                                            four rounds with 15-minute breaks
  python3 mock.py drill [topic]             recall cards (topics: files in cards/)

During a round, type a clarifying question and press Enter. If the interviewer has an
answer, you get it. Other input: t = time, done = end the round early.
MOCK_SPEED=60 makes one minute pass in one second (to try the tool).
"""
import datetime
import glob
import os
import random
import select
import sys
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
SPEED = float(os.environ.get("MOCK_SPEED", "1"))
ROUND_MIN = 45
BREAK_MIN = 15

DESIGN_PHASES = [
    (0, "Clarify. Turn the ask into 2 or 3 key requirements. Say your assumptions."),
    (5, "Scale and interfaces. Two or three numbers, then the API."),
    (10, "Draw the boxes. Then trace ONE request from start to end."),
    (20, "Failures. Kill each box in turn. Retries, duplicates, half-done work."),
    (35, "Scaling and bottlenecks. What breaks first at 10x?"),
    (42, "Summarize. Name the weakest part of your design yourself."),
]
PSEUDO_PHASES = [
    (0, "Clarify the interface and the guarantees. Write two example runs."),
    (5, "Write the simplest correct version. One lock is fine."),
    (20, "Trace two overlapping transactions by hand. Find what breaks."),
    (28, "Improve concurrency. Keep it correct at each step."),
    (40, "Say what you would test and what is still weak."),
]


def sections(path):
    out, name = {}, None
    with open(path) as f:
        for line in f:
            if line.startswith("## "):
                name = line[3:].strip().lower()
                out[name] = []
            elif name:
                out[name].append(line.rstrip("\n"))
    return out


def bullets(lines):
    return [l[2:].strip() for l in lines if l.startswith("- ")]


def find_round(name):
    name = name.strip("/")
    if name == "deep-dive":
        return os.path.join(ROOT, "rounds", "deep-dive")
    hits = sorted(glob.glob(os.path.join(ROOT, "rounds", name + "*")))
    hits = [h for h in hits if os.path.isdir(h)]
    if len(hits) != 1:
        sys.exit(f"No single round matches '{name}'. Try: python3 mock.py list")
    return hits[0]


def say(text):
    print(f"\n\a>>> {text}\n", flush=True)


def clock(minutes, events, on_line=None):
    """Run for `minutes`. `events` is a list of (minute, text). Returns minutes used."""
    events = sorted(events)
    start = time.time()
    stdin_open = True
    while True:
        elapsed = (time.time() - start) * SPEED / 60
        while events and events[0][0] <= elapsed:
            m, text = events.pop(0)
            say(f"[{m:02d}:00] {text}")
        if elapsed >= minutes:
            return minutes
        if stdin_open:
            ready, _, _ = select.select([sys.stdin], [], [], 1.0)
            if ready:
                line = sys.stdin.readline()
                if line == "":
                    stdin_open = False
                    continue
                line = line.strip()
                if line.lower() == "done":
                    return elapsed
                if line.lower() == "t":
                    print(f"    {int(elapsed)} of {minutes} minutes used")
                elif line and on_line:
                    on_line(line)
        else:
            time.sleep(1.0)


def ask(prompt, eof=""):
    try:
        return input(prompt).strip().lower()
    except EOFError:
        return eof


def log(name, got, total, missed, used):
    path = os.path.join(ROOT, "log.md")
    new = not os.path.exists(path)
    with open(path, "a") as f:
        if new:
            f.write("# Mock log\n\n| Date | Round | Score | Minutes | Missed |\n|---|---|---|---|---|\n")
        day = datetime.date.today().isoformat()
        f.write(f"| {day} | {name} | {got}/{total} | {int(used)} | {'; '.join(missed)} |\n")


def score(name, rubric, used):
    if not rubric or not sys.stdin.isatty():
        return
    print("\nScore yourself. Answer y only if you said it aloud or drew it.\n")
    missed = []
    for item in rubric:
        if ask(f"  {item}  [y/n] ") != "y":
            missed.append(item)
    got = len(rubric) - len(missed)
    print(f"\n{got}/{len(rubric)}. Saved to log.md.")
    log(name, got, len(rubric), missed, used)


def run_round(path):
    name = os.path.relpath(path, os.path.join(ROOT, "rounds"))
    if name == "deep-dive":
        return run_deep_dive(path)
    key = sections(os.path.join(path, "key.md"))
    with open(os.path.join(path, "prompt.md")) as f:
        prompt = f.read()
    clarify = []
    for b in bullets(key.get("clarify", [])):
        if "|" in b:
            words, answer = b.split("|", 1)
            clarify.append(([w.strip().lower() for w in words.split(",")], answer.strip()))
    curve = []
    for b in bullets(key.get("curveballs", [])):
        if b.startswith("[") and "]" in b:
            m, text = b[1:].split("]", 1)
            curve.append((int(m), "INTERVIEWER: " + text.strip()))
    phases = PSEUDO_PHASES if name.startswith("pseudocode") else DESIGN_PHASES
    events = [(m, "PHASE: " + t) for m, t in phases] + curve

    print("=" * 78)
    print(prompt.strip())
    print("=" * 78)
    print("Paper or whiteboard only. Talk aloud. Type a question to ask the interviewer.")
    ask("Press Enter to start the clock. ")

    def on_line(line):
        low = line.lower()
        hits = [a for words, a in clarify if any(w in low for w in words)]
        if hits:
            for a in hits:
                print(f"    INTERVIEWER: {a}")
        else:
            print("    INTERVIEWER: Up to you. State an assumption and move on.")

    used = clock(ROUND_MIN, events, on_line)
    say("Time. Pens down.")
    score(name, bullets(key.get("rubric", [])), used)
    print(f"\nNow read {os.path.join('rounds', name, 'key.md')} and redraw the parts you missed.")
    print(f"Compare your drawing with {os.path.join('rounds', name, 'diagram.excalidraw')}.")


def run_deep_dive(path):
    qs = bullets(sections(os.path.join(path, "questions.md")).get("questions", []))
    random.shuffle(qs)
    print("=" * 78)
    print("Deep dive: 15 minutes to present (6 slides at most), then 30 minutes of questions.")
    print("Stand up and present aloud. Record yourself if you can.")
    print("=" * 78)
    ask("Press Enter to start the clock. ")
    events = [(0, "Present."), (12, "Three minutes left in the talk."), (15, "Talk over. Questions start.")]
    events += [(15 + 2 * i, "INTERVIEWER: " + q) for i, q in enumerate(qs[:15], start=0)]
    events = [(m, t) for m, t in events if m < ROUND_MIN]
    clock(ROUND_MIN, events)
    say("Time.")
    print("Write down the two questions you answered worst. Prepare a number for each.")


def run_onsite(names):
    paths = [find_round(n) for n in names]
    for i, p in enumerate(paths):
        print(f"\n##### Round {i + 1} of {len(paths)} #####")
        run_round(p)
        if i + 1 < len(paths):
            print(f"\nBreak: {BREAK_MIN} minutes. Leave the desk. Type done to skip.")
            clock(BREAK_MIN, [(BREAK_MIN - 2, "Two minutes to the next round.")])


def run_list():
    done = ""
    if os.path.exists(os.path.join(ROOT, "log.md")):
        with open(os.path.join(ROOT, "log.md")) as f:
            done = f.read()
    for d in sorted(glob.glob(os.path.join(ROOT, "rounds", "*", "*", "prompt.md"))):
        name = os.path.relpath(os.path.dirname(d), os.path.join(ROOT, "rounds"))
        with open(d) as f:
            title = f.readline().lstrip("# ").strip()
        mark = "x" if f"| {name} |" in done else " "
        print(f"  [{mark}] {name:<34} {title}")
    print("  [ ] deep-dive")


def run_drill(topics):
    files = sorted(glob.glob(os.path.join(ROOT, "cards", "*.md")))
    if topics:
        files = [f for f in files if os.path.basename(f)[:-3] in topics]
    if not files:
        sys.exit("No such topic. Topics: files in cards/")
    cards = []
    for path in files:
        q, a = None, []
        with open(path) as f:
            for line in list(f) + ["\n"]:
                if line.startswith("Q: "):
                    q, a = line[3:].strip(), []
                elif line.startswith("A: "):
                    a = [line[3:].rstrip()]
                elif line.strip() == "":
                    if q and a:
                        cards.append((q, "\n   ".join(a)))
                    q, a = None, []
                elif a:
                    a.append(line.rstrip())
    random.shuffle(cards)
    print(f"{len(cards)} cards. Answer ALOUD in two or three sentences, then press Enter. q = quit.\n")
    rounds = 0
    while cards:
        missed = []
        for q, a in cards:
            print("Q: " + q)
            if ask("", "q") == "q":
                return
            print("A: " + a)
            got = ask("Did you say it? [y/n/q] ", "q")
            if got == "q":
                return
            if got != "y":
                missed.append((q, a))
            print()
        rounds += 1
        if missed:
            print(f"--- {len(missed)} missed. Again. ---\n")
        cards = missed
    print(f"All cards answered after {rounds} pass(es).")


def main():
    args = sys.argv[1:]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
    elif args[0] == "list":
        run_list()
    elif args[0] == "drill":
        run_drill(args[1:])
    elif args[0] == "onsite":
        run_onsite(args[1:])
    else:
        run_round(find_round(args[0]))


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nStopped.")
