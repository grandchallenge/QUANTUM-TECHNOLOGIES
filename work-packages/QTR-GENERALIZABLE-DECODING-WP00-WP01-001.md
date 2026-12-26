# QTR generalizable decoding — WP00/WP01 initial research record

Status: candidate foundational work, not WP closure or claim promotion.
Authority: [Council #375](https://github.com/grandchallenge/QUANTUM-TECHNOLOGIES/issues/375#issuecomment-7473985212), [Human Steward ratification](https://github.com/grandchallenge/QUANTUM-TECHNOLOGIES/issues/375#issuecomment-7474260653), execution #377. Starting protected main c3c0b847b60190438f82ccc9d12d5f20467930fd. #114 remains unchanged, with no outcome access, new compute allocation or larger-code experiments.

## WP00: initial literature and substrate atlas

Source identities below are DOI or arXiv identifiers, not downloaded content hashes. Primary-source abstract/publisher pages inspected; the closest preprint was additionally inspected in its versioned HTML. Full-text acquisition, content digests, implementation pins, theorem-level cross-checks, and a wider systematic search remain outstanding. Claims below describe source-reported work, not independent replication.

| Source | Relevant boundary / required comparison |
| --- | --- |
| Bravyi et al., Nature (2024), https://doi.org/10.1038/s41586-024-07107-7 | BB code and circuit-memory substrate; verify matrix and schedule identity, never infer computation reliability from encoding alone. |
| Bravyi, Suchara, Vargo, https://doi.org/10.1103/PhysRevA.90.032326 | Exact and approximate tensor contraction for surface-code MLD; compare scope and structural assumptions. |
| Iyer and Poulin, https://arxiv.org/abs/1310.3235 | General stabilizer decoding hardness; no family-specific or average-case lower bound follows automatically. |
| Roffe et al., https://doi.org/10.1103/PhysRevResearch.2.043423 | BP+OSD baseline; frozen tuning and scoring required. |
| https://arxiv.org/abs/2406.14527 | Ambiguity clustering; cluster decomposition already established. |
| https://doi.org/10.1038/s41467-025-63214-7 | Localized statistics decoding; parallel inversion-based postprocessing. |
| https://arxiv.org/abs/2506.01779 | Relay-BP; high-throughput heuristic comparator. |
| https://doi.org/10.1038/s41534-026-01292-1 | BP+OTF almost-linear decoder; avoid novelty claim based on near-linear work alone. |
| https://doi.org/10.1038/s41467-026-70556-3 | Correlated circuit faults; joint graph model and ensemble decoding comparator. |
| https://doi.org/10.1038/s41534-026-01242-x | Efficient post-selection/confidence from cluster structure; empirical confidence not deterministic certificate. |
| https://doi.org/10.1103/6k5x-ztqt | BP-guided beam search; compare tails and search budget. |
| https://arxiv.org/abs/2609.37629 | Adaptive decoder disagreement; direct adaptive-routing comparator. |
| https://arxiv.org/abs/2610.28008 | Certified non-degenerate ML benchmark; distinguish physical-mode versus logical-class objective. |
| https://arxiv.org/abs/2612.01535 | Consensus matching, recent preprint; cost/accuracy comparator if reproducible. |
| https://arxiv.org/html/2608.25545v1 | Closest certified decoding reference; see below. |
| https://proceedings.mlr.press/v28/ermon13.html | WISH randomized parity-hashing partition estimation; account for optimization oracle and simultaneous confidence. |
| https://proceedings.mlr.press/r16/chou18a.html | Deterministic weighted model counting bounds; partition-based relaxations comparator. |
| https://mlanthology.org/aaai/2017/lou2017aaai-anytime/ | Anytime AND/OR partition-function bounds; comparison for shared structure, work and memory. |

### Closest-reference novelty boundary

Krishnamoorthy et al. arXiv:2608.25545v1 (26 August 2026), sections 7.2–7.7 and 8, already present coset MRFs, common-random-number annealed importance sampling, paired statistical tests, WISH-based confidence bounds, Bethe ranking and bounded-region elimination with deterministic pruning/certificates. Section 7.6 explicitly combines upper bounds from limited elimination and configuration lower bounds. Sections 8.3–8.5 include BB experiments and region hierarchy. This preprint is not independent evidence of all its claims. Bootstrap and randomized estimation must not be called unconditional deterministic certificates. An adaptive or certified decoder, coset partition function, shared randomness, cluster elimination or class pruning alone is not a defensible novelty claim.

The specific hypothesis to discriminate is whether reusable, code-structural compilation can generate inexpensive *joint bounds on competing class groups* and decision contrasts without a separate full inference per logical class, and transfer those savings across instances and noise conditions. Joint bounds and reuse have antecedents in weighted model counting and elimination, so novelty is unresolved; compare exact mathematical contracts and cost, not labels. An alternative is simply to use existing certified region elimination if it wins.

### Protected QTR substrate inventory (initial document-level readback)

At starting main, inspected work-package records and blob identities:
- QTR-TCM-QDEC-004.md, blob 93ccaf6dc5bdbd5c90dd32ad7ca96920b825fdf8: C18 selector-parametric exact shared DAG, 2048 selector answers, three algebras; semantic equality and typed operation ledger. Scientific merge 7eff1025e97ff962a6fed81e6f2fa0f4d14653a3. No runtime advantage inferred from event counts.
- QTR-TCM-C72-INTERFACE-001.md, blob 4713067267d0cb98f1791a8849875f46cb024e8f: exact inverse map between 42 selector and syndrome/logical functionals; 4096 classes per syndrome; independent correction scoring. #114 reports protected C72 interface result.
- QTR-QLDPC-SCALE-001B.md, blob 6f42a29948a5e05fcb277cff328340a3f74e0cbb: finite structural ladder 72,90,108,144,288,784; fixed min-fill widths 18,25,30,34,79,201. These are named-order widths, not minimal treewidth or intractability proofs. Dense binary factor peaks at C90 2^26, C144 2^35, C288 2^80. This warns against simply scaling the exact route; width can depend on representation and order.
- Exact source/evidence paths located: reference/tcm_qdec_004.py, reference/qldpc_scale_001a_symbolic.py, reference/qldpc_scale_001b.py, reference/tcm_c72_interface_001.py, reference/tcm_qdec_compare_001_exact_cell.py, evidence/TCM-QDEC-004-report.json, evidence/QLDPC-SCALE-001B-report.json, evidence/TCM-C72-INTERFACE-001-report.json. Full code/API audit and artifact replay remain outstanding. #114 remains isolated; no C90 outcome files inspected.

## WP01: candidate mathematical contracts

Let e be a binary fault vector with nonnegative weight w(e), H the syndrome map, L a consistent logical label map (or affine reference at fixed syndrome). Z_l(s) = sum of w(e) over He=s and Le=l. Z(s) = sum_l Z_l(s) > 0 for supported syndromes. Under normalized physical probabilities, class posterior is Z_l/Z and candidate a's conditional excess 0–1 loss is (max_l Z_l - Z_a)/Z. Maximum-weight error and min-plus are not generally class-mass ML. Joint Pauli/spacetime faults require an explicit factor model; binary independence below is a restricted first contract.

### Contract A: disjoint accounted mass

An accounted set A and its complement Rset partition the feasible fault set. Let A_l be exact accounted class mass and R a sound upper bound on the mass of Rset. Then A_l <= Z_l <= A_l+R. If A_a > max_{l!=a} A_l + R, a uniquely maximizes class mass. With positive accounted total S, conditional excess loss is bounded by min(1, max(0,max_{l!=a} A_l+R-A_a)/S). Proof: every residual mass is nonnegative and at most R; Z >= S. Include unvisited classes at zero accounted mass, detect when no competitor exists, handle ties with frozen tie policy and S=0 with separate no-certificate status. Use exact or outward-rounded accounting, not ordinary approximate floats.

### Contract B: affine cylinder pivot upper bound

For independent binary fault factors w(e)=product_j w_j(e_j), w_j >=0, stack syndrome rows with selected logical constraints to form M and target t. A cylinder fixes coordinates F to f. Let remaining R have column span of rank r; define residual t'=t+M_F f over GF(2). If t' lies outside span M_R, cylinder mass is zero. Otherwise choose P subset R with columns a basis of that span and let Q=R minus P. Each assignment q on Q has exactly one compatible pivot assignment p. Therefore

U(M,t,F,f;P) = product_{j in F} w_j(f_j) * product_{j in P} max_b w_j(b) * product_{j in Q} (w_j(0)+w_j(1))

is an upper bound on the exact constrained cylinder mass. Proof: substitute the uniquely determined p(q), replace each pivot weight by its maximum, then factor the sum over q. No positivity or normalization needed. For normalized BSC(p), U = P(e_F=f) * max(p,1-p)^r on a feasible cylinder. With nonidentical normalized independent weights, prefer a maximum-cost independent basis with costs -log(max_b w_j(b)) (if factors are strictly positive/normalized); greedy matroid basis selection gives the tightest pivot-product bound within this restricted family. More generally normalize by total per-variable mass when positive; zero-total factor makes all mass zero.

This supplies a deterministic relaxation for groups of logical classes: fix only a prefix of logical bits in M, so its mass bounds each member class without evaluating members separately. A group disjoint from candidate can be pruned if U_group < lower bound for candidate. The candidate's own group must be split or exclude the candidate rigorously before comparing. This is not a guaranteed tight bound; e.g., high-rank parity constraints can leave bound nearly vacuous relative to syndrome evidence. Rank is not a measure of posterior ambiguity.

### Contract C: compositional refinement

Maintain disjoint logical-prefix groups covering all competitors and disjoint physical cylinders inside each group. Sum valid upper bounds over disjoint cylinders; intersect with parent bound using min(parent, sum children). Lower bounds sum disjoint accounted configurations; use max of alternative lower bounds for the same mass. For overlapping decompositions do not add bounds as if disjoint. A candidate lower bound greater than maximum of group upper bounds certifies the unique winner. A regret bound uses maximum group upper bound minus candidate lower bound and a positive lower bound on total syndrome mass. Shared factor products and GF(2) elimination states can be cached only under exact dependency and channel-version keys. A query-specific residual update can change consistency; a stale cached bound is inadmissible unless proven valid.

Proposed next mathematical discriminator: compare this pivot baseline against mini-bucket/region bounds, contrast-aware cancellation, and shared selector DAG bounds. Derive conditional separator messages carrying interval-valued masses; eliminate nonnegative factors with sound lower/upper products and sums; preserve shared-variable consistency or relax explicitly for upper bounds. Avoid counting duplicated factors or multiplicity from redundant stabilizer generators. Do not claim a new complexity law until acquisition, memory, group count and refinement work are bounded.

### Counterexamples and limitations

- Independent factors can become strongly correlated after syndrome conditioning. Product of conditional marginal estimates need not bound joint class mass.
- All classes with nearly equal masses can force many refinements; a large rank or small local BP residual cannot guarantee a useful global decision margin.
- An aggregate group bound can be much larger than any single member and fail to prune even when the actual winning class is clear.
- Sum of child upper bounds may exceed the old upper bound; retain the minimum of independently sound bounds.
- Zero syndrome probability, tied classes, zero factors, redundant rows, dependent logical labels and impossible residuals must be explicit branches.
- Certificates for the assumed distribution do not certify noise-model adequacy, hardware performance or circuit-level reliability.

## Initial deterministic checks (contract verification only)

The companion script qtr_generalizable_contract_checks.py was executed with Python locally: 2442 exact enumerated affine-cylinder comparisons, 494 strict bounds, 1797 zero bounds, 105 strict decision certificates and 12096 regret inequalities on a finite integer grid. No failures. Seed 375001. SHA-256 of executed script 75f78d8ef27d69f3862b9681969f0835af956f00bc3d3a3d13493ef8a12cf1b7. These small checks are algebra regression fixtures, not decoder-quality results; no C90 outcomes or larger-code experiments.

## Comparator design (not frozen for realization)

Compare strongest available baseline BP+OSD, Relay-BP, LSD, OTF, adaptive disagreement, region-bound certification from the closest preprint, and exact TCM where tractable. Compare pivot-only, group+shared pivot, bounded regions, and shared-compiled certificates at identical syndrome input and logical scoring. Measure candidate regret against exact where available, absolute logical failure, certificate coverage, deadline failure, compilation and online work, cache/refresh, peak memory, tail latency, throughput. Use actual code matrices and noise models later, independent train/calibration/test by code and noise regime, paired statistics and preregistered sample power; no larger-code runs in this authorization. For an offline cost B and online saving Delta>0, break-even N>B/Delta under stable reuse and matched units; include refresh and fallback in actual ledger. Freeze relative and absolute risk tolerances, coverage floor and deadlines before held-out evaluation; a zero observed failure count is not zero risk. Exact labels on a tractable subset do not justify all-case optimality. Separate deterministic, randomized-with-coverage, and heuristic routes.

WP00/WP01 remain open: byte/source locks, full closest-reference theorem comparison, protected source/API audit, interval separator composition and adversarial cost model, final bounded comparator protocol and independent review/admission are required. No authorization for WP02 or experiments beyond small mathematical checks.
