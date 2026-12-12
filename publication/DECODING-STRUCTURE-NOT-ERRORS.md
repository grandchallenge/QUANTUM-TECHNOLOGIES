# Decoding structure, not errors
## What the C90 undertaking is testing, and where Grand Challenge Labs may have an advantage

*Grand Challenge Labs · Quantum Technologies Research · Public research exposition · 6 December 2026*

| Result status | Bounded structural and exact-inference results established; C90 comparison unfinished |
| --- | --- |
| Strongest supported claim | Redundant stabilizer coordinates can be removed exactly; reusable selector-parametric inference preserves the tested semantics and reduces duplicated abstract work on C18. A controlled C72 representation comparison establishes a smaller named-order elimination width. |
| Conditional on | The declared finite CSS code, one error sector, exact weights, selector basis and elimination construction; completion and independent scoring of the frozen C90 campaign for any C90 quality conclusion. |
| Not claimed | Discovery of the C90 code, first-of-kind priority, practical speedup, general scaling advantage, hardware threshold or autonomous code-discovery success. |
| Support route and foundation | Finite linear algebra over the two-element field, exact integer semiring inference, constructive variable elimination, independent finite computational checks and explicitly bounded negative results. |
| Review state | C18/C72 bounded results protected; mathematical compilation theorem is a proof draft with separate implementation and independent-review obligations. C90 pre-result qualification is complete; quality remains undisclosed. |
| First executable step | Complete and admit every frozen C90 class/algebra shard, fix all corrections, then independently score the matched comparison. |

### The question that motivates the work

A useful quantum computer must preserve information even though its physical components continually make mistakes. A code provides a way to distribute a small amount of logical quantum information over a larger collection of physical qubits. Yet a good code alone is insufficient: a decoder must decide what correction to apply from the partial information obtained by checking the device.

Consider the $[[90,8,10]]$ bivariate-bicycle code, which we call C90. It encodes eight logical qubits in ninety physical qubits, with source-reported distance ten. This code comes from Bravyi and colleagues' 2024 paper [High-threshold and low-overhead fault-tolerant quantum memory](https://arxiv.org/abs/2308.07915). GCL did not discover it. Our protected reconstruction verifies its binary check structure and ranks; the distance is not a new independent GCL certificate.

Why devote substantial resources to a known code? Because the difficulty of using a code is not exhausted by its nominal distance or encoding rate. It also depends on how expensive it is to extract the logically relevant information from the syndromes we observe.

Our question is whether algebraic relationships can be used to discover a reusable inference mechanism, rather than repeatedly paying for substantially the same computation. We have finite evidence that the representation matters. The ongoing C90 experiment tests whether our exact approach remains useful beyond the smaller instances.

## 1. The ambiguity that makes quantum decoding interesting

Suppose a measuring apparatus tells us that something went wrong, but not exactly where. Many possible physical errors are consistent with the same measurement result, or **syndrome**. In quantum stabilizer codes there is a further kind of equivalence: multiplying an error by a stabilizer does not change its logical action on the encoded state.

In the one-sector binary model used here, think of a physical error as a ninety-place string of zeros and ones. Two strings in the same stabilizer coset give equivalent logical corrections. The decoder does not have to guess which member of that family actually occurred; it must choose a correction from the appropriate family.

This is not a small distinction. The reconstructed C90 check matrices have rank 41 in each sector. For a fixed reachable syndrome, the possible physical errors fall into 256 logical classes. Each class contains exactly 2^41 physical error strings, about 2.2 trillion. There are 41 independent syndrome bits and eight logical-class bits. Across the full selector domain, there are 2^49 possible syndrome/class labels. These are mathematical cardinalities, not the size of our frozen experiment.

Imagine two classes consistent with an observed syndrome:

| Class | Illustrative physical error probabilities | Total class probability |
| --- | --- | ---: |
| A | one error of probability 0.04 | 0.04 |
| B | five equivalent errors, each of probability 0.02 | 0.10 |

The most probable individual error belongs to A. The most probable logical class is B. The example omits all other possibilities and is not a measured code outcome. It exposes why finding the lightest error and adding the probability of an entire class answer different questions.

For independent bit errors with probability p below one half, the probability of an error e decreases with its Hamming weight, the number of erroneous physical coordinates. But a class contains errors of many weights. The relevant probability for degenerate maximum-likelihood decoding is the sum of their probabilities, not just the probability of its lightest member.

