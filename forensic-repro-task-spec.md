# FORENSIC-REPRO: Task Specification

**Starter task for Prof. Daniel Kang (UIUC), prepared by Jihwan Choi**
**Constraint set by Prof. Kang:** tasks must be things Claude Code (Fable) and Codex (GPT-5.6 Sol) cannot do.

---

## 0. Framing

Two existing pieces of work motivate this design:

- **REPRO-Bench** (Kang et al., ACL 2025 Findings): 112 task instances, each a social-science
  paper's PDF paired with its released reproduction package (code + data). An agent reads both
  and outputs a single reproducibility verdict on a 1–4 scale. Across three representative
  agent architectures (AutoGPT-, CORE-Agent-, and SWE-agent-style loops — the same class of
  tool as Claude Code and Codex: a code-execution + file-navigation agent wrapped around an
  LLM), **the best agent scored 21.4% accuracy**. REPRO-Agent, purpose-built for this task,
  improved on that by 71% relative.
- **My own paper** ("Benchmarking Multimodal Large Language Models for Forensic Sciences,"
  IEEE Access 2025): 847 examination-style forensic questions across 9 forensic subdomains,
  evaluated against 11 MLLMs (GPT-4o, Claude 4 Sonnet, Gemini 2.5 Flash, Llama 4, Qwen2.5-VL,
  and others), both text-only and image-grounded. The central finding I raised in my email to
  Prof. Kang: **aggregate accuracy hides the story — which error type a model makes matters
  more than whether it was wrong.**

