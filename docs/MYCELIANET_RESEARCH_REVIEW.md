# MyceliaNet research review and GGE integration plan

**Review date:** 2026-12-18  
**Candidate:** MyceliaNet / Neuro-Symbolic Fiber-Graph Network  
**GGE status:** Research watchlist only; source-only prototype; not executable or production eligible.

## Executive decision

Integrate MyceliaNet into GGE's **model-governance catalogue and evaluation roadmap only** at this stage. Do not load it into the operational AI Orchestra, evidence guard, sensor-ingestion trust path, navigation stack or memory store.

The supplied implementation has useful research ideas, but its claims overstate what the code actually implements. The pasted text also has lost indentation in the unified model and example entry point, so it is not runnable exactly as supplied. No original repository, immutable source revision, software licence, pretrained weights, training data, dataset licence, training loop or model card was supplied.

The live GGE AI Orchestra currently accepts a scalar `ModelSignal(score, rationale)` from each adapter. MyceliaNet instead emits multi-class probabilities, Dirichlet evidence/uncertainty, an abstention value and recurrent state. Mapping that output to one scalar without a task-specific, validated policy would discard semantics and can produce unsafe ensemble decisions. A structured prediction contract must precede runtime integration.

No PyTorch dependency, source code, weights or external service has been added. The catalogue entry is explicitly source-only and non-production.

## 1. Claim audit

### 1.1 Ternary / "1.58-bit" linear layer

The supplied `TernaryLinear` does quantise its floating-point master weights to the values `{-1, 0, +1}` in the forward pass and uses a straight-through-estimator-like gradient expression. That is a useful quantisation-aware-training sketch, but it does **not** produce a 1.58-bit deployment:

- The trainable `nn.Parameter` remains a normal FP32 tensor.
- The forward pass invokes `torch.nn.functional.linear`, which performs ordinary floating-point tensor operations; no ternary packed representation or specialised low-bit kernel is present.
- Activations remain floating point. The supplied layer does not implement the W1.58A8 activation quantisation path.
- No serialization/packing, checkpoint format, inference kernel, hardware benchmark or accuracy comparison is supplied.
- Post-hoc rounding with an STE is not evidence that a model was trained from scratch using the complete BitNet b1.58 recipe.

The relevant information-theoretic value is `log2(3) ≈ 1.585` bits per ternary symbol. That does not imply that a PyTorch tensor occupies 1.585 bits per value. Microsoft's BitNet materials describe ternary weights, 8-bit activations and training-aware quantisation; the official `bitnet.cpp` project supplies dedicated inference kernels. GGE should use those materials as references, not describe the prototype as BitNet or claim equivalent performance.

### 1.2 Parameter and footprint correction

For the supplied reference configuration:

- `input_dim=32`, `fiber_dim=16`, `num_trees=3`, `tree_depth=3`, `num_classes=4`.
- Input and recurrent ternary projections: `16×32 + 16×16 = 768` parameters.
- Tree split projections: `3×(32×3) = 288` parameters.
- Total parameters in ternary projection layers: **1,056**.
- Adaptive-time-constant linear layer: `48×16 + 16 = 784` FP32 parameters.
- Tree leaf evidence: `3×(2^3×4) = 96` FP32 parameters.
- Total non-ternary parameters: **880**.
- Total trainable parameters: **1,936**, not fewer than 1,500.
- At FP32, parameter tensors alone occupy `1,936×4 = 7,744` bytes (about 7.56 KiB), before gradients, optimizer state, Python/PyTorch runtime, activations, memory stores or allocator overhead.

Even a hypothetical packed ternary representation for only the 1,056 ternary-layer parameters would not compress the remaining 880 FP32 parameters. The supplied code does not pack any of them. Therefore the advertised 0.3 KB / 2.5 KB complete-model footprint is unsupported.

### 1.3 Liquid time-constant update

The proposed update resembles a gated recurrent/leaky-state cell; it is not a complete implementation of the published Liquid Time-Constant (LTC) network. LTCs define continuous-time dynamics and compute states using numerical ODE solvers. Closed-form Continuous-time (CfC) models are a separate approximation family with their own derivation and validation.

The supplied code uses `tau = sigmoid(...) + 0.1`, so tau is between 0.1 and 1.1, then fixes `dt=0.5` and applies explicit Euler to `dh/dt=(-h+f)/tau`. The update factor `dt/tau` can reach 5. For the scalar stable leak equation, explicit Euler is unstable when that factor exceeds 2. The fixed step also ignores actual observation timestamps and irregular sensor cadence.

For a constant target `f` and a time-constant held fixed over one interval, a stable exponential-Euler update is:

```python
decay = torch.exp(-dt / tau)
h_next = decay * h_prev + (1.0 - decay) * f
```

