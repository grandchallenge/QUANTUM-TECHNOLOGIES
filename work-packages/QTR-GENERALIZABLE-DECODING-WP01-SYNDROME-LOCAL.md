# WP01 — syndrome-local signed acquisition and exact regional character reuse

Candidate checkpoint under #377, Council #375. Previous PR #379 head 170f891bcffa74fc193344b7e14ef1bebab448e7. Restricted protected C18 source control; no C90 #114 outcome access, controller changes, larger-code experiments, paid resources or certification.

## 1. Fixed-syndrome trellis theorem

Order independent binary fault coordinates j=1..n. H_j and L_j are syndrome and logical columns. Let P_i=span{H_j:j<=i}, S_i=span{H_j:j>i}, R=rank H. For reachable observed syndrome s, the possible partial syndromes of feasible complete faults at cut i are precisely
A_i(s)=P_i intersect (s+S_i).
This affine set is nonempty: restrict any witness e0 with H e0=s to its prefix. Its direction space is P_i intersect S_i, hence its dimension is w_i=rank(P_i)+rank(S_i)-R, and its cardinality is 2^w_i. Proof is the dimension formula and feasibility of independently realizing prefix and suffix syndromes. For inconsistent s the mass is zero. Zero physical weights may eliminate some feasible paths but not enlarge the structural trellis.

Let t_i be partial syndrome and retain only t_i in A_i(s). At each edge bit b, t_(i+1)=t_i+b H_(i+1), and edge factor is w_(i+1)(b)(-1)^(b q dot L_(i+1)). Summing signed path weights from 0 to s yields W_s(q), because each complete feasible fault has exactly one path. Layer dynamic programming uses at most 2^max_i w_i scalar states; accepted edge updates E=sum_i |edges_i| <=2 sum_(i=0)^(n-1) 2^w_i. Actual bit complexity includes magnitude, sign cancellation, structural preprocessing and indexing. The order may be selected using H alone; minimizing width is not guaranteed easy.

## 2. Affine reuse across observed syndromes

Compute one witness e0 by GF(2) elimination. Substitute e=e0+y, H y=0. The zero-syndrome trellis topology, constructed from P_i intersect S_i, is reusable for any s; change edge weights/signs according to actual bit b=e0_j+y_j. Correctness follows from bijection between kernel and syndrome coset. No probability table for unobserved syndromes is required. Structural compilation can be performed by enumerating reachable zero-trellis states and pruning each transition by membership in suffix span, without materializing all syndromes. A witness is not a decoded correction and need not minimize weight.

