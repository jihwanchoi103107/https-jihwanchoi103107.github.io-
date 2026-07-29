# Task Specification — Starter Task for Prof. Daniel Kang

**Constraint set by Prof. Kang:** 2–3 tasks that Claude Code (Fable) and Codex (GPT-5.6 Sol)
cannot do.

These are drawn from forensic science, the domain of my own IEEE Access paper (847 forensic
examination questions, 9 subdomains, 11 MLLMs), simply because it's the area I know well enough
to pick tasks with a real answer key and a real reason they're hard — not because they connect
to any specific line of Prof. Kang's own research.

---

## Task Specification Format

Each task below has:
- **Input** — what the agent is given
- **Instructions** — what it's asked to do
- **Expected output** — the required answer format
- **Answer key** — how correctness is determined
- **Why it's hard** — the specific reason this trips up a coding agent, not just "forensics is hard"

Each task has a single, checkable answer key — no expert panel, no annotation project. That's
deliberate: the point is a clean pass/fail line, not a research contribution.

---

## Task 1 — Latent Fingerprint Minutiae Count

**Input:** one latent fingerprint image (e.g., from a public print database) with a marked
region of interest.

**Instructions:** count the exact number of ridge endings and ridge bifurcations inside the
marked region.

**Expected output:** `{ridge_endings: N, bifurcations: M}`

**Answer key:** the database's expert-annotated minutiae count for that region.

**Scored:** each count within ±1 of ground truth.

**Why it's hard:** precise counting of small, repeated visual features in a noisy image is a
well-documented weak spot for vision-language models — they systematically over- or
under-count in cluttered scenes. A coding agent can write classical fingerprint-processing code
(ridge thinning, crossing-number minutiae extraction), but tuning that correctly on one real,
noisy print — without a ground-truth image to check itself against — is a nontrivial computer
vision problem on its own. The agent has no way to know whether its count is right; it just
produces a number.

---

## Task 2 — Bloodstain Angle of Impact from a Photo

**Input:** a photo of a single elliptical blood-drop stain with a ruler in frame for scale.
(This one doesn't need an existing dataset — it can be self-generated: drop a blood substitute
from a known height and angle onto card stock, photograph it next to a ruler, and the true
angle is known exactly because you set it up.)

**Instructions:** measure the stain's major and minor axis length in mm using the ruler for
calibration, then compute the angle of impact with the standard forensic formula
`angle = arcsin(width / length)`.

**Expected output:** `{width_mm, length_mm, angle_degrees}`

**Answer key:** the true drop angle from the setup.

**Scored:** computed angle within ±3° of ground truth.

**Why it's hard:** this needs precise image measurement — finding the stain's true elliptical
boundary through satellite spatter and irregular edges, and correctly calibrating pixels-to-mm
off the ruler. Small measurement errors get amplified nonlinearly through `arcsin`, so
"roughly right" isn't good enough, and there's no self-check available to the agent — it either
measured the ellipse correctly or it didn't, and it can't tell which.

---

## Task 3 — Same-Writer Call on a Hard Handwriting Pair

**Input:** two handwriting samples — one "known," one "questioned" — drawn from the hardest,
most-confusable pairs in a public handwriting-verification dataset (near-identical
different-writer pairs, or same-writer pairs that look different due to natural variation like
a rushed note vs. a formal sample).

**Instructions:** decide same-writer or different-writer, with a one-sentence justification
citing specific stroke features.

**Expected output:** binary label + justification.

**Answer key:** the dataset's ground-truth writer ID.

**Scored:** accuracy on a curated set of ~15–20 hard pairs (chance = 50%).

**Why it's hard:** trained document examiners calibrate on years of exposure to genuine
writer-to-writer variability. General vision models default to surface cues — slant, size,
spacing — which are exactly the cues that fail on pairs deliberately chosen to be confusable on
those cues. A coding agent has no way to acquire that calibration inside the task itself, so
accuracy on the hard subset tends toward chance even when it's confident.

---

## A note on how I know these are hard

I have not run Claude Code or Codex on these exact three tasks — I don't have the datasets
(or, for Task 2, the physical stain photo) set up in this environment. What I'm relying on
instead: precise counting and precise sub-pixel measurement in noisy real-world images are
well-known, widely reported weaknesses of current vision-language models generally, independent
of forensic science specifically — these tasks are designed to sit squarely in that weakness,
with a domain-specific answer key on top so the failure is measurable rather than anecdotal.

**Before this goes to Prof. Kang, the tasks should actually be run once** — that's maybe an
hour of work (find/create one fingerprint image with published minutiae counts, stage one
bloodstain photo, pull one hard handwriting pair) and turns "I designed tasks I believe are
hard" into "I ran them and here's what happened."
