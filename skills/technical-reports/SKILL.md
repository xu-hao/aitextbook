---
name: technical-reports
description: "Use when creating or updating a repository's core mechanism, algorithm, estimator, scheduler, protocol, engineering design, or mathematical or statistical model, or when asked to explain how one works. Write or revise a first-principles educational technical report under docs/ with the objective function and tradeoffs, precise terms taught inline with verified numeric examples, a step-by-step derivation, worked scenarios including when it must not trigger, honest model limits, and numbers verified against the code."
---

# Educational technical reports

Write for a competent engineer who has no specialist background in the mathematics.
After reading, they should be able to use the real vocabulary, recompute one decision by
hand, and say when not to trust the mechanism.

## Scope the report

- A report is due when you create or change a **mechanism**: a formula, threshold,
  estimator, scheduling or ordering rule, retry or backoff policy, protocol, or model
  whose behavior a reader cannot predict from its interface.
- It is not due for plain wiring, configuration reference, or a fix that leaves behavior
  and every published number unchanged.
- Look for an existing report first and update it. Keep one report per mechanism, at
  `docs/<mechanism>.md` unless the project has its own convention.
- Read the implementation before writing. Describe what the code does; where it differs
  from what was intended, say so or fix it. Label an unimplemented design as a design and
  its numbers as predictions.
- Explicit owner instructions and project documentation conventions take precedence.

## 1. State the objective and the tradeoffs first

Open with these, before any formula:

- **Objective function**, the quantity the mechanism makes as small or as large as it
  can: "minimizes the expected number of gate runs per change". Name the unit (runs,
  milliseconds, bytes, false positives per thousand).
- **What it trades away**: throughput for tail latency, memory for speed, faster
  detection for more false alarms. Give the size of the trade where you can.
- **Assumptions**, as a numbered list: independent failures, equal runtimes, stationary
  arrival rate. Section 5 returns to each one.

## 2. Keep the precise terms and teach each one where it first appears

Two rules, both required:

1. Never hide or dumb down a real term. A reader needs the word to search for it, to read
   the literature, and to talk to a specialist.
2. Never leave a specialist term or symbol unexplained. At its first appearance, give
   plain engineering intuition **and** a concrete number.

| Term | Plain meaning | Number to show |
| --- | --- | --- |
| Uniform Beta(1,1) prior | The belief before any data: every failure rate from 0% to 100% is equally likely | Average guess 50% |
| Posterior mean | The average of that belief after updating it with data | 1 failure in 1 run: (1+1)/(1+2) = 0.667 |
| Laplace's Rule of Succession | The posterior mean under that prior: (failures + 1)/(runs + 2), never exactly 0 or 1 | 0 failures in 8 runs: 1/10, not 0 |
| Exponential decay, half-life | Old observations fade by a constant factor per step; the half-life is the age at which one counts half | Half-life 10 runs: age 10 counts 0.5, age 20 counts 0.25 |
| Effective sample size | How many fresh observations the faded history is worth. Conventions differ, so define yours | Half-life 10: 20 runs have total weight 11.2 |
| Geometric-series asymptote | The ceiling that total weight approaches, 1/(1 − λ) for decay factor λ | λ = 0.933 (half-life 10): never above 14.9 |
| Deductive binary splitting | Halve a failed batch and infer a half's verdict from the other's when you can, without running it | 8 items, exactly 1 bad: 3 more runs, against 6 running both halves |
| Golden-ratio threshold | (3 − √5)/2, the failure probability where testing two together stops paying | Batch two below 0.382, not above |
| Suffix-max | For each position, the largest value from there to the end | [3, 9, 2, 5] gives [9, 9, 5, 5] |
| Monotonicity | Raising one input never moves the output the other way | Expected runs rise from 1.290 at p = 0.1 to 1.810 at p = 0.3 |

Define every symbol before using it, and keep one name per quantity. When a familiar
word has a narrower technical meaning here, state that meaning.

## 3. Derive the formula from the smallest case

- Start where a reader can enumerate everything: 2 items, 0 runs, 1 failure. List the
  outcomes with their probabilities and costs, and check the probabilities add to 1.
- Show the arithmetic, then generalize one step at a time.
- For **every term** say why it is there, and what breaks if it is omitted or naively
  combined, with the number that goes wrong. "Without the +2 the estimate at zero runs is
  0/0" teaches; "added for smoothing" does not.
- Say which steps are exact and which are approximations or heuristics.

## 4. Work the scenarios and corner cases

Give concrete tables with inputs, intermediate values, and the resulting decision. Cover
each row below, or say why it cannot happen:

| Scenario | What the reader learns |
| --- | --- |
| Healthy steady operation | The normal values and decision |
| Sudden failure onset | How many events until the decision flips |
| Steady noise or flake rate | Whether it settles, oscillates, or flaps across a threshold |
| Recovery | How many good events undo a bad streak |
| Cold start, empty history | What happens with no data, and how it escapes that state |
| Must **not** activate | Inputs where acting would be wrong, and why the mechanism stays quiet |

Also test the edges: at the threshold, one item, zero capacity, the largest supported
size. Include a comparison with the simplest alternative so the gain is visible.

## 5. State the model's limits honestly

For each assumption, say how real systems break it and what happens then. Check at least:
correlated failures, non-uniform runtimes, discrete rounding, arrival and compatibility
bounds (the math wants more items than are waiting or can be combined), stale or missing
data, and adversarial input where it applies.

For each gap, name the safeguard that bounds the blast radius: the setting, its default,
and the worst case it still allows. If nothing bounds it, write that.

## 6. Verify, link, and render

**Verify every number.** Compute each table and quoted figure by running the
implementation, never by hand. Keep a test or script that recomputes the tables, so a
code change that moves a number fails a check. State how to rerun it. If you could not
verify a number, remove it or mark it unverified.

**Link it.** Link the report from the project's main reference or guide page for that
mechanism, and from the docs index or toctree.

**Render it** for both plain Markdown viewers and Sphinx or Read the Docs:

- Write inline math as `$p$` and display math as `$$ ... $$` with a blank line on each
  side.
- With `myst_parser`, dollar math is **off** by default, and a warning-free build still
  succeeds while printing the raw dollar signs. Enable it in `conf.py`:

  ```python
  myst_enable_extensions = ["dollarmath"]  # add "amsmath" for \begin{align}
  myst_fence_as_directive = ["math"]       # if you use ```math fences
  ```

- Escape a literal dollar sign as `\$`. Keep a literal `|` out of math inside tables.
- Build with warnings as errors (`sphinx-build -W`), then open the built page and look at
  the equations and tables.

## Check the report before handing it off

- Can a reader say what is optimized, at what cost, under which assumptions, from the
  first screen?
- Does every term and symbol have intuition and a number at first use?
- Can a reader reproduce one decision with pencil and paper?
- Is there a case where the mechanism must not act, and a cold-start case?
- Does every limit name its safeguard or say there is none?
- Which command recomputes the numbers, and did it pass on this revision?
- Is the report linked, and did you see the rendered math?

For a complete short report in this shape, read
[a worked report](references/worked-report.md).