## 2. The first saving: eliminate redundancy without losing information

The stabilizer checks themselves need not all be independent. A redundant check variable can lead to repeated descriptions of the same physical error. Linear algebra lets us select independent generators for the stabilizer space and thereby remove that redundancy exactly.

Use the binary field, where addition means XOR. Write every error in a specified class as

$$
e(a,z)=L(a)\oplus S(z).
$$

Here a is the combined syndrome and logical-class selector, L(a) is a chosen representative of that class, and z specifies an independent stabilizer combination S(z). In C90, a has 49 coordinates and z has 41. For a fixed a, varying z enumerates every member of the class once.

Let the map Phi collect the independent syndrome and logical functionals. Its kernel is the X-stabilizer rowspace in the one-sector construction: containment follows from commutation; equality follows from the verified rank and dimension. Choosing a right inverse L gives Phi(L(a)) = a. Thus the class decomposition is an exact change of coordinates, not an approximation or a learned compression.

At an individual qubit q, only the stabilizer generators touching that qubit contribute:

$$
e_q(a,z)=\ell_q(a)\oplus\bigoplus_{j\in J_q}z_j.
$$

The set J_q is the local incidence pattern. The representative coordinate ell_q(a) is zero or one selected bit in our chosen lift. A weight on each qubit can now be expressed as a local function of those few incident variables. The probability of an entire error is the product of local weights. The class score is the sum of that product over all z.

This exposes the relational structure. Instead of treating trillions of error strings as a flat list, we represent them by a network of local constraints and weight factors.

The choice of basis matters: removing a redundant coordinate does not automatically make every resulting graph sparser. A particular basis can increase local support. The improvement must therefore be measured on a common graph definition with a common ordering policy, not inferred simply from rank.

## 3. The second saving: eliminate variables, not every possibility

Once the class is represented by local factors, we can sum over a stabilizer variable and replace the factors that depend on it with a new factor. The new factor records the exact combined consequence of the eliminated variable for its remaining neighbors.

For example, if three factors meet at a binary variable z, summing out z produces

$$
g(u,v,w)=\sum_{z=0}^{1}f_1(z,u)f_2(z,v)f_3(z,w).
$$

There is no need to repeat this calculation for every assignment of variables elsewhere in the graph. It is the distributive law, applied systematically. This is the basis of variable elimination and closely related tensor-network contraction techniques.

There is a price: the new factor may connect variables that were previously separate. As elimination proceeds, these new dependencies can accumulate. The induced width measures the largest remaining neighborhood encountered under a chosen elimination order. A binary elimination step with width w may need to account for 2^(w+1) joint assignments. Five additional bits in that neighborhood mean a factor of 32 in this nominal table size.

This is the exact obstruction to scaling. Local sparsity is not sufficient by itself; a sparse initial graph can acquire large intermediate factors. The choice of coordinates and elimination order controls the amount of new structure created.

### A measured structural advantage on C72

We reconstructed two factor graphs from the same protected C72 check matrix: one with all 36 X-check variables, the other with an independent rank-30 stabilizer basis. We used identical qubit-factor definitions and identical deterministic min-fill policy, breaking ties by degree and then index.

| Quantity | Full check representation | Independent stabilizer representation |
| --- | ---: | ---: |
| Binary check variables | 36 | 30 |
| Primal graph edges | 216 | 151 |
| Named-order induced width | 23 | 18 |
| Corresponding peak joint assignments | 16,777,216 | 524,288 |

The six redundant check coordinates repeat every physical stabilizer combination 64 times. For positive sum-product weights, removing that repetition divides every class partition function by the same factor 64, preserving its ordering. For minimum-weight inference, repetition does not change the minimum at all.

The width difference corresponds to a 32-fold reduction in nominal peak joint assignments. It is an observed structural advantage for this representation and order. It is **not** a 32-fold measured runtime improvement, a global treewidth certificate, or a claim that the independent basis is always best.

![Effect of elimination order on the independent-basis C72 representation.](figures/paper_a_c72_elimination_width.png)

The figure illustrates another part of the same lesson: even after a basis is fixed, an elimination order changes the intermediate combinatorics. For the exact common-graph comparison, see the [C72 common-graph audit](QTR-C72-COMMON-GRAPH-AUDIT-001.md).

