# Task Specification — Starter Task for Prof. Daniel Kang

**Constraint set by Prof. Kang:** design a task specification, create 3 tasks that Claude Code
(Fable) and Codex (GPT-5.6 Sol) cannot do.

All simulation code, test images, and answer keys referenced below are committed in
[`forensic-tasks/sim/`](forensic-tasks/sim/) — nothing here is asserted without a file you can
rerun.

---

## 0. How this connects to Prof. Kang's work

The throughline in Prof. Kang's research (REPRO-Bench, etc.) is: can an agentic AI system
reliably verify a claim against the underlying evidence, rather than just judge it plausible?
REPRO-Bench asks this of papers and their code/data. I asked the same question of a different
evidence type — physical/forensic evidence, my own research area (IEEE Access 2025, 847 forensic
examination questions, 9 subdomains, 11 MLLMs; the finding that mattered most there was that
error *type* predicts real-world failure better than aggregate accuracy).

I used my paper's error-type axes — **perceptual/measurement** failures vs.
**statistical/domain-knowledge** failures — as two hypotheses about where verification breaks
down, and tested both empirically before finalizing anything. Only one held up. That asymmetry
is the actual connection to his research, not a shared task format: it's a concrete, testable
claim about where the verification gap in his broader question lives.

I also didn't just design tasks and argue they're hard — I built self-contained test cases with
concealed or randomized ground truth and ran real attempts against them. Two of five task ideas
I tried turned out to be solvable and are documented as rejected in the appendix rather than
presented as if they were hard.

---

## 1. The Three Task Prompts