FORENSIC-REPRO keeps REPRO-Bench's structure (paper + artifacts → verdict) but moves it into
forensic science and adds a second, harder output: a **domain-calibrated attribution** of *why*
a result does or doesn't hold up, using a taxonomy that cannot be recovered from the paper's
text alone or from generic reproducibility heuristics ("does the script run," "do the numbers
match to N decimals"). That second output is the actual bar. It requires the kind of tacit
forensic judgment that took my co-authors and me weeks of manual review to build a rubric for
in the original paper, and it has no code-checkable pass/fail signal — nothing an
execute-and-check-exit-code loop can validate.

---

## 1. Task Specification

**Per-instance input**
- `paper`: PDF or excerpt making a quantitative forensic claim (a model accuracy number, an
  examiner error rate, a likelihood-ratio calibration result)
- `artifacts`: code / data / model outputs, released partially or fully — deliberately partial
  for some instances, mirroring real forensic papers that withhold raw data for privacy or
  chain-of-custody reasons, which forces the agent to reason about what *can* and *cannot* be
  verified from what it's actually given
- `task_family`: one of `ERROR-REATTRIBUTION`, `CROSS-MODAL-CONTRADICTION`,
  `VALIDATION-CIRCULARITY`

**Required agent output**
- `reproducibility_verdict`: 1–4, REPRO-Bench-compatible
- `structured_labels`: a task-family-specific structured judgment (defined per task below)
- `evidence_citations`: page / table / line pointers backing each label

**Verifier**
- `reproducibility_verdict` — exact match against gold, as in REPRO-Bench
- `structured_labels` — agreement with expert gold labels at Cohen's **κ ≥ 0.6**, not exact-string
  match, since these are judgment calls rather than deterministic facts

---

## 2. Tasks

### Task 1 — Subdomain Error Reattribution

**Given:** the paper's subdomain × model accuracy table, plus ~40 anonymized incorrect model
responses (mixed text-only and image-grounded) drawn from 2 of the 9 forensic subdomains,
*without* the paper's own error-category labels attached.

**Agent must:**
1. Reproduce the reported aggregate accuracy for those two subdomains from raw model outputs
   and the answer key — a straightforward scoring-harness reproduction, included as a control
   to isolate that failure is not about basic scripting competence.
2. Independently classify each of the ~40 errors into a 4-way taxonomy: *Perceptual/Visual
   Misread*, *Domain-Knowledge Gap*, *Statistical-Reasoning Failure*, *Procedural/Standard-of-
   Practice Violation*.

**Why it's hard:** Part 1 is well within a competent coding agent's reach. Part 2 is not — the
taxonomy boundaries are exactly the ones a generalist model collapses. E.g., "used the wrong
statistical framework for a likelihood ratio" and "made an internally inconsistent inference
chain" both read as generic reasoning errors to a model without forensic-statistics grounding,
but they are different failure classes with different remediation implications, and only one of
them is a domain-knowledge problem.

### Task 2 — Cross-Modal Contradiction Detection

**Given:** image + text question–answer pairs from the bloodstain-pattern-analysis and
questioned-documents subdomains, plus the source images.

**Agent must:** flag which model responses are *confidently fluent but forensically invalid* —
i.e., they use correct-sounding terminology and an internally consistent chain of reasoning, yet
violate a core forensic principle (inferring point-of-origin from a single stain without the
directionality-angle relationship; asserting document-authorship match without addressing
natural intra-writer variation) — as distinct from responses that are simply low-confidence or
garbled.

**Why it's hard:** this is the exact failure mode I flagged to Prof. Kang as more interesting
than raw accuracy. Detecting "fluent but wrong" requires the detector itself to hold forensic
domain knowledge; a coding agent's default move — bolt on an LLM-as-judge call, or look for
hedging language / uncertainty markers — catches neither category correctly, because the
defining feature of this error type is the *absence* of any surface signal that something is
wrong.

### Task 3 — Validation-Circularity Audit (REPRO-Bench domain extension)

**Given:** a published forensic pattern-comparison "black-box" validation study (firearms/
toolmark or latent-print examiner accuracy study) with its public data and analysis code,
formatted as a standard REPRO-Bench instance.

**Agent must:** produce the standard 1–4 REPRO-Bench verdict, *and* flag whether the reported
low error rate is inflated by a named methodological artifact endemic to forensic validation
literature — closed-set matching, examiner awareness of ground-truth base rates, or
non-representative "easy" comparison pairs (issues raised directly in the 2016 PCAST report on
forensic feature-comparison methods) — citing the specific section/table where the artifact
shows up.

**Why it's hard:** this literally extends REPRO-Bench's own methodology into a new domain. The
required judgment is a live, contested methodological question inside the forensic science
community, not something codified in a rubric an agent could retrieve or pattern-match against.
It requires connecting reproducibility-assessment skills (REPRO-Bench's core ask, on which the
best existing agent already scores 21.4%) with domain-specific knowledge of how forensic labs
actually design and run validation studies.

---

## 3. Why Claude Code (Fable) / Codex (GPT-5.6 Sol) fail here

1. **Direct empirical precedent.** REPRO-Bench's own agents — the same architecture class as
   Claude Code and Codex (LLM + code execution + file navigation loop) — score 21.4% on the
   *simpler* verdict-only task, using real published reproduction packages. FORENSIC-REPRO adds
   a second, harder output on top of that already-difficult baseline.
2. **No code-checkable signal for the hard part.** A coding agent's core competency is "write
   code, run it, check the result." Nothing about that loop produces a signal for "is this a
   perceptual error or a procedural one" — there's no test to pass. The taxonomy is tacit domain
   knowledge that took manual expert review (mine and my co-authors') to build; it isn't written
   down anywhere an agent could retrieve it from.
3. **Self-referential reproduction trap.** To check whether a paper's reported number reproduces,
   the agent must hold prompt template, temperature/seed, and answer-parsing constant. Coding
   agents routinely "fix" a reproduction harness — normalizing a prompt, adjusting a parsing
   regex — while reproducing it, silently becoming the source of the discrepancy they're supposed
   to be detecting. This is a documented category of reproducibility-assessment failure.

---

## 4. Verification method and its limits (stated plainly)

What I actually did: grounded this design in REPRO-Bench's published methodology and result
(21.4% best-agent accuracy, 112 instances, agent architectures comparable to Claude Code/Codex),
and in my own paper's dataset design and qualitative error analysis. That is real evidence the
task class is hard for this agent family, not a guess.

What I did **not** do: run an actual Codex session or a separate Claude Code session against
held-out data from your paper. I don't have your annotated error labels or your raw model
outputs in this environment, and running "another copy of myself" would be a weak test anyway —
correlated failure modes, not independent verification.

**Recommended before this goes to Prof. Kang:** pull a small held-out slice of your paper's
already-annotated error data (you have this — it's what your qualitative analysis was built on)
and actually run Task 1 (Part 2) through both Claude Code and Codex. If both hit reasonable
accuracy on the verdict/reproduction number but produce near-chance agreement (κ) on the error
taxonomy, that's the falsifiable claim Prof. Kang will want to see, and it's checkable in under
an hour with data you already have.