## 4. The third saving: compile the relationships once

Ordinary fixed-class inference starts with a particular numerical selector a and then eliminates the stabilizer variables z. Repeating the procedure for another class or syndrome can repeat a great deal of structural work.

We retain a symbolically instead. The local factors become expressions containing selector-dependent choices, and we eliminate only z. At the end, we possess a reusable expression graph whose inputs are the syndrome and logical-class coordinates.

![Selector-parametric compilation: separate structural compilation from numerical evaluation.](figures/paper_a_selector_pipeline.png)

The graph is a directed acyclic graph, or DAG. Nodes represent constants, selector choices, and exact algebraic operations. Structurally identical subexpressions are interned once and shared wherever they occur. This is hash-consing. It gives a deterministic representation under the specified construction and ordering rules; it does not assert a universally smallest expression or equality of all algebraically equivalent expressions.

The familiar analogy is a formula and its values. One can calculate a numerical answer separately for every input, or derive a formula that generates those answers. The formula may itself be expensive to derive and evaluate. Its advantage arises only if the structure it captures is reusable enough to justify its acquisition cost.

In our construction, specialization to a particular a commutes with the exact semiring operations used in elimination. The reference proof follows by induction over the elimination steps: specializing a symbolic local factor gives the corresponding numerical local factor; if that property holds before a step, it holds after the step because evaluation respects addition and multiplication. The root therefore has the same value as direct fixed-selector elimination.

The [compilation theorem draft](QTR-THEOREM-SELECTOR-PARAMETRIC-COMPILATION-001.md) makes the kernel and semiring hypotheses explicit. The mathematical identity is distinct from establishing conformance of each software implementation. Both matter.

### Why reuse is not automatically a win

Write C for compilation cost, E for evaluation cost per query, and B for the cost of an equivalent uncompiled query, with all three measured under the same resource model. For N queries the comparison is

$$
C+NE\quad\text{versus}\quad NB.
$$

If B is larger than E, the compilation can repay its cost once N exceeds C/(B-E). Otherwise it cannot do so under this simplified cost model. Real implementations also need to account for graph storage, caching, integer sizes, data movement, and resource limits.

This is a precise version of the research proposition: **acquire a reusable mathematical object whose construction cost is recovered through subsequent inference.** It is closely related to GCL's broader question of when discovering structure is less expensive than repeatedly computing its consequences.

### The bounded evidence on C18

The first exact test used a small enough code to check the entire selector domain, rather than relying on selected examples. The C18 code encodes four logical qubits in eighteen physical qubits. Its seven independent stabilizer variables and eleven selector coordinates give 2,048 selectors.

| Common abstract-operation ledger | Events |
| --- | ---: |
| Repeated fixed-class evaluation | 14,115,840 |
| Compilation | 10,160 |
| Evaluation of all selectors, three algebras | 12,694,528 |
| Complete compiled route | 12,704,688 |
| Reduction, including compilation | 1,411,152 (approximately 10.0%) |

All 6,144 scores, 2,048 representative/mapping entries, 384 winning-class tie sets and 384 deterministic decisions agree with the protected predecessor. The three compiled graphs contain 1,130 reachable nodes in total. No table of all selector answers is used as the primary compiled object.

![Reachable expression nodes in the three C18 compiled algebras.](figures/paper_a_c18_compiled_nodes.png)

The measured saving here is a reduction in an explicitly defined abstract-operation ledger, not in wall-clock time. The comparison is against our exact re-instrumented classwise predecessor, not against an optimized external decoder.

On C72, the method subsequently passed all 300 predeclared selector comparisons in each of three exact algebras against an independent fixed-selector oracle. A later frozen C72 interface experiment covered 329 inputs and all 4,096 logical classes for each input, with three-algebra correction-valued outcomes. These are substantial finite steps, not exhaustive validation of its 2^42 selector domain.

See the [method manuscript](manuscripts/COMPILED-EXACT-DEGENERATE-INFERENCE-DRAFT.md) and [C72 open research comparison](QTR-PAPER-A-OPEN-RESEARCH-COMPARISON-001.md).

## 5. One structure, three questions: why tropical mathematics is relevant

The local dependency structure is common to several kinds of inference. We may evaluate the local factors and combine them in different exact algebras, or semirings. Each algebra asks a different question. In the actual campaign there are separate immutable compiled graphs for the three algebras, not a claim that all numerical representations share one identical graph.

