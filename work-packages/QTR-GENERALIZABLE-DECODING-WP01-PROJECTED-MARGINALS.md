# WP01 — decision-preserving decomposition and projected marginal certificates

Candidate checkpoint, execution #377, Council #375. Predecessor PR #379 head cf00a3720c2e0563645ee48cc0063cf57c6231ff. No #114 outcome access or changes; no larger-code experiments or paid resources. Restricted C18 reference control only. This is not protected admission or certification.

## 1. Regional interface ranks and phase alignment

Partition fault columns into I_i. Let H_i,L_i be regional syndrome/logical maps and U_i=im H_i. Conditional on regional syndromes h_i, regional faults have independent unnormalized measures f_i(h_i,x) under independent nonnegative physical factors. Global Z(s,x) is the sum of XOR convolutions over h_i with XOR_i h_i=s; every fault is counted once. This conditioning is essential.

Define b_i=dim(U_i intersect sum_{j!=i}U_j) and r_i=dim L_i(ker H_i)=rank([H_i;L_i])-rank(H_i). For a reachable s, possible h_i form an affine translate of the intersection in b_i. Compatible tuples have exactly 2^B members where B=sum_i rank H_i-rank H, by rank-nullity of the addition map from the direct sum of U_i. The local conditional logical support is contained in an affine translate of V_i=L_i(ker H_i). These are representation-dependent interface costs; they are not a complexity lower bound on every decoder.

A sufficient shared Fourier phase witness consists of a common GF(2) linear map T from syndrome space to logical space and regional offsets a_i such that, for every h_i extendable to s and every character q,
(-1)^(q dot (a_i+T h_i)) fhat_i(h_i,q)>=0.
Every compatible branch then has the same maximizing logical class a(s)=XOR_i a_i+T s. The previous Fourier theorem proves each branch has this mode and nonnegative mixing preserves it. Existence can be decided by binary linear equations on entries of T and a_i: each nonzero coefficient imposes its sign equation. Zero coefficients impose none. For a local affine support with rank r_i, require a_i+T h_i to belong to that affine coset and use the 2^r_i local sign equations; membership ensures phases for all characters annihilating V_i agree. No cheap acquisition of local tables assumed. The replay explicitly enumerates q for small k=4; compressed sign solver not implemented. If every region is logically deterministic conditional on h_i, common alignment forces all compatible branches to have the same label, impossible if two different logical labels have positive global mass. Thus reducing all r_i to zero can make this strong certificate impossible.

## 2. C18 structural replay (small protected-code control)

Source: reference/tcm_qdec_004.py at protected base c3c0b847b60190438f82ccc9d12d5f20467930fd, blob b2132884da8381412dc0f9ba6f6dff455e3ca916; construct_code and SOURCE_LOGICAL_Z. Reconstructed the specified 3x3 cyclic shift A,B and four logical rows; rank H=7 and rank [H;L]=11 verified. Independent BSC p=.1 integer weights (9,1) match prior source metadata. All 128 reachable syndromes; these are equally counted structural controls, NOT channel-weighted success estimates, independent test corpus, or C90 quality evidence.

| Partition | b_i | r_i | B | gauge witnessed /128 |
|---|---|---|---:|---:|
| two halves | 7,7 | 2,2 | 7 | 0 |
| three contiguous | 6,4,6 | 0,0,0 | 10 | 0 |
| three paired-cell | 6,6,6 | 0,0,0 | 11 | 0 |
| singletons | all 1 | all 0 | 11 | 0 |
| unsplit | 0 | 4 | 0 | 37 |

Every accepted gauge checked against exact C18 oracle; no violations. Synthetic coupled positive fixture 2/2. Scope: four chosen splits, no general impossibility for C18 or BB codes. Failure of sufficient condition is not wrong decoding. Small control derived from protected source rather than new large-code campaign.

## 3. Alternative: projected marginal decision certificates

Let Z be total syndrome mass and candidate a be any fixed logical label, chosen without the oracle. For a basis of logical characters q_i, define mismatch events E_i={q_i dot (ell+a)=1}. Let U_i upper-bound the unnormalized mass of E_i and J_ij lower-bound the mass of E_i intersect E_j. The candidate is the complement of their union because the q_i span. For any spanning forest T on the mismatch indices,
L_a=max(0,L_Z-sum_i U_i+sum_{ij in T} J_ij)<=Z_a,
where L_Z<=Z. Proof: on any realization, the induced forest on active events has number of vertices minus edges at least one when nonempty, else zero. Integrate the pointwise indicator inequality. This is the classical Hunter union bound (1976), not a new probability inequality; publisher source https://www.cambridge.org/core/journals/journal-of-applied-probability/article/an-upper-bound-for-the-probability-of-a-union/092D711504BA968EF0D1D903A2685D60. A maximum-weight spanning tree maximizes the subtraction using exact or nonnegative lower intersections. Missing edges may be assigned zero. Every competitor mismatches at least one basis bit, so Z_b<=max_i U_i. Thus L_a>max_i U_i certifies the unique global winner. For incomplete character span, this certifies at most a quotient group.

