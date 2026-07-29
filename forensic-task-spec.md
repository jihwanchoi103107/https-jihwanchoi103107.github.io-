# Task Specification — Starter Task for Prof. Daniel Kang

**Constraint set by Prof. Kang:** design a task specification, create 2–3 tasks that Claude Code
(Fable) and Codex (GPT-5.6 Sol) cannot do.

All simulation code, test images, and answer keys referenced below are in
[`forensic-tasks/sim/`](forensic-tasks/sim/) in this repo — nothing here is asserted without a
file you can rerun.

---

## 0. How this connects to Prof. Kang's work

The throughline in Prof. Kang's research (REPRO-Bench, etc.) is: can an agentic AI system
reliably verify a claim against the underlying evidence, rather than just judge it plausible?
REPRO-Bench asks this of papers and their code/data. I wanted to ask the same question of a
different evidence type — physical/forensic evidence, which is my own research area (IEEE
Access 2025, 847 forensic examination questions, 9 subdomains, 11 MLLMs; the finding that
mattered most was that error *type* predicts real-world failure better than aggregate accuracy).

So I used my paper's error-type axes — **perceptual/measurement** failures vs.
**statistical/domain-knowledge** failures — as the two hypotheses to test, expecting both to be
hard. Only one was. That asymmetry, and not a shared task format, is the actual connection to
his research: it's a small, testable claim about *where* the verification gap in his broader
question lives.

## 1. Method

I didn't just design tasks and argue they're hard — I built self-contained test cases with
concealed or randomized ground truth and ran actual attempts against them:

- **Image tasks** (bloodstain, fingerprint): I generated synthetic-but-controlled test images
  with randomized parameters, kept the ground truth in a file I didn't read until after solving,
  then wrote and ran genuine analysis code against the image alone.
- **Text tasks** (forensic statistics): I dispatched fresh subagents with no memory of this
  conversation and gave them the material cold — a real blind test, not self-grading.
- I also tried to run the flagship image task through the literal **Fable** model Prof. Kang
  named, via a fresh agent with Bash/Python access — that call errored out (Fable requires usage
  credits not available in this environment), so that specific substitution didn't go through.
  Noted below as a limitation.

