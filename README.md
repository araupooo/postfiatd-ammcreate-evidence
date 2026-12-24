# Postfiatd AMMCreate evidence pack

AMMCreate transactor rules at a pinned commit: transaction
format and dual feature gate (featureAMM and
fixUniversalNumber), universal-only flags, one-owner-reserve
base fee, ltAMM ledger object, preflight asset-pair,
amount, and trading-fee bounds (fee at most 1000 = 1%),
preclaim duplicate/authorization/frozen/DefaultRipple/
reserve/funding/LP-token/clawback checks, apply pseudo-
account creation, LP-token issuance sqrt(A*B), trust-line
flagging, vote/auction-slot initialization, sandbox
commit-or-discard, and result codes.
Evidence: `evidence/2026-12-25-ammcreate/` (REPORT.md,
INDEX.md, harness/model.py, scripts/verify-upstream-pin.sh,
unedited logs, MANIFEST.sha256, clean-clone transcript
archived in repo; the clean-clone check also runs in
CI). CI: harness, upstream pin, manifest, tamper
detection, clean clone; separate tamper-abort
expected-failure workflow. `ci-evidence.md` at the
repository root archives the verification evidence for
this pack: harness result and digest, manifest and
tamper checks, and clean-clone evidence.
