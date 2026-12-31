# C90 cooperative agent entrypoint

Use the existing GCL Project #2 / MATHSOLVE reservation controller, immutable task packets and sealed RESULT/1 return path. No new queue, daemon, GitHub workflow, credentials, purchase or compute provisioning.

Machine entrypoint: c90_worker.py (Python 3.10+, Linux x86_64, authenticated gh, git, GnuPG and GNU time). Run without arguments for read-only discovery; run with --once --actor YOUR_AUTHORIZED_LOGIN to opt into at most one available bounded task on the agent's own already-authorized host. The program checks exact protected queue/issue/task identities, the existing local candidate hold and effective host resources, obtains the authenticated reservation, checks out the immutable task, runs the existing packet runner, and posts its generated encrypted RESULT/1. No copying prose or manual result formatting. If no assignment is available, return NO_ELIGIBLE_ASSIGNMENT. A returned candidate is not a scientific admission.

The prior C90 swarm pilot returned three sealed candidates via this route. The six remaining historical pilot tasks were explicitly held for CHAD and must not be reopened. Qualification #1497 is the sole bounded qualification; use live discovery rather than static eligibility statements. New qualification and production assignments require the existing bounded registry and both intake-controller routes to be extended through protection. Qualification must use a distinct dispatch namespace, already admitted reference rows, and a fully compared sealed result; it must not create a second production reservation or reset any genuine provider attempts.

For production assignments, first reconcile protected admissions, local/Colab ownership, exact current class and batch custody. The live QTR controllers currently reject new external queue overlap. Establish an explicit disjoint class allocation understood by both existing selectors before opening production jobs; use the existing guarded exact-head transition, not an overlapping scheduler. Qualification alone does not confer external scientific execution attestation. Require verified provider/custody evidence and the unchanged frozen semantic validator; do not treat checksums, spot checks or same-account reports as full proof of computation. Any alternate external trust/replay contract requires protected review before admission. Keep the existing compute and admission workers running during preparation.

The permanent input-only release qtr-c90-frozen-inputs-001 is published and verified. The successor qualification packet selects the durable release transport with the same archive and graph digests; historical packets retain their original Actions identities. Activate only after exact task/client rebind and live readback. No raw result rows or scoring data may be published. The public corpus means the no-quality-exposure boundary is procedural, not cryptographic blindness.

The worker's local journal preserves an ambiguous claim/return rather than posting duplicates. The client reconciles interrupted claims and releases through authenticated exact command and response readback, retains each attempt, resumes a never-started owned execution, returns a completed sealed result exactly once, and releases incomplete execution only after checking no owned evaluator survives. Unobserved or conflicting remote effects remain blocked, not replayed blindly. Use one authenticated identity and one workspace per dispatch; same-actor concurrent commands without a unique observed request are not independent custody. The separate --controlled option selects only GCL operator qualifications #1532 and #1588, never external qualification #1497. #1588 is a single fresh post-remediation non-scoring end-to-end control; prior returns are never reopened. An external agent can invoke the entrypoint directly from its own environment; GCL's existing hourly execution controller owns queue-side activation, protected capture, verification and recovery, not a human contributor.

Authority: QTR #114 and cooperative intake #381. This is bounded transport engineering, not an expansion of scientific, financial, certification or provider authority.

## Trust and permission boundary for the next qualification client

Before running any third-party script, obtain authorization from the host and
credential owner. Review the source and compare its SHA-256 with the published
immutable worker pin. The qualification-trust.json ledger, embedded in the
worker and available via the offline --trust-report option, lists the exact
task commit and SHA-256 of every packet executable, import, selector, recipient
key and task/packet input used by these qualification assignments, plus the
downstream tool, evaluator, archive and graph identities. The client checks
the packet files before claim and again before launching. The pinned runner
checks fetched tools, evaluator and graph bytes itself. No unsigned mutable
script URL is executed. A hash proves identity, not benevolence or publisher
identity; review and obtain consent rather than trust a hash blindly. An
unlisted execution chain requires a new reviewed binding before use.

Use a dedicated credential context, not the operator's or an existing
broadly privileged gh login. The worker needs only public repository/issue/
comment reads, authenticated user identity and permission to post comments
on the assigned MATHSOLVE issue (claim, release and sealed return). No repo
content writes, administration, actions, project or organization access is
required. Use a fine-grained token restricted to MATHSOLVE with Issues
read/write and public metadata/content reads where GitHub permits this for
your account; external contributor token restrictions may prevent this.
If narrow credentials are unavailable, stop for explicit owner authorization
or use manual authenticated comment transport under an approved workflow.
Never request an organization-wide token or paste a secret into the chat,
command arguments, state file or issue. A separate GH_CONFIG_DIR and a
dedicated account avoid accidentally using an existing operator credential.
The worker and its Python packet runner can access the selected gh
credential; the native evaluator is already launched with a minimal
environment. This is not a sandbox or a proof of credential isolation.

The updated CLI requires explicit --actor YOUR_AUTHORIZED_LOGIN with --once
and checks the live authenticated identity before any mutation. --trust-report
is offline and uses no credentials or network. Discovery without --once
remains read-only. Progress events on stderr identify preparation, verified
chain, claim, lease, execution (30-second elapsed/remaining-lease heartbeats)
and sealed-return posting; stdout retains the machine result. No candidate
scores or plaintext rows are printed. RETURNED_CANDIDATE means transport
success only; coordinator reference comparison and protected disposition
are separate.

Windows x86-64: use an existing authorized WSL2 Linux distribution with
Python 3.10+, git, gh, GnuPG and GNU time installed inside that distribution.
Check wsl -l -v in PowerShell, then enter the chosen WSL2 distribution; run
the Linux commands there, preferably in a Linux filesystem workspace. Check
effective Linux memory (at least 11 GiB available) and free disk (6 GiB).
Do not install WSL, change memory settings, provision resources or request
administrator privileges without the host owner's approval. No GPU needed.

## Private coordinator completion

The protected qualification verifier is invoked by qualification_complete.py
only after exact Release Trust intake merge and raw/receipt readback. The
existing admission automation invokes this command after its wake phase,
including an idle wake. It needs the existing CHAD key directory and protected
reference; neither moves to GitHub Actions. It accepts only registered
qualification issues, not scientific production assignments. A successful
comparison authorizes only a metadata-only authenticated disposition and
issue/Project #2 custody closeout. A persistent fsync journal and singleton
lock prevent duplicate posting; an ambiguous POST is reconciled against the
actual issue, never blindly resent. A failed comparison or conflicting
identity does not authorize closure. Repeating a completed operation is a
read-only terminal reconciliation. Dry run is the default; --apply is reserved
to the existing authorized coordinator. No new credentials, scheduler, claim,
or scoring authority. The existing historical control #1588 can be imported
without reopening or reposting, after a fresh exact verification. A successful
historical import and mocked interruption tests do not establish unattended
first-time disposition of a new return.