This is a numerically stable discretisation of that simplified frozen-`tau` equation, **not** a substitute for a faithful LTC/CfC implementation. The candidate must compare against the official LTC/CfC formulations and test irregular `dt`, bounded states, gradients and numerical stability.

The recurrent hidden state uses O(batch × hidden-dimension) storage per active stream, independent of stream length when only the latest state is retained. This does not make the complete architecture O(1) memory: associative memory and long-term storage grow with their retained item counts.

### 1.4 Differentiable decision trees

The implementation uses one learned split per depth level, shared across nodes at that level, and computes probabilities for all `2^depth` leaves. This is a soft oblivious-tree-like routing mechanism. It is not sparse computation: tree work grows exponentially with depth and includes every leaf in the evidence aggregation.

The GGE implementation must cap depth and tree count, test probability mass conservation and gradients, expose the path probabilities used for each prediction, and compare accuracy/latency with ordinary decision trees and random forests. The paper on soft decision trees is a useful reference, but does not validate this particular architecture.

### 1.5 Evidential uncertainty and abstention

The head computes Dirichlet parameters `alpha = evidence + 1`, class means `alpha / sum(alpha)`, and the Dirichlet vacuity proxy `K / S`. This is related to evidential deep learning, but the following claims need to be narrowed:

- `1 - K/S` is not the maximum class probability and is not, by itself, calibrated predictive confidence.
- A fixed threshold of 0.50 is arbitrary without a validation set and a declared cost of false acceptance versus abstention.
- An untrained network is not guaranteed to remain above that threshold for every initialisation, architecture or class count.
- A Dirichlet output does not automatically detect hallucinations, adversarial examples or all out-of-distribution (OOD) observations.
- No evidential loss, KL regularisation schedule, training loop or calibration procedure is included.

Retain an explicit `UNKNOWN`/abstain state, but tune it using a calibration/validation split and report NLL, Brier score, expected calibration error (ECE), classwise calibration, risk-coverage curves and OOD metrics. Compare against calibrated softmax and other uncertainty baselines. A human approval gate remains mandatory for consequential GGE decisions.

### 1.6 FFT "synthetic vs real" forensics

FFT magnitude, spectral entropy, high-frequency ratios and kurtosis can be useful **signal diagnostics** for a narrowly specified sensor and acquisition pipeline. They cannot establish that an observation is authentic or synthetic across arbitrary sources.

The supplied score has no training corpus, domain-specific thresholds, sensor metadata or independent test set. Natural periodic signals can resemble generated periodic signals; synthetic noise can be designed to mimic natural spectra; preprocessing, compression, resampling, filtering and device changes alter the same statistics. A recent systematic review finds material cross-generator generalisation problems for synthetic-image detectors, especially those relying on generator-specific frequency fingerprints.

There are also implementation/contract gaps: the routine assumes a 2D batch/time tensor, does not validate dimensions or finite values, and can produce invalid statistics for very short signals. The code is a time-series FFT diagnostic, not a remote-sensing image forgery detector.

**GGE policy:** rename this output to a diagnostic/anomaly feature, never "authenticity" or "realness". Synthetic/observed status must come from explicit data lineage: provider, acquisition device, operator, transformation history and a signed/verified provenance record where available. If synthetic status or provenance is unknown, mark it unknown. Never infer trust from FFT and never let this detector decide whether observations can enter durable memory.

### 1.7 Tri-tier memory

The prototype's short-term state is a recurrent hidden vector. Its mid-term memory is a bounded list of normalised keys and values queried by a softmax dot-product read, which is attention-like and related to modern Hopfield retrieval. Its long-term memory is **not a B-tree**:

- `bisect.insort` inserts into a Python list and shifts later entries, so insertion is O(N).
- Category search scans the full list, also O(N).
- The in-memory dictionary/list is not durable, transactional, tenant-isolated, encrypted or provenance-aware.
- There is no retention/TTL, deletion, consent, versioning, source attribution, access control or recovery policy.
- Only the LTM write checks `is_real`; every sample is written to MTM unconditionally. Thus the advertised synthetic-memory protection is false for MTM.

For GGE, memory writes must be governed by **trusted provenance and explicit policy**, not a classifier's "realness" score. Unknown and synthetic data must never enter verified-observation memory. A separate research/synthetic memory namespace may be used when explicitly labelled, access-controlled and kept out of evidence retrieval by default. Durable indexing should use an approved SQLite/PostGIS/vector-store implementation with queryable provenance and retention, not claim a Python sorted list is a B-tree.

### 1.8 Thompson bandit router

