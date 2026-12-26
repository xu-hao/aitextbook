# Worked report: should a merge gate test two changes together?

This is an illustrative report that shows the shape of the
`technical-reports` procedure. The mechanism is small and self-contained; it does not
describe any particular product.

## Objective and tradeoffs

**Objective function** (the quantity to make as small as possible): the expected number
of gate runs needed to decide two waiting changes. *Expected* means the average over many
repeats, weighted by probability: if a decision costs 1 run half the time and 3 runs half
the time, its expected cost is 2.

**Tradeoff:** batching saves runs when changes usually pass, and wastes them when changes
often fail. It also lets one bad change delay the verdict on a good one.

**Assumptions:**

1. Each change fails with the same probability $p$. With $p = 0.1$, about 1 change in 10
   fails.
2. Failures are **independent**: one change failing says nothing about the other. At
   $p = 0.1$, both fail with probability $0.1 \times 0.1 = 0.01$.
3. A failure belongs to a change on its own: two changes that pass alone also pass
   together, and the gate does not flake.
4. Every run costs the same.

## Derivation

Write $q = 1 - p$ for the probability that a change passes. Run changes A and B together
first. If that fails, run A alone. There are three outcomes:

- Both pass, probability $q^2$: **1** run.
- A passes and B fails, probability $qp$: **2** runs. B is **deduced** to be bad without
  running it, because something failed and it was not A. This is **deductive binary
  splitting**: halve a failed batch and infer a verdict where the logic allows.
- A fails, probability $p$: **3** runs, because B is still unknown.

The probabilities add to 1, since $q^2 + qp + p = q(q + p) + p = 1$. Multiply each cost
by its probability and add:

$$
E(p) = q^2 + 2qp + 3p = 3 - q - q^2
$$

Testing one at a time always costs 2 runs. Batching pays only when $E(p) < 2$, that is
when $q^2 + q > 1$, which solves to

$$
p < \frac{3 - \sqrt{5}}{2} \approx 0.382
$$

This is the **golden-ratio threshold**: $q$ must exceed $1/\varphi \approx 0.618$, where
$\varphi = (1 + \sqrt{5})/2$ is the golden ratio.

**What breaks without the deduction:** if both changes are always run after a failed
batch, the cost is $q^2 + 3(1 - q^2)$ and the threshold drops from 0.382 to 0.293. At
$p = 0.3$ that version costs more than not batching at all.

**Monotonicity** (the output only ever moves one way as the input rises): $E(p)$ rises
with $p$, so one threshold is enough.

| p | Expected runs, with deduction | Expected runs, run both | One at a time | Batch two? |
| --- | --- | --- | --- | --- |
| 0.0 | 1.000 | 1.000 | 2 | yes |
| 0.1 | 1.290 | 1.380 | 2 | yes |
| 0.2 | 1.560 | 1.720 | 2 | yes |
| 0.3 | 1.810 | 2.020 | 2 | yes |
| 0.4 | 2.040 | 2.280 | 2 | no |
| 0.5 | 2.250 | 2.500 | 2 | no |
| 1.0 | 3.000 | 3.000 | 2 | no |

## Estimating p from history

Nobody knows $p$; estimate it from past outcomes. The raw ratio failures/runs breaks at
the start: it is 0/0 with no runs, and 100% after a single failure.

**Laplace's Rule of Succession** uses (failures + 1)/(runs + 2). It is the **posterior
mean** (the average belief after seeing the data) under a **uniform Beta(1,1) prior**
(before any data, every $p$ from 0 to 1 is equally likely). With no runs it gives 0.5,
and after one failure 0.667.

A plain count never forgets. After 1000 passes with no forgetting, a change that breaks
everything would need 618 straight failures to stop batching. **Exponential decay** fades
old outcomes: each new outcome multiplies earlier weight by $\lambda$. The **half-life**
$h$ is the age at which an outcome counts half, so $\lambda = 0.5^{1/h}$; for
$h = 10$ runs, $\lambda \approx 0.933$. With $F$ the decayed failures, $W$ the decayed
run count, and $x$ equal to 1 for a failure and 0 for a pass:

$$
F \leftarrow \lambda F + x, \qquad W \leftarrow \lambda W + 1, \qquad
\hat{p} = \frac{F + 1}{W + 2}
$$

The hat in $\hat{p}$ marks an estimate of $p$, not the true value. $W$ is the
**effective sample size** in the sense of total weight: how many fresh runs the faded
history is worth. It climbs toward the **geometric-series asymptote**
$1 + \lambda + \lambda^2 + \dots = 1/(1 - \lambda)$ and never passes it. (Kish's
effective sample size, the square of the summed weights over the sum of their squares, is
a different quantity; say which one you mean.)

| Quantity | Value |
| --- | --- |
| Batching threshold with deduction | 0.382 |
| Batching threshold running both | 0.293 |
| Total-weight asymptote, half-life 10 | 14.93 |
| Kish effective sample size at that asymptote | 28.87 |
| Lowest reachable estimate, half-life 10 | 0.059 |

