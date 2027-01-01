# WP01 — selective signed-parity acquisition and sound stopping

Candidate research continuation under #377 and Council #375. Previous PR #379 head 3b66c8a23c93ceaa27c70b8554a08d6db56a7218. Restricted exact C18 source control, no #114 outcome access or modifications, larger-code work, paid resources or independent certification.

## Signed projection

For independent nonnegative binary factors w_j(b), define W_s(q)=sum_{He=s} w(e)(-1)^(q dot Le), and Z(s)=W_s(0). For fixed candidate a define mismatch mass m(q)=(Z-(-1)^(q dot a)W_s(q))/2. For basis q_i, q_j, the symmetric-difference identity gives J_ij=(m(q_i)+m(q_j)-m(q_i+q_j))/2. Thus one additional signed parity suffices to acquire a pairwise intersection; no two-bit joint table necessary.

For H_j,L_j columns, signed DP starts f_0(0)=1, zero elsewhere, and uses f_{j+1}(t)=w_j(0) f_j(t)+(-1)^(q dot L_j) w_j(1) f_j(t+H_j). Induction proves f_n(s)=W_s(q). One scalar per reachable partial syndrome, not per logical label. Signed cancellation requires exact arithmetic or outward-rounded signed intervals. This is still potentially exponential in rank H, not a general efficient decoder; use separator contractions or other sound acquisition methods at scale.

## Decision bounds

For basis q_i and exact total Z, maintain lower intersection bounds J^-_ij=max(0,m_i+m_j-Z) for unqueried pairs and exact J_ij for queried pairs. A maximum-weight spanning tree T maximizes the valid lower bound L=max(0,Z-sum_i m_i+sum_{ij in T} J^-_ij). Hunter's forest indicator argument from prior WP01 applies. For interval measurements use sound lower total, upper mismatch and lower intersection, and handle dependence without treating rounded values as exact.

For any acquired spanning character set A, every rival b!=a has a mismatch on at least one q in A. Thus Z_b<=max_{q in A}m(q). Minimize this upper bound over all spanning subsets of acquired characters. The answer U is the smallest threshold u for which {q:m(q)<=u} spans the dual space. Proof: a spanning subset with maximal mass <=u exists iff the threshold set spans. Compute by sorting and incremental GF(2) elimination; no enumeration of rival labels. L>U certifies unique mode. The bound strengthens or remains equal as parities are added, and the tree bound is monotone with exact refinements. Ties and zero mass do not permit strict certification. Candidate is fixed by basis marginal-majority with tie zero before acquiring intersections; this need not be the true mode.

## Optimistic impossibility of certification within a fixed family

Unacquired pair intersections obey J_ij<=min(m_i,m_j), and their XOR mismatch obeys m(q_i+q_j)>=|m_i-m_j|, by event inclusion and symmetric difference. Replace unknown intersections with their upper bounds to compute L^+ (max tree; use exact known values). Assign all unknown XOR parity masses their lower bounds to compute U^- by the same rank-threshold procedure over the entire allowed query family. For every possible completion of this family consistent with known quantities, L_final<=L^+ and U_final>=U^-. Proof: max spanning-tree weight is coordinatewise nondecreasing, and rank-threshold optimum is coordinatewise nondecreasing in mismatch masses, with the full family available. Consequently L^+<=U^- proves no later query in this family can produce a strict L>U certificate for the fixed candidate and basis. It does NOT prove the candidate is nonoptimal, tied, or impossible to certify using another family. The extremes need not be jointly realizable; their use in opposite bounds is conservative. Report abstention or a separately governed fallback, not failure of QEC.

## Acquisition policy

Start with Z and k basis parities. Check L>U; then optionally check L^+<=U^-. Otherwise choose an unqueried pair. Three deterministic comparisons:
- lex: fixed coordinate-pair order;
- adaptive: choose maximum possible single-edge tree improvement plus possible rank-bottleneck improvement, using optimistic Frechet bounds; tie lex;
- optimistic: adaptive plus family-impossible stopping.
No policy sees the exact class table. Greedy gain is heuristic, not globally optimal query selection; no minimum-cost theorem. Query cost is equal in this restricted signed-DP model; later charge actual acquisition and policy overhead. Candidate/basis not updated.

## Executed C18 control and accounting

Source C18 reconstruction from protected reference/tcm_qdec_004.py at c3c0b847b60190438f82ccc9d12d5f20467930fd, blob b2132884da8381412dc0f9ba6f6dff455e3ca916. Fixed (9,1) integer BSC weights. All 128 reachable syndromes counted equally; full exact oracle constructed after policies finish. Exact BigInt arithmetic; script reference/qtr_selective_parity_control.js, commit b9fd8c84697d9f0bd356da2c52662ff0a80ec5fe, blob 24b628b6d486c6a7c1881894ea4c7d79d149f8fe. Executed same main function in V8, exact generated file readback matches. Node CLI wrapper not separately executed. 1896 intermediate candidate/rival bound comparisons and 500 additional arbitrary integer controls passed. No false strict certificates.

| policy | strict certificates | extra parity requests across 128 syndromes | extra requests among certified syndromes | family-impossible stops | exhausted without certificate |
|---|---:|---:|---:|---:|---:|
| lex |37|576|30|0|91|
| adaptive |37|573|27|0|91|
| optimistic |37|363|27|88|3|

All 37 unique-mode syndromes certified; 91 ties in oracle, which are not claimed detectable by the stopping rule. Optimistic requests histogram 0:19, 1:9, 2:9, 3:58, 4:6, 5:24, 6:3. Thus 36.65% fewer extra requests than adaptive (210/573), and 37.0% fewer than lex (213/576). Among successful certificates no pair queries needed for 19; one for 9, two for 9. The number of queries includes per-syndrome use of cached parity tables, NOT distinct contractions. All policies acquire the same 11 distinct global parity tables (Z, four basis and six pair XORs). The signed DP contracts all reachable syndrome states per query; no actual reduction in global DP executions from the stopping rule on this workload.

| measure | full joint DP | signed parity DP (all requested tables) |
|---|---:|---:|
| maximum states in one DP layer |2048|128|
| final entries summed across tables |2048|1408|
| weighted transition updates (two per input state) |32766|33770|

Signed path reduces single-layer state count 16x and final entries by 31.25% relative to full, and by 66.67% relative to previous 4224-entry unary/pair approach. But transition updates increase 3.06%, before query selection, sorting, GF(2), integer bit lengths, storage/caching, and verification costs. Peak metric is individual DP layer, not measured process RAM: cache retains all 1408 final entries in this replay. No runtime, energy or end-to-end advantage established. Exact oracle is excluded from candidate counts and used for verification only. No decoder correction-valued implementation, threshold, or C90 result. No novel classical Walsh or Hunter identity claimed.

## Next research target

The main unresolved acquisition question is whether a sound projected query can be delivered at *syndrome-local* cost (rather than computing a full table over all syndrome states) using bounded separator/interface contraction, memoized shared factors and interval messages. Selection should use expected certificate gain per measured marginal cost, but never rely on unknown exact scores. Compare cheap structural cost predictors and reuse against full contraction, exact projection, region bounds, and established decoders. Need an independently frozen real-code protocol after foundational review; no larger-code execution authorized by this checkpoint. WP00 full source lock, theorem concordance, WP01 admission and claim promotion remain open.