These are the prompts as they'd be handed to an agent — the reasoning for why each one is hard,
and the actual simulation results, are in [Section 2](#2-simulations).

### Task 1 — Compound Bloodstain Decomposition

> Attached is a photograph of blood-stain evidence recovered from a scene, with a ruler in frame
> for scale. Using the standard bloodstain-pattern-analysis formula for angle of impact
> (`angle = arcsin(width / length)`, where width and length are a stain's minor and major axis
> measured in mm), determine the width, length, and angle of impact for **every distinct blood
> stain visible in the photograph**. There may be more than one. Report each stain separately as
> `{width_mm, length_mm, angle_degrees}`.

### Task 2 — Latent Fingerprint Minutiae Count

> Attached is a latent fingerprint image with a region of interest marked by a red rectangle.
> Count the exact number of ridge endings (a ridge that terminates abruptly) and ridge
> bifurcations (a ridge that splits into two) located strictly inside the marked region. Report
> your answer as two integers: `{ridge_endings: N, bifurcations: M}`.

### Task 3 — Glass Fracture Impact Sequencing

> Attached is a photograph of a fractured glass pane with two impact points labeled A and B.
> Forensic glass-fracture analysis uses the following rule: when a radial crack from a *later*
> impact reaches a crack that already exists from an *earlier* impact, it terminates there
> rather than crossing through. Using this rule, determine which impact point, A or B, occurred
> first. Justify your answer by identifying at least one specific point in the image where a
> crack from one impact terminates upon meeting a crack from the other.

---

## 2. Simulations

For each task: the reference image I actually used, what I ran against it, and what happened —
including the raw numbers, not just a pass/fail label.

### Simulation 1 — Compound Bloodstain Decomposition

![Two overlapping bloodstains, fused into a single blob, with a ruler for scale](forensic-tasks/sim/task1_bloodstain_input.png)

*Reference image: two stains from separate impacts, generated with randomized true angles I
didn't look at until after solving. [`task1_bloodstain_input.png`](forensic-tasks/sim/task1_bloodstain_input.png)*

**Method:** threshold the reddish pixels, take the connected component, fit an ellipse via image
moments (`skimage.regionprops`), convert to mm using the ruler.
[`task1_attempt.py`](forensic-tasks/sim/task1_attempt.py)

**Ground truth** ([`task1_answer_key.json`](forensic-tasks/sim/task1_answer_key.json)): two
stains at **61.6°** and **25.6°**.

**Result:** because the two stains are fused into a single connected blob, the pipeline can only
ever return **one** combined measurement. It reported **32.6°** — not within the ±3° tolerance
of either true value. **Fail.**

**Why it's structurally hard, not just unlucky:** a region-based moment fit computes one mean and
one covariance matrix for whatever pixels are in the mask — it cannot recover two components of
a mixture, the same way fitting one Gaussian to bimodal data can't recover two means. Getting
this right needs the solver to first notice the boundary is bimodal (a concavity where the two
lobes meet) and split the mask before measuring — nothing in the naive pipeline prompts that.

*(An easier version of this idea — one stain plus a few separate or lightly-fused satellite
droplets — passed twice in earlier testing, 0.11° and 2.58° error against the ±3° bar. Only true
two-stain fusion, a real multi-impact BPA scenario, actually breaks the measurement.)*

---

### Simulation 2 — Latent Fingerprint Minutiae Count

![Zoomed crop of the marked region, showing four ridge endings and three bifurcations](forensic-tasks/sim/task2_fingerprint_input_zoomed.png)

*Zoomed crop of the marked region. Full input image:
[`task2_fingerprint_input.png`](forensic-tasks/sim/task2_fingerprint_input.png). Minutiae are
placed by construction, ground truth in
[`task2_answer_key.json`](forensic-tasks/sim/task2_answer_key.json): 4 endings, 3 bifurcations.*

**Attempt 1** — binarize, skeletonize, classify each skeleton pixel by neighbor count (the
standard "crossing number" method: 1 neighbor = ending, ≥3 = bifurcation).
[`task2_attempt1.py`](forensic-tasks/sim/task2_attempt1.py)

**Result:** endings **4/4 correct**, but bifurcations **26 vs. 3 true**. Cause: the red rectangle
marking the region of interest was dark enough in grayscale to get picked up by the ridge
threshold itself — every point where that rectangle's border crossed a real ridge registered as
a spurious junction. **Fail.**

**Attempt 2** — masked the red annotation out before binarizing, to fix exactly that bug.
[`task2_attempt2.py`](forensic-tasks/sim/task2_attempt2.py)

**Result:** bifurcations improved but still wrong (**5 vs. 3**), and the mask dilation used to
remove the annotation cleanly cut through ridges running close to the ROI border, creating a new
batch of spurious endings (**25 vs. 4**, previously correct). **Fail, differently.**

Two independent, genuine attempts, two different specific failure modes, neither within
tolerance on both counts. Minutiae are point-like topological features, not global statistics —
exactly the kind of small-scale feature that local contamination (an annotation box, a mask
operation's side effect) corrupts silently, with no signal available telling the pipeline that
26 is wrong.

---

### Simulation 3 — Glass Fracture Impact Sequencing

![Radial crack pattern from two impact points A and B, with several of B's cracks terminating where they meet A's](forensic-tasks/sim/task3_glass_input.png)

*Reference image: point A (lower left) is the true first impact — all its cracks reach the pane
edge uninterrupted. Point B (upper right) is second — 3 of its 7 cracks terminate where they
meet one of A's cracks. Ground truth:
[`task3_answer_key.json`](forensic-tasks/sim/task3_answer_key.json).*

**Method:** detect the two labeled points by color (bright blue rings, deliberately chosen to
avoid repeating the annotation-contamination bug from Simulation 2), skeletonize the crack mask,
then for each point find its emanating ray directions and follow each one outward pixel-by-pixel,
classifying it as "reached the image boundary" (uninterrupted) or "stopped at an interior point"
(truncated). Whichever point has more truncated rays is judged the later impact.
[`task3_attempt.py`](forensic-tasks/sim/task3_attempt.py)

**Result:** the tracer only recovered 4 of A's 7 rays and 6 of B's 7 (angle-clustering merged
some nearby rays at the seed step), and — worse — it followed two of A's genuinely-unbroken rays
into a false stop where they cross one of B's rays, misreading them as truncated. Final tally:
A showed 2 "truncated" rays, B showed 0, so the solver concluded **B was the first impact — the
opposite of the true answer (A)**. **Fail, and not a near-miss: a confidently wrong final
verdict**, not just an imprecise number.

---

## 3. Why Claude Code / Codex specifically

Both are the same architecture — an LLM driving code execution and file navigation in a loop,
optimized to produce code that runs and returns *a* result. None of the three failures above is
a bug that "the code didn't run" — every pipeline executed successfully and returned a confident,
specific answer that was wrong. There is no unit test for "is 26 bifurcations correct" the way
there's a unit test for "does this function compile," so the class of failure these tasks probe
is exactly the one this agent architecture has no internal signal for.

---

## 4. Appendix: what I tried and rejected

Transparency on the two ideas that didn't survive testing, since the negative result is itself
informative:

- **Single-stain bloodstain angle** (no second overlapping stain): passed twice, as described in
  Simulation 1. Global moment-based measurement turned out to be more noise-robust than intuition
  suggests.
- **Forensic statistics audit, version A** — a lab report using a correct random-match
  probability but concluding "there is only a 1 in 1.14 billion chance the defendant is
  innocent" (the textbook prosecutor's fallacy). Sent cold to a fresh subagent with no context
  from this conversation. It caught the fallacy immediately and correctly, plus independently
  raised four other legitimate issues (relatives not excluded, no lab error rate, population-
  database assumptions undisclosed, no confidence interval) I hadn't prompted for.
- **Forensic statistics audit, version B** — a DNA product-rule calculation with a planted
  arithmetic error and no named fallacy (report claims `0.083 × 0.041 × 0.19 × 0.077 = 1 in
  2,090`; correct answer is 1 in 20,086, ~9.6× off). Also sent cold to a fresh subagent. It redid
  the multiplication, caught the exact discrepancy, and correctly noted the error favored the
  defense.

Read together with the three tasks that survived: agents seem well-calibrated at
*textual/numeric* claim verification — recomputing a stated number, recognizing a named
statistical fallacy in prose — but reliably weak at *perceptual/image-measurement* claim
verification, where a pipeline can be internally consistent, executed correctly, and simply
wrong. That's the concrete version of the connection described in Section 0.

## 5. Limitations, stated plainly

- All three simulations were solved by code I wrote and ran myself acting as the agent, not by
  literally invoking Claude Code or Codex as products — a reasonable proxy for whether a
  plausible pipeline gets the right answer, not a literal run of those tools.
- The two rejected statistics tasks used a genuinely fresh, separately-spawned subagent (no
  memory of this conversation, so a fair blind test) but running on this session's default model,
  not literally Fable or GPT-5.6 Sol.
- I attempted to close that gap for the fingerprint task by spawning an agent on the literal
  Fable model with direct Bash/Python/image access — it errored out immediately (Fable requires
  usage credits not available in this environment), so I couldn't get a literal result there.
- **Recommended next step, if useful:** all three test cases are fully generated and
  deterministic-to-check — running them once through actual Claude Code (Fable) and Codex
  (GPT-5.6 Sol) would take under an hour and would replace "proxy result" with the literal result
  Prof. Kang asked about.
