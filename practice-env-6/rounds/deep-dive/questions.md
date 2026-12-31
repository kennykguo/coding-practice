# Deep dive: project presentation

Format: 15 minutes of talk, at most 6 slides, then about 30 minutes of questions from all interviewers.
A short paragraph on the topic is due **January 5**. Project: the small tensor accelerator.

The audience builds software infrastructure for model training. Most of them do not design hardware. They
will judge how you reason, how you measured, and what you would do differently. Use hardware words only
after you have said the same thing in systems words (a pipeline stall is backpressure, the unified buffer
is shared state with contention, an instruction is a message format).

## Six slides

1. **Problem and goal.** What it computes, for what workload, and the one number you wanted to reach.
2. **Architecture in one picture.** Compute elements, the unified buffer, control. One request (one matrix
   multiply) traced through it.
3. **The hard decision.** One design choice with real alternatives (for example the wide instruction
   format, or one shared buffer against separate ones). What you chose, what you gave up.
4. **Measurements.** A table of real numbers from simulation. See the list below.
5. **What went wrong.** One bug or one wrong assumption, how you found it, what you changed.
6. **What is next, and what you would do differently.** Include the limit of the current design.

## Numbers to collect before January 4

Run the simulations now. A number you measured is worth more than three you estimated.

- Cycles for one matrix multiply, for at least three sizes. Compare with the theoretical minimum.
- Utilization of the compute elements: busy cycles ÷ total cycles.
- Throughput achieved ÷ throughput possible, and where the difference goes.
- Stall cycles, split by cause (waiting for data, waiting for the buffer, control).
- Conflicts on the shared buffer: how often two parties want it in the same cycle.
- Comparison with a simple software baseline on the same operation (state the conditions fairly).
- Size of the test suite and what it covers. How you know the result is correct.
- One "before and after" from a change you made.

## Paragraph (due January 5)

Four sentences: what you built, the hardest design problem in it, how you measured the result (with one
number), and what the talk will cover.

## Questions

- Why did you build this? What did you want to learn?
- What is the one number you are most proud of, and how did you measure it?
- Where is the bottleneck right now? How do you know?
- What is the theoretical best for that operation, and why are you not there?
- Why one shared buffer and not separate ones? What would change your mind?
- Why is the instruction that wide? What did a narrower one cost you?
- Two parts want the same memory in the same cycle. What happens?
- How did you test it? How do you know a passing test means it is correct?
- What was the worst bug? How long did it take, and how did you find it?
- What did you get wrong in the first design?
- If you had three more months, what would you build next?
- If you started again today, what would you do differently?
- How does this scale to ten times as many compute elements? What breaks first?
- What is the software analogy for a pipeline stall? Where have you seen the same problem in a distributed system?
- How would you schedule work for a thousand of these devices?
- Which part did you build yourself, and which part came from others or from a reference design?
- What trade-off did you make between area, speed and simplicity? Give numbers.
- How would a compiler or a runtime target this? What is the interface?
- What does a failed operation look like? Can the system recover in the middle of one?
- How does your work on real accelerators relate to this small one? What surprised you?
- Explain the whole design to me in one minute, as if I had never seen hardware.
- What is the weakest part of this project?
- You said the utilization was that number. Why not higher? What would it take to double it?
- How did you decide what not to build?
- What would you measure next that you have not measured yet?