| Algebra | Exact objective | Meaning |
| --- | --- | --- |
| Min-plus, with representative and canonical-key payloads | Minimum Hamming weight and deterministic representative | Find the lightest possible physical error in a class. |
| Soft tropical, base 2 | Sum of 2^(90-weight(e)) over the class | Aggregate a different, base-2 weighted contribution of all equivalent errors. |
| Sum-product, BSC p=0.1 | Sum of 9^(90-weight(e)) over the class | Obtain the exact class likelihood numerator under the specified independent error model. |

For the binary symmetric channel (BSC) with p=0.1, a physical error of weight w has probability

$$
(0.1)^w(0.9)^{90-w}=\frac{9^{90-w}}{10^{90}}.
$$

Consequently the sum-product numerator gives the exact class probability after division by the common denominator. For comparing classes at a fixed syndrome, a further common conditioning factor is also irrelevant to the ordering. The base-2 sum corresponds to a different weighting, proportional to the independent bit-error model with p=1/3; it is not an approximation certificate for the p=0.1 objective.

The min-plus route retains the minimum-weight representative with deterministic tie conventions and a separately minimized canonical class key. The soft-tropical route aggregates all class members rather than taking only a minimum. Neither should be confused with maximum class probability under a different noise model.

This makes the comparison scientifically useful: the same relationships can be interrogated by optimization or by aggregation, and we can examine where their decisions coincide and where they diverge. The three objectives are not three votes on a common correct answer.

## 6. C90: why the remaining experiment is demanding

The transition from C72 to C90 was not a straightforward scaling success. Our original finite-ladder compiler reached its frozen peak-table bound at C90. Raising the peak-joint allowance alone by a factor of 100 cleared that particular gate, but the cumulative factor-table and abstract-operation budgets still failed. In the protected requalification, the named-order peak was 2^26 joint assignments, the factor-table count 201,384,562 against a limit of 2^27, and the compilation-operation lower bound 3,410,023,338 against a limit of 2^31.

Those failures show why a compact local description need not imply cheap global inference. They did not prove intrinsic intractability or physical memory exhaustion. The later frozen native route successfully compiled the three exact expression graphs, and all 921 comparisons on 307 predeclared selectors across the three algebras passed. The large compiled objects still require substantial resources to evaluate. The subsequent compact evaluator changes storage management, not the mathematical objectives or graph identities; its equivalence argument and differential tests are separate engineering evidence.

The present campaign covers 347 frozen error inputs, all 256 logical classes per input, and all three algebras:

$$
347\times256\times3=266{,}496.
$$

These evaluations are organized into 768 logical-class/algebra shards. A completed shard is not a successful correction, nor is it a quality measurement. A computational completion receipt establishes custody of the required exact results. Only after the whole frozen matrix is assembled are correction decisions fixed and independent scoring permitted.

This is deliberate experimental control. We must not inspect partial quality outcomes and adapt the frozen method to favor a preferred conclusion. Conventional comparison methods and their outcome records are independently bound. The final comparison must use the same inputs, exact correctness criterion, and declared tie policies.

