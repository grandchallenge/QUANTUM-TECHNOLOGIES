# WP01 — Fourier-positive logical decision composition

Candidate mathematical checkpoint under execution #377 and Council #375. Predecessor PR #379 head 11adbed40182feba8714f4a1079be25876937718. No outcome access to #114, no larger-code experiment, no scientific admission or novelty assertion.

## Exact boundary model

Fix syndrome s. Condition on an explicit separator assignment h that makes disjoint regional fault variables independent in the constrained nonnegative factor model. Assign each original factor to exactly one region or separator, count each global feasible fault once, and use a linear logical map (or consistent affine syndrome reference). Regional logical contributions add in G=F_2^k; a fixed separator contribution is d_h. Let f_{hi}:G -> R_{>=0} be each unnormalized regional pushforward mass (including its own factors); separator weight w_h>=0 is counted once. Then
Z(x)=sum_h w_h (f_{h1}*...*f_{hm_h})(x+d_h),
where convolution uses XOR. This representation is conditional on actual separator factorization, not merely partitioning the detector graph. Internal syndrome constraints are included in local factors; checks crossing regions must be resolved in h or via an exact boundary-state contraction. A separator may be exponentially expensive; do not hide its acquisition cost.

## Theorem 1: positive-character cone and mode preservation

For q in G, write chi_q(x)=(-1)^(q dot x), and Fhat(q)=sum_x F(x) chi_q(x). Suppose each regional measure has a center a_i such that c_i(q)=chi_q(a_i) fhat_i(q)>=0 for all q. Let a=d+XOR_i a_i. For the branch convolution F shifted by d, its centered transform is C(q)=prod_i c_i(q)>=0. Walsh inversion gives for any b:
2^k [F(a)-F(b)] = 2 sum_{q:q dot (a+b)=1} C(q) >=0.
Hence a is a global mode without evaluating any full class-mass table.

Proof: the Fourier transform of XOR convolution is the pointwise product, by expansion and multiplicativity of characters. Translation supplies the character phase. Subtract the inverse-transform expressions at a and b; every term is nonnegative. Equality occurs precisely when a+b annihilates every q with C(q)>0. Thus the full set of maximizing classes is a+span({q:C(q)>0})^perp. This describes ties, not their canonical representative; if strict uniqueness is not established, the existing tie policy still applies.

If a selected set Q of characters with C(q)>0 spans G, strict uniqueness follows. An explicit unnormalized margin is
delta = 2^(1-k) min_{q in Q} C(q).
For every b!=a at least one member of Q separates a and b. If Q fails to span, no strict conclusion from that Q alone; exact support span may be larger.

## Theorem 2: inexpensive verification on low-rank logical supports

Suppose f_i is supported on a_i+V_i, with a given basis matrix B_i of rank r_i. More generally choose an affine offset o_i and express f_i(o_i+B_i t)=g_i(t), t in F_2^{r_i}. Let local Walsh table G_i(u)=sum_t g_i(t)(-1)^(u dot t). Compute G_i using a fast Walsh-Hadamard transform with O(r_i 2^r_i) additions/subtractions. For any global q, fhat_i(q)=chi_q(o_i) G_i(B_i^T q). Because B_i has full column rank, B_i^T is surjective.

To acquire a sufficient center rather than assume it, solve the following linear equations for v_i in F_2^{r_i}: u dot v_i=0 if G_i(u)>0 and =1 if G_i(u)<0; omit zero coefficients. A solution gives center a_i=o_i+B_i v_i and all centered coefficients nonnegative. Inconsistency is an explicit certificate failure, not evidence that the regional mode is wrong. These equations follow directly from the sign condition; Gaussian elimination processes at most 2^r_i equations of width r_i. Verify a proposed center by the same local sign table. Global positive-spanning check can try the k coordinate characters, each evaluated through B_i^T q, without constructing a 2^k table. If all local centered coefficients are strictly positive then every global coefficient is positive, so this basis necessarily succeeds. More generally a search for a positive spanning set is an extra cost, not free.