The last row is a floor: even endless passes leave $\hat{p}$ at
$1/(W + 2) \approx 0.059$. That is harmless against a threshold of 0.382. A mechanism
with a threshold of 0.05 built on this estimator would never activate.

## Implementation

```python
import math

THRESHOLD = (3 - math.sqrt(5)) / 2


def expected_runs(p, deduce=True):
    q = 1 - p
    if deduce:
        return q * q + 2 * q * p + 3 * p
    return q * q + 3 * (1 - q * q)


def estimate(history, half_life=10):
    """history lists outcomes oldest first: 1 is a failure, 0 a pass."""
    keep = 0.5 ** (1 / half_life) if half_life else 1.0
    failures = weight = 0.0
    for failed in history:
        failures = keep * failures + failed
        weight = keep * weight + 1
    return (failures + 1) / (weight + 2)


def should_batch(history, waiting=2, half_life=10):
    return waiting >= 2 and estimate(history, half_life) < THRESHOLD
```

## Scenarios

In the tables, `P` is a passed run and `F` a failed one, oldest first. The half-life is
10 runs unless a column says otherwise.

### Cold start and short histories

| History | Estimate | Batch two? |
| --- | --- | --- |
| (empty) | 0.500 | no |
| `P` | 0.333 | yes |
| `F` | 0.667 | no |
| `PP` | 0.254 | yes |
| `PF` | 0.509 | no |
| `FP` | 0.491 | no |
| `FF` | 0.746 | no |

With no history the mechanism **does not activate**: 0.5 is above the threshold. It is
not stuck there, because changes run one at a time still record outcomes. `PF` scores
higher than `FP` because the newer outcome weighs more.

### Sudden failure onset after 100 passes

| Consecutive failures | Estimate | Batch two? |
| --- | --- | --- |
| 0 | 0.059 | yes |
| 1 | 0.118 | yes |
| 3 | 0.225 | yes |
| 6 | 0.359 | yes |
| 7 | 0.398 | no |
| 8 | 0.435 | no |

Batching survives six straight failures. That delay is the price of not reacting to
isolated ones.

### Recovery after 100 passes and then 20 failures

| Passes after the failures | Estimate | Batch two? |
| --- | --- | --- |
| 0 | 0.721 | no |
| 1 | 0.676 | no |
| 5 | 0.527 | no |
| 10 | 0.390 | no |
| 11 | 0.368 | yes |

### Steady flake patterns

Each pattern repeats until the estimate settles into a cycle; the columns give the range
over one cycle.

| Repeating pattern | Lowest estimate | Highest estimate | Batch two? |
| --- | --- | --- | --- |
| `PPPPPPPPPF` | 0.122 | 0.177 | yes |
| `PPPF` | 0.257 | 0.303 | yes |
| `PPF` | 0.333 | 0.374 | yes |
| `PF` | 0.485 | 0.515 | no |

None of these patterns flaps across the threshold, but `PPF` comes within 0.008 of it: a
slightly worse flake rate would switch the decision back and forth.

### Choosing the half-life

| Half-life | Estimate after 100 passes | Failures that stop batching | Passes to resume then |
| --- | --- | --- | --- |
| 5 | 0.103 | 4 | 2 |
| 10 | 0.059 | 7 | 1 |
| 20 | 0.033 | 14 | 2 |
| none | 0.010 | 62 | 1 |

A short half-life detects trouble sooner and reacts more to noise.

### When it must not activate

- Only one change is waiting: `should_batch(history, waiting=1)` is false for any
  history. Holding a change until a partner arrives would trade latency the objective
  does not count.
- No history, or an estimate at or above 0.382.
- The two changes cannot be combined, for example because they conflict. The function
  above does not check this; the caller must.

## Limits

| Reality gap | What goes wrong | What bounds it |
| --- | --- | --- |
| Correlated failures, such as a broken shared dependency | Both fail; batching costs 3 runs where one at a time costs 2 | The estimate rises and stops batching after a delay (7 failures in the scenario above) |
| The pair fails only together, or the gate flakes | A passes alone and B is rejected although B is fine; the false failure also enters the history | Nothing in this mechanism. Running B alone before rejecting it would restore safety and lower the threshold to 0.293 |
| Changes differ in risk | With pass probabilities $q_A$ and $q_B$, the cost is $3 - q_A - q_A q_B$, so one shared $p$ can decide wrongly | Test the safer change first; estimate per author or area if the data supports it |
| Runtimes differ | Fewer runs can still mean more waiting | Nothing here; measure latency separately |
| Decayed counts are not an exact Bayesian posterior | $\hat{p}$ is a heuristic, with no calibrated confidence interval | The half-life is the only tuning knob, default 10 |

## Verification

Run the implementation block above and recompute every table from it. In this plugin's
repository, the package tests do that. In your own project, import the real implementation
instead of a copy in the report.