The live [C90 execution docket](https://github.com/grandchallenge/QUANTUM-TECHNOLOGIES/issues/114) provides current engineering status. This article deliberately avoids copying a transient progress percentage into the durable scientific narrative. See the [conditional C90 result-paper specification](QTR-PUBLICATION-SPEC-002-C90-EXACT-INFERENCE.md) for exact activation and corpus identities.

## 7. What is actually differentiated from other research?

We must not mistake familiarity with a powerful mathematical toolkit for a competitive advantage. Stabilizer-coset likelihoods, graphical models, tensor-network decoding, exact elimination, knowledge compilation and semiring inference all have substantial prior art. The bivariate-bicycle codes themselves are also prior art.

The closest comparator identified in our protected November literature update is Krishnamoorthy and colleagues, [Certified decoding of quantum LDPC codes](https://arxiv.org/abs/2608.25545). Their fixed-class coset Markov random field and our affine stabilizer parameterization describe essentially the same underlying mathematical object, with different coordinate choices and counting conventions. Their work reports exact C72 decoding and develops certified approximate inference. Our own C72 results were recorded publicly in August, but publication chronology does not establish their internal research timeline or imply that either group drew on the other.

Our controlled common-graph reconstruction establishes a narrower structural difference between full-check and independent-basis representations. It does not compare the other team's executable implementation or establish a runtime advantage over their algorithm.

Our potentially differentiated contribution is the code-specific unified syndrome/logical selector interface retained symbolically through elimination, a reusable canonical expression object, and explicit preservation of exact score, tie, representative and correction semantics across three algebras. The closest inspected manuscript does not specify an equivalent symbolic query graph; absence from a paper is not proof that the technique is absent from the authors' software or wider research.

The [novelty and utility audit](QTR-NOVELTY-UTILITY-AUDIT-001.md) therefore treats this as a publication candidate rather than certified priority. The November update also distinguishes certified non-degenerate minimum-pattern decoding from exact degenerate class likelihoods. A fresh, comprehensive prior-art and implementation comparison remains necessary before a first-of-kind claim could be entertained.

## 8. The opportunity beyond brute-force exact evaluation

There is a valuable distinction between a reference decoder and a decoder intended to make decisions in real time.

An exact reference decoder gives a ground truth for diagnosing approximate algorithms. Its expense may be justified even if it cannot meet the latency requirements of a physical device. It can expose failures of belief propagation, tie handling, objective mismatch, and uncertainty estimates. It can tell us whether a faster method chose the right class under the declared objective.

A more ambitious direction is to combine inexpensive certified bounds with exact compiled inference. Suppose a fast method produces a lower bound L_i and upper bound U_i for the score Z_i of each class:

$$
L_i\le Z_i\le U_i.
$$

If one class satisfies

$$
L_{i^\star}>\max_{j\ne i^\star} U_j,
$$

it is the unique winner, regardless of the precise value of any score. Every class whose upper bound is strictly less than a known competitor's lower bound can be eliminated. Equality requires the declared tie policy rather than a claim of unique optimality.

For a small illustrative example, suppose class A has a score interval [0.08, 0.09], class B [0.03, 0.07], and class C [0.01, 0.04]. No exact score is needed to establish that A wins. If B instead had interval [0.07, 0.10], the comparison between A and B would remain undecided. Refine those intervals or evaluate the two relevant scores exactly, rather than spending effort on C.

| Step | Decision |
| --- | --- |
| Receive syndrome | Construct inexpensive, mathematically valid score bounds. |
| Compare intervals | Discard provably dominated logical classes. |
| Winner certified? | Accept the uniquely certified winner; otherwise escalate only unresolved comparisons. |
| Exact inference | Resolve ambiguities with the existing exact score representation. |
| Correction | Apply the fixed representative and tie semantics. |

This is a proposal for complementary use of existing mathematical techniques, not an implemented or established C90 decoder result. It requires certified bounds under the same noise model, verified decision and tie semantics, and evidence that the cost of bounding and escalation is lower than full exact inference. Measuring the fraction of decisions that can be certified cheaply would be an essential part of a future experiment.

The current frozen campaign supplies the reference outcomes for such a study. It must not be changed into that study midway through execution.

## 9. From decoding existing codes to discovering better ones

The deeper opportunity is not necessarily a better decoder for one known code. It is the possibility of making decodability a first-class mathematical property of the codes we choose to construct.

A bivariate-bicycle code has a particularly compact algebraic description. For C90 the source parameters are a 15 by 3 periodic lattice and the two binary polynomials

$$
A=x^9+y+y^2,\qquad B=1+x^2+x^7.
$$

In the standard construction, commuting cyclic shifts represent x and y. The check matrices take the CSS form H_X = [A | B] and H_Z = [B^T | A^T]. Because A and B commute, H_X H_Z^T = AB+BA = 0 over the binary field. This enforces the essential commutation constraint. It does not by itself ensure good distance or efficient decoding. The source supplies the code; the protected reconstruction gives its rank and structural evidence.

The compact algebraic description suggests a bounded design space. But it would be a mistake to choose a new polynomial pair simply because it has a favorable graph width. Distance, rate, check weights, connectivity and behavior under a physically relevant noise model remain essential constraints. A code with poor error protection is not rescued by having an easy decoder.

The gated QLDPC-FORGE research direction would instead investigate a multi-objective design problem:

| Property | Why it matters |
| --- | --- |
| Encoding rate and distance | Preserve information with adequate protection and overhead. |
| Check weight and physical connectivity | Make syndrome extraction feasible. |
| Inference width under declared basis/order policies | Control intermediate combinatorial burden. |
| Reusable expression structure and acquisition cost | Control compilation, storage and repeated inference. |
| Certified decision cost and error behavior | Establish practical decoding value under an explicit noise model. |

The key idea is to co-design the code and its inference representation, testing whether useful quantum codes can be made easier to decode by construction. The design procedure must retain unfavorable candidates and compare equal-cost search budgets and conventional code-design baselines. It should not treat a heuristic width or a small expression graph as a substitute for exact distance checks and decoder performance.

This is a research hypothesis. Forge remains separately gated. No autonomous code search, new code, or demonstrated search advantage is claimed here.

## 10. The evidence ledger and the next scientific decisions

| Potential advantage | What the evidence currently supports |
| --- | --- |
| Algebraic removal of redundant coordinates | Exact finite reduction; controlled C72 graph result. |
| Shared symbolic compilation | Exact complete C18 semantic replay and a 10% reduction in the declared abstract event count. |
| Larger-instance semantic preservation | C72 finite oracle agreement and C90 frozen 921-comparison pre-result qualification. |
| General computational superiority | Not established; requires matched end-to-end cost and memory measurements. |
| C90 decoder quality | Pending full execution and independent scoring. |
| Practical real-time decoding | Not established; requires a distinct physical/noise/latency study. |
| Superior autonomous code discovery | Untested; future gated research. |
| Scientific priority | Not certified; renewed prior-art and implementation comparison needed. |

Our research spine is the progression from exact finite code reconstruction, through quotient semantics, local factorization and independent-basis elimination, to selector-parametric compilation, larger-instance qualification, and finally independently scored matched C90 inference. Certified selective inference and code/decoder co-design are possible successor investigations, not conclusions inherited automatically from the current experiment.

The immediate obligations are concrete: admit the complete 266,496-cell frozen campaign, establish all decisions under the declared semantics before quality exposure, and independently compare them with the conventional rows. Then assess both scientific quality and the cost of acquiring and using the compiled structure. Separately authorized comparison experiments would be needed to establish a practical advantage over other exact and approximate methods. Independent review and a refreshed literature audit remain publication obligations.

Our current result does not justify the statement that we have a superior decoder. It justifies a more interesting and more precise question: **can the algebraic structure that makes exact inference possible be acquired, represented, and reused cheaply enough to improve the way quantum error-correcting codes are decoded and ultimately designed?**

The finite C18 and C72 results give that question a mathematical and experimental foundation. C90 is a serious test of its limits.

---

### Further reading and evidence

- [QTR scientific programme and protected result boundaries](../README.md)
- [C18 shared selector compilation: experiment and exact abstract-operation ledger](../work-packages/QTR-TCM-QDEC-004.md)
- [C72 source-bound feasibility](../work-packages/QTR-QLDPC-SCALE-001A.md) and [finite ladder](../work-packages/QTR-QLDPC-SCALE-001B.md)
- [C72 common graph audit](QTR-C72-COMMON-GRAPH-AUDIT-001.md)
- [Selector-parametric compilation theorem draft](QTR-THEOREM-SELECTOR-PARAMETRIC-COMPILATION-001.md)
- [Paper A method manuscript](manuscripts/COMPILED-EXACT-DEGENERATE-INFERENCE-DRAFT.md)
- [C90 resource-bound requalification](../work-packages/QTR-C90-EXACT-REQUAL-001.md)
- [C90 conditional publication specification](QTR-PUBLICATION-SPEC-002-C90-EXACT-INFERENCE.md)
- [C90 exact storage refinement](../docs/QTR_C90_COMPACT_EVALUATOR_EQUIVALENCE_CANDIDATE.md)
- [Novelty and utility audit](QTR-NOVELTY-UTILITY-AUDIT-001.md) and [open research comparison](QTR-PAPER-A-OPEN-RESEARCH-COMPARISON-001.md)

This exposition is documentary. It makes no change to scientific evidence, execution authority, experiment definitions, promotion state or certification. Its scientific source snapshot is protected revision [1adf80e](https://github.com/grandchallenge/QUANTUM-TECHNOLOGIES/tree/1adf80e0b52e53474ddf3b113dfc0fea9d6ce5d8). All illustrative examples are explicitly hypothetical; no unfinished C90 quality outputs were consulted.