## 4. Pairwise rival exclusion without enumeration (2-SAT)

Suppose sound upper bounds U_i(t), U_ij(t,u) are available on each one-bit or two-bit pattern, in coordinates relative to a. Any competitor of mass >=L_a must satisfy every unary/pair pattern whose upper bound is >=L_a. For each upper bound <L_a, forbid that pattern with a unit clause or two-literal clause. Add a forced mismatch bit i=1, and run 2-SAT for each i. If all k instances are unsatisfiable and L_a>0, no nonzero competitor reaches L_a, so a uniquely maximizes mass. This follows from inclusion of each single logical class in every one/two-bit event consistent with that class. Strict threshold handles ties correctly. Do not use ordinary floating point for rigorous inequalities. Cost of graph construction and k SCC tests is O(k(k+E)) once upper marginals are acquired; E denotes measured pairs. If satisfiable, result is inconclusive; use more constraints/refinement. This can be stronger than max single-bit bound but need not add any coverage. For arbitrary distributions first and second moments cannot fully identify the mode (uniform even vs odd parity on >=3 bits have identical one/two-bit marginals); no universal certificate from these marginals alone.

Projected acquisition: compute joint mass of syndrome plus one or two selected logical parities, rather than all k. Exact DP over reachable syndrome/selected parity has at most 2^(rank H+2) states per pair, versus 2^(rank H+k) for full table. This does NOT solve exponential syndrome width; separator/region approximation and certified intervals are required at scale. Cumulative work across pairs can exceed full inference for small k. Compare selective pairs vs full acquisition at matched risk and include all acquisition cost.

## 5. Exact projected control

C18, fixed protected logical basis, candidate chosen by independent marginal majority (ties choose zero), weights (9,1). Independently compute syndrome-only and one/two-parity projected DP tables; full 2048-state logical DP used only as verification oracle. All unary and pair projected entries agree with oracle sums. Counts across 128 reachable syndromes:
- marginal-majority candidate is an exact mode (ties allowed): 89;
- single-bit union certificate unique: 19;
- Hunter tree lower bound plus max single-bit rival upper: 37;
- tree plus 2-SAT pair exclusion: 37 (no additional certificates);
- exact ties: 91. Thus tree certifies every unique-mode syndrome on this finite control, no tied syndrome and no false certificate. This is NOT a 100% decoding claim.
- Largest projected table: 512 entries vs full 2048; total final entries acquired: 128+4*256+6*512=4224 > 2048. No overall computational advantage established. No physical timing claim.
- 400 further seeded arbitrary integer distribution controls, zero violations; pair-based certificate increased coverage over unary-only in 172. These controls are not quantum-code benchmarks.

Local execution readback: separator.py SHA256 c46a6d73c0cc0043bf427b4c4c1d21435b71fa275c9034f9e2dff87bdd7910c8, marginal.py SHA256 a08572d728048654b92bf11c4388ea823464bfa8d1ea1d94536d2f2293016a58; deterministic seed 375005. Source files attached as reference/qtr_separator_alignment_control.py and reference/qtr_projected_marginal_control.py (the latter import adjusted to repository filename; replay of exact committed bytes required before admission). No independent verification.

## 6. Research decision

Do not chase phase alignment by increasing separator enumeration. Retain it as an optional fast sufficient test. Prioritize certified projected marginal acquisition at bounded separator width, using adaptive character selection and sparse intersection forests. The next theorem must explain when projected marginal bounds can be obtained from local factor contractions cheaply enough, without replacing one exponential object by another. Compare with existing region elimination, Hunter/multitree bounds, and inference/constraint-programming marginal relaxations; novelty remains open. Require selection overhead, cumulative work, width, peak memory, certificate coverage and regret at matched risk. A negative result on real-code economics is a valid outcome. Full source locking and WP00/WP01 protected admission remain outstanding; no WP02 or larger-code execution authorized here.