These trellis state-space and coset-reuse facts are classical coding theory, not novelty. Initial relevant source-page readback: MIT 6.451 Lecture 17 (https://ocw.mit.edu/courses/6-451-principles-of-digital-communication-ii-spring-2005/video-lectures/lecture-17-codes-on-graphs/); On Syndrome Decoding of Convolutional Code Cosets (https://portal.fis.tum.de/en/publications/on-syndrome-decoding-of-convolutional-code-cosets/); Minimal Error-Trellises for Linear Block Codes (https://cris.tau.ac.il/en/publications/minimal-error-trellises-for-linear-block-codes/). Full bibliographic/byte locks and comparison to signed/parity trellis literature remain open.

## 3. New acquisition contract: regional character quotient

For a set of remaining fault coordinates J, define F_J(t,q)=sum_(H_J e=t) w_J(e)(-1)^(q dot L_J e). If (q+q')^T L_J=lambda^T H_J for some lambda, then
F_J(t,q)=(-1)^(lambda dot t) F_J(t,q').
Proof: the phase ratio on every feasible e is (-1)^((q+q') dot L_J e)=(-1)^(lambda dot H_J e), constant on the syndrome fiber. Equivalently, q+q' annihilates V_J=L_J(ker H_J), by rowspace/kernel orthogonality. More generally choose any witness e_t to compute the phase as (-1)^((q+q') dot L_J e_t); independent of witness. This is an exact quotient on character queries, not a statistical approximation. If all weights vanish the identity still holds. Unreachable t is identically zero.

The signature of q is the reduction of q^T L_J modulo rowspace H_J, using a fixed echelon basis. For a reachable t, cache the first queried representative and its signed mass under (J,t,signature,channel-version); later q in that class need only a sign correction. Across all q, number of signatures is 2^r_J where r_J=rank([H_J;L_J])-rank(H_J), but implementation must discover signatures lazily only for queried q, not enumerate all of them. For the affine zero-syndrome trellis at a cut, actual suffix syndrome is partial zero-trellis state plus the suffix syndrome of e0; use a fixed suffix witness translated by e0 to compute the phase. Cache is scoped to the actual syndrome and weights; signatures and topology reusable across syndromes but numerical values generally are not.

For a fixed syndrome and requested set Q, let d_i be number of distinct signatures of Q on suffix J_i. Memoized backward evaluation computes at most one scalar per visited (cut,state,signature); transition updates <= sum_i E_i d_i, d_i<=min(|Q|,2^r_Ji). This is a loose upper bound, actual lazy traversal may visit fewer. Exact sign lookup, echelon reduction, cache memory, arithmetic bit lengths, policy overhead, and any cross-syndrome acquisition must all be charged. A sufficient gain relative to independent scalar acquisition in update count occurs whenever a shared nonterminal subproblem is reached with positive outgoing degree; no claim that cache lookup is cheaper than recomputation in elapsed time. Full joint inference can also exploit local rank compression and further variable ordering. This quotient identity is elementary; its decision-directed deployment and economics need novelty audit, not assumed original.

## 4. Exact executed controls

Source: protected C18 construction and logical operators in reference/tcm_qdec_004.py at c3c0b847b60190438f82ccc9d12d5f20467930fd, blob b2132884da8381412dc0f9ba6f6dff455e3ca916; one CSS sector, integer BSC weights (9,1). All 128 reachable syndromes equally counted, not channel-weighted decoder accuracy. Existing WP01 fixed candidate, four basis and six pair-XOR query family, optimistic stopping. All scripts use exact JS BigInt, main functions executed in V8 before/with source commit; generated Node wrappers read back byte-equivalent but Node CLI not separately executed. No C90 data.

### Scalar trellis

reference/qtr_syndrome_local_trellis.js, commit 65eac9c1e9ced0fb34d82b4fc5f39f1f500394cd, blob da2ab8e008a91dd3992b1741cbe48b6a38e0add1.
Rank H=7. Structure-only greedy order minimizes next cut width over remaining single coordinates, tie lowest index; choose cheapest accepted-edge count among natural, paired interleave and greedy, without quality outcomes. Greedy order [0,1,2,3,4,12,5,13,14,15,16,17,6,7,8,9,10,11].
| Route | Peak states per scalar layer | accepted or global transition updates per query |
|---|---:|---:|
| all-syndrome signed DP |128|3070|
| fixed syndrome natural |128|1532|
| fixed syndrome paired interleave |128|1532|
| fixed syndrome greedy |64|636|

Greedy compile: 398 structural states across cuts, 636 retained edges, 794 candidate-edge feasibility checks, plus uncounted GF(2) ordering and basis construction. 4224 exact C18 scalar comparisons (3 orders x 128 syndromes x 11 queries); 15360 small seeded scalar checks with nonuniform/zero integer weights, impossible syndromes and repeated columns; 768 prefix character-equivalent pairs, 16400 prefix-syndrome phase checks (small exhaustive controls, not evidence of large-code prevalence). No violations.

### Matched fixed-syndrome full logical comparator

reference/qtr_syndrome_local_joint_control.js, commit d91469b0bc03aefd56c2ab59aa98661ce7fe2117, blob 0a07bfc7c1810ecf443da54e59ca282df6c5b5c3. Same greedy order, retain logical label as well as fixed-syndrome partial state; suffix feasibility filter; 3550 accepted weighted updates, 512 peak joint states for every s, all 2048 final class entries match independent all-syndrome oracle. Filter/lookup overhead excluded from update count. Independent signed queries cost 636 each; 5 queries cost 3180, 6 cost 3816, 7 cost 4452. Thus the local trellis by itself does not make selective acquisition cheaper for most cases.

### Lazy exact suffix-gauge reuse

reference/qtr_syndrome_local_gauge_reuse.js, commit 253df8f9b83bd4a1ed16b486679b1fa72d41da5a, blob 255b4635720c4b618ba6bc169276b1756b95fa85. Same greedy order, structural suffix signatures memoized lazily, per-syndrome numeric cache. Oracle built separately; checked wrapper verifies each query against exact oracle and returns candidate-calculated value only. 1003 actual query equalities, all intermediate decision bounds sound, 37 strict certificates unchanged. Prior request histogram reproduced (5:19,6:9,7:9,8:58,9:6,10:24,11:3). No new candidate/basis selection.

| Workload: all 128 distinct syndromes | weighted transition updates |
|---|---:|
| independent syndrome-local scalar acquisitions, same policy |637908|
| fixed-syndrome full logical inference |454400|
| syndrome-local selective acquisition with lazy quotient cache |360618|
| all-syndrome full logical table |32766|
| all-syndrome cached signed tables, 11 queries |33770|

Reuse reduces transition updates by 43.47% vs independent scalar and 20.64% vs matched local joint; all 128 cases fewer weighted updates than local joint, including all 37 certified decisions. First five queries cost 2036 updates with reuse; all eleven cost 3496. Certified subset 82766 vs 134832 independent scalar vs 131350 full local joint (37*3550). Across 128 cases: 159776 cache hits, 35968 sign flips on hits, 361621 recursive calls, 201845 total memo entries allocated, max 1924 retained numeric entries per syndrome; 108 distinct suffix/character signatures calculated (key is cut and requested q; this is count of signature computations, not necessarily distinct quotient classes). Cache peak is larger than full-local single-layer 512; not a RAM advantage. Exact bit arithmetic, phase work, cache/index costs, selection, compile/witness, oracle and timings not included in weighted transition totals. No full operational advantage claim. The exhaustive repeated/all-syndrome workload strongly favors all-syndrome caching at C18; the local route is motivated by sparse requested syndromes, bounded memory and larger ranks, not by this dense workload. Actual break-even depends on compile amortization, repeated-syndrome rates, per-query costs and memory; no general threshold.

## 5. Research disposition

Established exact syndrome-specific acquisition and exact cross-character reuse with structural state counts and bounded finite replay. The latter reduces weighted transitions against a matched fixed-syndrome comparator on C18, but memory and overhead may outweigh the gain. Not a real-time decoder, not a threshold/scaling result and not independent certification.

Next: design a bounded-memory liveness/cache policy for shared suffix states, compare with same-order rank-compressed joint DP and stronger trellis orders, and derive interval bounds permitting selective pruning of signed sums. Then test decision-directed acquisition cost vs full local inference and global amortization under preregistered realistic syndrome arrival distributions; no larger-code execution without reviewed authorization. WP00 content locks, theorem concordance and WP01 admission remain open; #114 unchanged.