Conditional on acquired local tables, local verification costs O(sum_i poly(r_i) 2^r_i), plus binary basis/character operations and k*m scalar products for the coordinate-basis check. Exact arithmetic bit lengths, separator width/count and regional mass acquisition must be recorded separately; no end-to-end near-linear theorem. For k independent 1-bit regions with integer weights (3,1), the winner is all zero, certified using 2k local entries even though 2^k joint labels exist. At k=128 the 256 entries describe 2^128 labels. This is a deliberately structured example, not a qLDPC benchmark or generic complexity lower bound. The selected-basis normalized margin 2^-128 is very conservative versus actual gap (1/2)(3/4)^127, which highlights a weakness of coarse certificates.

## Theorem 3: mixture composition under unresolved separator states

Partition separator states into good and unresolved/bad sets. Suppose every good branch (including its separator shift) has the same certified maximizing class a and certified unnormalized gap delta_h>=0 (strictly positive when available). If unresolved contribution at any competing class is at most U, then
Z(a)-Z(b) >= sum_good w_h delta_h - U
for all b!=a. Thus sum_good w_h delta_h > U certifies unique global winner. With positive lower bound L on total syndrome mass, conditional excess logical risk of a is at most min(1,max(0,U-sum_good w_h delta_h)/L). This is a model-conditional regret bound, not a circuit reliability claim.

Use disjoint unresolved-state total mass for U if nothing sharper is known. If each unresolved branch has certified local total-mass bounds M_hi and peak bounds P_hi, then nonnegative convolution and ||f*g||_infty <= ||f||_infty ||g||_1 give
U <= sum_bad w_h min_i [P_hi prod_{j!=i} M_hj]
when this expression is itself used as the upper-bound value (i.e. define U by the RHS, optionally min with another valid upper bound). Proof: each adverse branch's point mass is at most the displayed product for every choice of i; the contribution at a is nonnegative. Never use a bound on a subset of bad states as a bound on all. The bound permits unexpanded adverse groups if their aggregate point-mass bound is independently sound. For all-good mixtures with zero strict gaps, a is still a mode. Different branch centers cannot simply be XORed or majority-voted.

## Adversarial controls

Local mode alone is insufficient. On F_2^2, f=(3,1,2,2) and g=(4,3,1,3) both uniquely maximize at 0, but f*g=(23,21,20,24) uniquely maximizes at 3. Correlated region variables without exact conditioning invalidate the convolution identity. A uniform distribution has no positive nontrivial characters and cannot establish uniqueness. Bad branch mass may flip a local decision; do not confuse certification failure with incorrect decoding. Dense regional logical support or separator enumeration can erase all savings. The sign condition is sufficient, not necessary; globally positive products can arise by cancellation of negative signs even when a local center cannot be found.

## Exact regression evidence

Executed reference/qtr_fourier_contract.py locally, SHA256 dbd67163531c56ac0084d82c1909881deb8aeaaaa90e2889382277c7c99148bf, seed 375002. Output: modes=240 contrasts=5112 mixtures=240 failures=0; local-mode counterexample as above; structured k=128 arithmetic illustration without global enumeration. Positive controls deliberately use autocorrelation plus identity mass to construct strict positive local spectra; they test the theorem, not prevalence. Mixture tests adversarially assign an integer mass below the gap to one competing class (some R=0); they do not test the sharper peak bound or all adverse cases. The center-acquisition linear solver and interval-certified transforms remain proof-level contracts, not implemented in this fixture. No external or independent certification.

## Novelty and next discriminator

Fourier convolution, positive-definite functions and the associated maximum-at-identity fact are classical harmonic analysis. The proposed application is to use a local sign witness, low-rank logical support, and separator mixture margin as one compact logical decision certificate, rather than reconstruct joint probabilities. Novelty and practical incidence are unresolved. Compare with [Krishnamoorthy et al., certified qLDPC decoding](https://arxiv.org/abs/2608.25545), region bounds, and existing exact TCM selector compilation; no claim of superiority. Also inventory Fourier-domain code decoding and rank-decomposition DP. A next bounded WP01 mathematical task: derive a signed-defect envelope for regions that fail the sign system, and prove or refute acquisition economies under a stated separator model. Then design a frozen test of incidence, rank, separator cost and margin tightness on real source-locked codes; execution outside WP01 requires separate authority. C90 #114 remains untouched.
