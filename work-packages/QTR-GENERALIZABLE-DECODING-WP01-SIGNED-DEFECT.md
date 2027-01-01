# WP01 — signed Fourier defect envelopes

Continuation of WP01-FOURIER-COMPOSITION under #377. No #114 data or larger-code experiments. Candidate proof, no novelty or certification claim.

## Statement

Consider one exact conditional XOR-convolution branch on G=F_2^k. Let the candidate a equal the separator shift plus the XOR of regional centers a_i (arbitrary choices, not necessarily positive-cone witnesses). Set c_i(q)=chi_q(a_i) fhat_i(q), M_i=fhat_i(0), C(q)=prod_i c_i(q), and N=2^k. Then |c_i(q)|<=M_i by nonnegative regional mass. Let D=sum_q max(0,-C(q)).

The contrast identity remains
N [F(a)-F(b)] = 2 sum_{q:q dot (a+b)=1} C(q).
For a selected set Q of positive-product characters define P_Q(b)=sum_{q in Q:q dot (a+b)=1} C(q). Any upper bound U>=D gives
F(a)-F(b) >= (2/N)(P_Q(b)-U).
In particular if Q spans G and min_{q in Q} C(q)>U, a is unique mode. More generally, the same bound controls conditional regret with a positive lower bound on syndrome mass; zero bound does not prove uniqueness. A negative lower bound is an inconclusive certificate, not a wrong correction.

## Local and pairwise defect composition

Every q with negative product has at least one negative local coefficient. Applying the union bound to nonnegative absolute product weights yields
D <= U1 = sum_i [sum_q (-c_i(q))_+ * prod_{j!=i} M_j].
For m>=2, replace one mass factor by its actual character-dependent magnitude:
D <= U2 = sum_i min_{j!=i} [sum_q (-c_i(q))_+ |c_j(q)| * prod_{h notin {i,j}} M_h] <= U1.
Proof: for each i, each choice of j is an upper bound on the absolute product mass supported on c_i<0, and the union of those supports covers C<0. The minimum preserves validity. Negative signs may cancel in the product; union bounds double-count them deliberately and may be loose.

If centered regional supports lie in subspaces V_i with rank r_i, c_i depends only on B_i^T q. Consequently the local sum equals 2^(k-r_i) times the sum over the 2^r_i local characters. The pair sum likewise equals 2^(k-r_ij) times the sum on the image of q -> (B_i^T q,B_j^T q), where r_ij=dim(V_i+V_j); use an exact GF(2) image basis, not the unrestricted Cartesian product unless the image is the whole product. Fibers all have equal cardinality by rank-nullity. These expressions can therefore be evaluated without global character enumeration. Products and sums require exact or certified interval arithmetic; use lower/upper bounds with sign-safe multiplication. Min over a declared subset of partners is still sound if the subset is nonempty. A zero-mass branch can be removed directly. If m=1, use U1.

Analogous subset bounds keep several actual local factors, with cost exponential in the rank of their joint support. This gives a principled hierarchy from single-region bounds to coupled local defects. It is not an automatic tractability theorem: joint rank may grow, the minimum positive basis coefficient may be exponentially small, and an aggregate defect bound can exceed it even for a clearly optimal class. A refined contrast-specific bound restricts the negative mass to q dot(a+b)=1, at the price of a further parity constraint; grouped rivals require a uniform bound over the group. No claim that the sufficient conditions are necessary.

## Verification and limitation

Executed reference/qtr_fourier_defect_checks.py locally, seed 375003, SHA256 0575916dcfa3b6104bb64f2bb341f4e219e14fece3dcaa3cb93636b009ef7dd0. Output: cases=300 contrast_checks=5662 strict_pair_tightening=284 failures=0. These are arbitrary positive local weights on small overlapping coordinate supports, with an explicitly enumerated global table as oracle; center labels in the fixture are relative to the candidate (zero after centering). The fixture checks D<=U2<=U1 and every reported contrast bound; 284/300 cases show strict tightening of U2 over U1, not 284 certified winners. The compressed rank-image evaluator and exact sign-system solver are not yet implemented or replayed. No empirical evidence of useful certificate coverage on real codes.

## Next target

Implement the compressed evaluator and validate against this finite oracle, then investigate sharper contrast-specific defects, separator acquisition, and baseline region-elimination cost. Freeze a later real-code protocol measuring effective support rank, sign defect, certified margins, coverage and amortized acquisition costs; no larger-code run authorized by this WP01 checkpoint. Classical harmonic-analysis identities and the union bound are not claimed as original; their useful application to scalable qLDPC decision certification is an open hypothesis.