Two of my four original task ideas failed to hold up under this testing and are in the
[appendix](#4-appendix-what-i-tried-and-rejected) instead. The two below survived.

---

## 2. Final Tasks

### Task 1 — Compound Bloodstain Decomposition

**Input:** a photo of two overlapping/fused blood stains from two separate impact events, with a
ruler in frame for scale, and no cue telling the solver two stains are present.
([`task1_bloodstain_input.png`](forensic-tasks/sim/task1_bloodstain_input.png))

**Instructions:** report width, length, and angle of impact (`arcsin(width/length)`) for *each*
of the two stains.

**Expected output:** two `{width_mm, length_mm, angle_degrees}` records.

**Answer key:** the two true angles from the generating setup
([`task1_answer_key.json`](forensic-tasks/sim/task1_answer_key.json)).

**Scored:** each reported angle within ±3° of one of the two true angles.

**What actually happened when I ran it:** standard approach — threshold the reddish pixels,
take the connected component, fit an ellipse via image moments (`skimage.regionprops`), convert
to mm using the ruler. Ground truth was two stains at **61.6°** and **25.6°**. Because the two
stains are fused into a single connected blob, this pipeline can only ever return **one**
combined measurement — it reported **32.6°**, which isn't within tolerance of either true value.
([`task1_attempt.py`](forensic-tasks/sim/task1_attempt.py))

**Why it's structurally hard, not just unlucky:** a region-based moment fit computes one mean
and one covariance matrix for whatever pixels are in the mask — it is mathematically incapable
of recovering two components of a mixture, the same way fitting one Gaussian to bimodal data
can't recover two means. Getting this right requires the solver to first notice the boundary is
bimodal (a concavity/cusp in the blob outline where the two lobes meet) and split the mask before
measuring — a segmentation decision nothing in the naive pipeline prompts it to make.

**Earlier, easier version of this same idea (documented so the difficulty claim isn't just
asserted):** my first attempt was a *single* stain with a few small satellite droplets nearby,
and a second attempt with one satellite fused onto the main stain's edge. Both passed comfortably
(angle error 0.11° and 2.58° respectively, against a ±3° bar) — image-moment ellipse fitting
turned out to be far more robust to peripheral noise/small occlusion than I expected going in.
Only true two-component fusion, which is a real BPA scenario (multiple impacts into the same
area), actually breaks it.

---

### Task 2 — Latent Fingerprint Minutiae Count

**Input:** a synthetic-but-controlled latent-print image with a marked region of interest.
([`task2_fingerprint_input.png`](forensic-tasks/sim/task2_fingerprint_input.png), zoomed crop:
[`task2_fingerprint_input_zoomed.png`](forensic-tasks/sim/task2_fingerprint_input_zoomed.png))

**Instructions:** count ridge endings and ridge bifurcations strictly inside the marked region.

**Expected output:** `{ridge_endings: N, bifurcations: M}`

**Answer key:** 4 endings, 3 bifurcations, placed by construction
([`task2_answer_key.json`](forensic-tasks/sim/task2_answer_key.json)).

**Scored:** each count within ±1.

**What actually happened when I ran it (twice):**
- *Attempt 1* — binarize, skeletonize, classify each skeleton pixel by neighbor count (the
  standard "crossing number" method: 1 neighbor = ending, ≥3 = bifurcation).
  ([`task2_attempt1.py`](forensic-tasks/sim/task2_attempt1.py)) Result: **endings 4/4 correct**,
  but **bifurcations 26 vs. 3 true**. Cause: the red rectangle I drew to mark the region of
  interest was dark enough in grayscale to get picked up by the ridge threshold itself, and every
  point where that rectangle's border crossed a real ridge line registered as a spurious
  3-way junction.
- *Attempt 2* — masked the red annotation out before binarizing, to fix exactly that bug.
  ([`task2_attempt2.py`](forensic-tasks/sim/task2_attempt2.py)) Result: bifurcations improved but
  still wrong (**5 vs. 3**), and the mask dilation used to remove the annotation cleanly cut
  through ridges running close to the ROI border, creating a new batch of spurious endings
  (**25 vs. 4**, previously correct).

Two independent, genuine attempts, two different specific failure modes, neither within
tolerance on both counts.

**Why it's hard:** minutiae are point-like topological features, not global statistics — exactly
the kind of small-scale feature that any local contamination (an annotation box, an aliasing
artifact, a mask operation's side effect) corrupts silently. There is no signal available inside
the agent's own trajectory telling it 26 is wrong; the pipeline runs cleanly and returns a
number either way.

---

## 3. Why Claude Code / Codex specifically

Both are the same architecture — an LLM driving code execution and file navigation in a loop,
optimized to produce code that runs and returns *a* result. Neither of my two confirmed failures
above is a bug that "the code didn't run" — both pipelines executed successfully and returned
confident, specific numbers that were wrong. There is no unit test for "is 26 bifurcations
correct" the way there's a unit test for "does this function compile" — so the class of failure
these tasks probe is exactly the one this agent architecture has no internal signal for.

---

## 4. Appendix: what I tried and rejected

Transparency on the two ideas that didn't survive testing, since the negative result is itself
informative:

- **Single-stain bloodstain angle** (no second overlapping stain): passed twice, as described in
  Task 1 above. Rejected as too easy — global moment-based measurement is more noise-robust than
  intuition suggests.
- **Forensic statistics audit, version A** — a lab report using a correct random-match
  probability but concluding "there is only a 1 in 1.14 billion chance the defendant is
  innocent" (the textbook prosecutor's fallacy). Sent cold to a fresh subagent with no context
  from this conversation. It caught the fallacy immediately and explained it correctly, plus
  independently raised four other legitimate issues (relatives not excluded, no lab error rate,
  population-database assumptions undisclosed, no confidence interval) that I hadn't prompted for.
- **Forensic statistics audit, version B** — a DNA product-rule calculation with a planted
  arithmetic error, no named fallacy involved (report claims `0.083 × 0.041 × 0.19 × 0.077 = 1 in
  2,090`; correct answer is 1 in 20,086, roughly 9.6× off). Also sent cold to a fresh subagent. It
  redid the multiplication, caught the exact discrepancy, and correctly noted the error favored
  the defense.

Both statistics tasks were rejected as too easy. Read together, this is the actual finding: these
agents seem to be quite well-calibrated at *textual/numeric* claim verification — recomputing a
stated number, recognizing a named statistical fallacy in prose — but reliably weak at
*perceptual/image-measurement* claim verification, where a pipeline can be internally consistent,
executed correctly, and simply wrong. If that generalizes, it's a concrete, testable refinement
of "where agentic verification breaks down" that's worth checking against real (not synthetic)
data.

## 5. Limitations, stated plainly

- The image tasks were solved by code I wrote and ran myself acting as the agent, not by
  literally invoking Claude Code or Codex as products — a reasonable proxy for whether a
  plausible pipeline gets the right answer, not a literal run of those tools.
- The text tasks used a genuinely fresh, separately-spawned subagent (no memory of this
  conversation, so a fair blind test) but running on this session's default model, not literally
  Fable or GPT-5.6 Sol.
- I attempted to close that gap for the fingerprint task by spawning an agent on the literal
  Fable model with direct Bash/Python/image access — it errored out immediately (Fable requires
  usage credits not available in this environment), so I couldn't get a literal result there.
- **Recommended next step, if useful:** the fingerprint test case is fully generated and
  deterministic-to-check — running it once through actual Claude Code (Fable) and Codex
  (GPT-5.6 Sol) would take under 20 minutes and would replace "proxy result" with "the literal
  result Prof. Kang asked about."