The supplied class is a non-contextual Beta-Bernoulli arm tracker, not a contextual bandit. It samples Beta values for each tree and normalises the samples into mixture weights. Classical Thompson sampling chooses the arm with the highest sampled reward; contextual Thompson sampling samples model parameters and selects the action maximising its predicted sampled payoff for the supplied context.

The current update adds arbitrary positive or negative reward magnitudes to Beta pseudo-counts without requiring a Bernoulli outcome or a bounded reward model. The router also lacks context, persistence, propensity logs, offline policy evaluation, confidence bounds or a reproducible random generator.

For research, implement a proper Beta-Bernoulli TS baseline only for bounded binary outcomes, or a documented linear/logistic contextual TS method for contextual rewards. Do not adaptively change the live GGE model route based on unreviewed user outcomes. Run the router in simulation/offline replay first, log chosen arm, context, posterior, propensity, reward source and experiment revision, and require approval before any online exploration.

## 2. Mapping to GGE's current architecture

The live `app/services/ai_orchestra.py` contract currently returns `ModelSignal(score: float, rationale: str)` and the ensemble averages scalar scores. MyceliaNet's output is a structured multi-class distribution, uncertainty, abstention and state update. It must not be silently coerced into a risk score.

Recommended future contract (not implemented in this governance-only change):

- `PredictionEnvelope`: task ID, model ID/revision, input schema/version, class IDs, probabilities, Dirichlet parameters or other uncertainty payload, abstention reason, timestamp, data lineage, spatial/temporal support and reproducibility metadata.
- `StreamStateHandle`: opaque state ID, stream/tenant scope, last timestamp, state schema/version, TTL and reset reason. Do not expose mutable memory tensors to arbitrary API clients.
- `ProvenanceDecision`: `observed_verified`, `synthetic_known`, `unknown` or `rejected`, resolved independently from model predictions.
- A task-specific adapter may translate selected class probabilities into a scalar score only after an explicit documented mapping and calibration study. It must retain the original structured result and never grant permissions or execute actions.

## 3. Recommended GGE use case and boundaries

Begin with **research-only classification of sensor data quality or operating regimes**, not universal "real vs synthetic" detection and not direct environmental hazard decisions.

Candidate examples, subject to licensed data and field evidence, include rainfall-gauge status, water-level sensor regimes, meteorological station quality flags or GNSS fix-quality sequence classification. Every input must carry units, sensor identity, sampling interval, timestamp, source revision and quality flags.

Do not begin with raw satellite imagery. The supplied 32-feature input does not encode raster neighbourhoods, multiple spectral bands, CRS, ground sampling distance or acquisition metadata. An Earth-observation adaptation would require a separate spatial encoder and a sensor-specific data contract.

MyceliaNet must not control routing, navigation, vehicles, survey instruments, CAN/OBD interfaces or safety-critical infrastructure. It may provide an experimental advisory classification to a human reviewer after validation; deterministic constraints and source provenance remain authoritative.

## 4. Research references and implementation implications

1. **BitNet b1.58:** the original ternary-weight paper and Microsoft's official implementation describe a training and inference stack beyond rounding a floating-point matrix. The reference `bitnet.cpp` repository provides dedicated CPU/GPU kernels; hardware performance claims from that project must not be transferred to this different small network.  
   - Paper: https://arxiv.org/abs/2402.17764  
   - Official implementation: https://github.com/microsoft/BitNet  
   - TorchAO quantized-training prototype docs: https://github.com/pytorch/ao/tree/main/torchao/prototype/quantized_training

2. **LTC and CfC:** LTC is a continuous-time recurrent network whose dynamics are solved numerically. CfC is a derived closed-form approximation; the supplied explicit-Euler step is neither a faithful LTC solver nor the published CfC model.  
   - LTC: https://arxiv.org/abs/2006.04439  
   - CfC: https://www.nature.com/articles/s42256-022-00556-7  
   - Reference implementations/tutorials: https://github.com/raminmh/CfC and https://ncps.readthedocs.io/

3. **Soft decision trees:** differentiable soft routing is established research, but this implementation still evaluates all leaves and needs path/complexity validation.  
   - https://arxiv.org/abs/1711.09784

4. **Evidential learning:** Dirichlet evidence is a principled uncertainty representation when trained and evaluated correctly; the model-specific vacuity score is not a general hallucination detector.  
   - https://proceedings.neurips.cc/paper/2018/hash/a981f2b708044d6fb4a71a1463242520-Abstract.html

5. **Modern Hopfield memory:** attention and modern continuous Hopfield updates are closely related. This supports the associative-recall idea, not the prototype's durability, correctness or trust claims.  
   - https://mlanthology.org/iclr/2021/ramsauer2021iclr-hopfield/

6. **Thompson sampling:** for contextual bandits, sampled parameters and context-dependent action maximisation are central; normalised Beta samples are not the standard arm-selection rule.  
   - https://proceedings.mlr.press/v28/agrawal13.pdf

