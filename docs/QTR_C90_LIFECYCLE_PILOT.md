# QTR C90 cooperative lifecycle pilot — #581

**Disposition: implementation candidate; not activated or fully WLC-qualified.**
Normative target: GCL-WLC-001 candidate protected source
grandchallenge/gcl-standards@910f5b7295f104816e11b8ce145ad9c8284b4894.
Normative admission, exact adoption and actual deployment remain distinct.

The local fence uses the existing continuous workspace, atomic file + directory
fsync, and a short flock separate from existing worker locks. It records the
maintenance generation, accepted execution scope and last settled scope. It is
not a second work queue. The existing frozen batch and protected admission
receipts remain authoritative. No decoder/input/budget/attempt limit changes.

The evaluator fences each group before submission and the final class
completion. Accepted workers settle under existing guards; the workspace is
flushed before settlement. Drain may wait on an already accepted worker;
a resource-bound wait or incomplete checkpoint is a blocker, not success.
The admission controller closes acquisition before writing new intent and
preserves an ambiguous publication token; it reconciles already known PRs.
The source-level DRAINED event is not a quiescence receipt.

Candidate operator interface (only after exact deployment qualification):
- scripts/qtr_c90_lifecycle.py --root EXISTING_CONTINUOUS_ROOT
  --service evaluator|admission status
- same command with drain --generation N (one new monotonic generation).
- existing controller command with --resume-generation N, under its
  existing exclusive locks. Resume verifies the last settled and any
  unresolved accepted scope with existing batch or protected readback
  verifiers before reopening. It refuses missing evidence; it does not
  automatically hand back incomplete/ambiguous operations.

Do not use the candidate to control legacy live processes: they do not
recognize the new fence. Do not merge this source while the old evaluator
is running: its protected execution closure check would invalidate the
live source. The admission controller also pins the legacy evaluator
deployment. A successor activation must bind an exact protected runner
revision and update existing admission allowlists, preserving every
historical receipt and all frozen scientific claims. No self-referential
commit pin, wildcard pin or weakening of closure checks.

Remaining qualification:
1. Complete independent current accepted-work/effect/worker/lock/lease census
   (not merely the last-scope fence); reconcile interrupted incomplete
   attempts without resetting budgets. Provide generation-bound WLC receipts
   only after external readback. Same-generation resume refusal is safe but
   does not yet establish the full idempotent operator recovery contract.
2. Qualify a non-destructive legacy handoff, then merge with fresh exact base
   and checks and admit/pin the successor runner. Existing PAUSE is not proof
   of shutdown; it may strand workers in resource_wait. Do not use a signal
   or protected source drift to force a successful drain.
3. Activate the exact pair of controllers under their existing singleton
   locks; test real drain/stop/resume and demonstrate no lost or duplicate
   effects. Integrate with CONTROL #129 and qualify controlled CHAD restart.
4. Record exact normative admission and runtime adoption; do not close #581
   until acceptance evidence passes.

Evidence: source-level tests include actual child-process interruption,
25 acceptance/drain races, stale generation and mismatched tokens, real
controller paths with mocked external dependencies, and refusal of corrupt
or missing checkpoints. Read-only check of class SP-211 on CHAD verified
22/22 batches, 347 selectors, and matched completion digest
d05d55d1390db959d8293b7b2136e64061e812b7feba47acf7bfa4e25018cab7.
This does not constitute live lifecycle qualification. CHAD capture
ea964e1a39c54a62bc141c725fbb7eb6 is local OS evidence, not independent attestation.