7. **Synthetic-content forensics:** a 2026 systematic review of 65 primary studies reports cross-generator generalisation as a major weakness for detector families that rely on generator-specific spectral/statistical fingerprints. Forensic outputs need domain-bounded claims and held-out generator/source testing.  
   - https://link.springer.com/article/10.1007/s44163-026-02820-w  
   - Frequency-cue counterexample: https://ieeexplore.ieee.org/document/9578518/

8. **Reproducibility and licences:** PyTorch documents that exact reproducibility is not guaranteed across releases, platforms or CPU/GPU paths, even with seeds. PyTorch's main project is BSD-3-Clause but its distribution includes separately licensed third-party components; NumPy's source is BSD-3-Clause and also records vendored-component licences. GGE must audit exact wheels/SBOMs if it later adds either dependency.  
   - https://docs.pytorch.org/docs/stable/notes/randomness.html  
   - https://github.com/pytorch/pytorch/blob/main/pyproject.toml  
   - https://numpy.org/doc/stable/license.html

## 5. Staged integration plan

### Stage 0 — Governance registration (this change)

- [x] Add MyceliaNet to `catalog/models.json` as a source-only research prototype.
- [x] Separate unknown source-code rights, absent weights and absent training-data rights.
- [x] Correct the parameter/footprint calculation and document the API mismatch.
- [x] Add catalogue regression tests.
- [x] Keep production eligibility false and add no PyTorch dependency.
- [x] Record the staged integration plan and research references.

### Stage 1 — Source and contract preparation

- Obtain the original complete source, repository/revision, authorship and licence permission before copying or modifying implementation code.
- Restore formatting and a valid Python module/entry point; pin PyTorch/NumPy versions only after Python 3.11, CPU and ARM wheel compatibility review.
- Split the architecture into independently testable quantisation, recurrent-cell, tree, evidential head, signal diagnostics, memory and bandit modules.
- Define typed inputs/outputs, units, time step, provenance labels, reset semantics and state ownership.

### Stage 2 — Correctness and component smoke tests

- Test ternary value range, straight-through gradients, activation quantisation and exact packed byte count.
- Test recurrent update for positive/zero/negative/invalid `dt`, finite outputs, boundedness, gradient flow and comparison with a high-accuracy ODE reference.
- Test tree path probabilities sum to one, gradients are finite, and depth/tree caps prevent exponential resource growth.
- Test Dirichlet positive concentration, class probability sums, abstention boundaries and numerical edge cases.
- Keep FFT diagnostics separate; test short/constant/NaN/infinite signals and label it an anomaly feature.
- Prove that synthetic and unknown provenance cannot write to verified memory; test MTM and LTM separately.
- Test bounded reward validation, deterministic RNG seeds and correct Thompson arm selection.
- Test batch isolation, stream state reset, device movement and checkpoint compatibility.

### Stage 3 — Training and evaluation

- Define one narrow task and obtain a rights-cleared, provenance-labelled dataset before training.
- Use chronological holdouts for sensor sequences; spatial blocks and temporal holdouts for geographic data. Avoid random row/pixel splitting that leaks neighbouring sites or future observations.
- Compare against physical/rule baselines, logistic regression, random forest, GRU and published LTC/CfC reference baselines.
- Report balanced accuracy, macro-F1, per-class precision/recall, AUROC/AUPRC, NLL, Brier, ECE, selective risk/coverage, OOD detection, calibration by region/sensor and confidence intervals.
- Run ablations for ternary quantisation, liquid dynamics, trees, evidential output, memory and bandit. No component receives credit solely because it is present.
- Evaluate drift under seasonal change, sensor replacement, missingness, resampling, compression and site transfer.

### Stage 4 — Edge and deployment gate

- Measure actual FP32/BF16/INT8/ternary storage, RAM, latency, energy and thermal behaviour on target x86 and ARM hardware.
- Compare reference PyTorch with any packed/kernel implementation; do not assume a theoretical bit count means an embedded deployment.
- Add model/dataset cards, checksums, SBOM, licence review, rollback, signed lineage and human approval.
- Promote only after independent review; maintain an off switch and a deterministic non-ML fallback.

## 6. Current blockers and acceptance rule

**Blockers:** complete runnable source as originally authored; verified source licence/provenance; task definition; rights-cleared training data; no weights/checkpoint; no training loop/loss; no validated calibration; no stable recurrent solver; no real packed kernels; no edge benchmarks; no device testing.

**Acceptance rule:** MyceliaNet remains `research_watchlist`, `gge_status=not_evaluated` and `production_eligible=false` until every relevant gate above has evidence. A successful import or forward pass alone does not establish model validity or GGE operational readiness.
