# Current / Active / Next

## Operational status — 2026-12-12 KST

### Current repositories and execution queue

- **Core main** is `dd633e79ead52ef066c07bee8ea375e95945b8fa`. General
  push CI attempt 2 and the separate hosted SDK smoke run recorded `PASS`
  for 21/21 and 4/4 jobs, respectively. General CI attempt 1 failed, with
  16 successes, 2 cancelled jobs, and 2 skipped jobs.
  [Core main commit](https://github.com/anothel/AnoCrypto-C/commit/dd633e79ead52ef066c07bee8ea375e95945b8fa) ·
  [General CI](https://github.com/anothel/AnoCrypto-C/actions/runs/48160646939) ·
  [Hosted SDK smoke](https://github.com/anothel/AnoCrypto-C/actions/runs/48160646807) ·
  [Attempt 1 record](https://github.com/anothel/AnoCrypto-C/pull/84#issuecomment-7625457104) ·
  [Attempt 2 disposition](https://github.com/anothel/AnoCrypto-C/pull/84#issuecomment-7633813357)
- **Lab main** is `2403aed1893a783b5f0ba6bb81969f64a9581adc` in the private,
  active AnoCrypto-Lab repository. PR #1 merged the administrative bootstrap
  and received scoped technical `ACCEPT`. Contemporaneous merge approval and
  applicable human-review evidence remain `NOT_VERIFIED` in ACC-5.
  [Lab main commit](https://github.com/anothel/AnoCrypto-Lab/commit/2403aed1893a783b5f0ba6bb81969f64a9581adc) ·
  [Lab PR #1 technical disposition](https://github.com/anothel/AnoCrypto-Lab/pull/1#issuecomment-7298306731)
- **GitHub at the pre-delivery check:** Core had three open issues
  ([#30](https://github.com/anothel/AnoCrypto-C/issues/30),
  [#53](https://github.com/anothel/AnoCrypto-C/issues/53), and
  [#85](https://github.com/anothel/AnoCrypto-C/issues/85)) and zero open PRs.
  Lab had zero open issues and zero open PRs. The earlier Core count of two
  precedes the creation of #85. [Master queue checkpoint](https://anothel.atlassian.net/browse/ACC-1?focusedCommentId=15752)
- **Jira ACC at the same checkpoint:** 29 issues outside Done, with 12
  In Progress and 17 To Do. The Master distinguishes executable,
  review-pending, owner-decision, blocked, and merged implementation with
  governance evidence outstanding. ACC-64 is the sole executable Codex
  packet. ACC-29 awaits review and owner evidence. ACC-11/12 and ACC-49
  have open prerequisites. ACC-36/37/38/41/42/43/45 remain In Progress
  for governance evidence after their implementation PRs merged.
  [Master assignments and backlog classification](https://anothel.atlassian.net/browse/ACC-1?focusedCommentId=15754) ·
  [Merged work and remaining evidence](https://anothel.atlassian.net/browse/ACC-5?focusedCommentId=15479)

### SDK admission and PQC

- **BDS-43 R3:** The Master recorded technical `ACCEPT` for fixed SDK
  source `ee4ba1349a2b01e19d8847acdccf5ccd251796f0` and tree
  `0f6b7f3f29c64a95b04ff4d7d720d2e63f6f40cd`. The scope covers the
  existing QN01–05 evidence, QN05's bounded pre-launch loader guard, QN06's
  exact restore and retained C99 smoke `PASS`, and QN07's ELF and
  disassembly evidence. Formal Core admission remains `HOLD`. QN06 actual
  owner observation and independent participation are `NOT_VERIFIED` by
  04. QN07 direct exact-artifact review, reviewer eligibility and independence,
  and the reviewer's reasoned verdict are `NOT_VERIFIED` by 02. Obtain the
  missing personal facts once, then have 04 and 02 assess their respective
  gates before the Master revisits admission. Reuse the completed technical
  checks. [ACC-29 Master decision](https://anothel.atlassian.net/browse/ACC-29?focusedCommentId=15714) ·
  [Core #30 Master decision](https://github.com/anothel/AnoCrypto-C/issues/30#issuecomment-7640085508)
- **ASK and PKI:** Exact downstream product acceptance and protected
  workflow execution remain `NOT_RUN` for both products. The next
  dependencies are formal Core admission, exact private receipt of the
  admitted SDK, and each product Master's separate execution decision.
  ASK Enterprise #5 remains open.
  [ASK ACC-11](https://anothel.atlassian.net/browse/ACC-11?focusedCommentId=15750) ·
  [PKI ACC-12](https://anothel.atlassian.net/browse/ACC-12?focusedCommentId=15751) ·
  [ASK Enterprise #5](https://github.com/anothel/AnoSecureKit-Enterprise/issues/5)
- **PQC G2a:** Preparation only. R5 independent custody is `BLOCKED`.
  R6 independent trust is `BLOCKED` pending an approved authenticated
  reference route. R7 qualified reviewer is `NOT_APPOINTED`. R8
  implementation approval is `NOT_GRANTED`. G2b–G5 remain `HOLD`.
  Source intake and implementation require separate approval once the
  applicable prerequisites are met.
  [ACC-49 R6 disposition](https://anothel.atlassian.net/browse/ACC-49?focusedCommentId=15621) ·
  [Core #53 technical record](https://github.com/anothel/AnoCrypto-C/issues/53#issuecomment-7634052269)

### Governance and authorized work

- **v3.2** became operational by owner direction on
  `2026-11-22T14:24:15Z` (23:24:15 KST), with activation recorded against
  merge `2052c5f22a631f2a9f2f9f976c3cc55802d228ba`. Jira ACC governs the
  live execution queue. Closed GitHub #15 is the historical index. The
  original GitHub issues and PRs continue to hold exact-SHA technical evidence.
  [Activation record](https://github.com/anothel/AnoCrypto-C/issues/13#issuecomment-7080518599) ·
  [GitHub #15 historical index](https://github.com/anothel/AnoCrypto-C/issues/15#issuecomment-7346855671)
- **ACC-5** tracks historical governance residuals after the administrative
  closure of #13, including the v3.2 enactment exception, missing applicable
  independent human-review or pre-merge approval evidence, and later
  exact-head deltas. Historical `NOT_VERIFIED` and `NOT_RUN` findings,
  distinct cases such as Lab PR #1 and Core PR #84, and the 21 recorded
  dispositions remain traceable. M0 exit has yet to be accepted.
  [ACC-5 transfer and residual register](https://anothel.atlassian.net/browse/ACC-5?focusedCommentId=14617) ·
  [PR #84 governance checkpoint](https://anothel.atlassian.net/browse/ACC-5?focusedCommentId=14795)
- **Codex delivery:** ACC-64 / Core #85 authorizes only this document at the
  fixed Core main above, through Draft PR review. Admission, product
  integration, and PQC implementation remain subject to their gates and
  separate decisions. [ACC-64](https://anothel.atlassian.net/browse/ACC-64) ·
  [Core #85 authorization](https://github.com/anothel/AnoCrypto-C/issues/85#issuecomment-7646152921)

`EXTERNAL_RELEASE_NOT_AUTHORIZED`

---

> The 2026-11-22 Strategy A sections below and the older checkpoints are
> historical snapshots. Their status labels reflect the dates shown.

## Strategy A current status — Q9–Q11, 2026-11-22 KST

The owner selected the Q9 SDK built from Core
`56fb11bc9049780d948308a5225cbbbf6c467a6f` for internal consumer evaluation.
The same-host reproduction produced byte-identical library and archive
artifacts, and the local Core suite passed 102/102. The roadmap base is
Core `main@5d4e51e5f51a727a6173464ab28519ed3d3685dc`.
[Q9 decision](https://github.com/anothel/AnoCrypto-C/issues/30#issuecomment-7071703798)

- Q10 AnoSecureKit Enterprise `954c267e99a4e6c4d1d1db021f0c86e063bcc9fc`:
  9/9 native Release tests (`REUSED_EVIDENCE`).
  [Q10 decision](https://github.com/anothel/AnoSecureKit-Enterprise/issues/5#issuecomment-7071860817)
- Q11 AnoPKI Enterprise `360f92324f7affe0c691099801e61bee13c26047`:
  17/17 selected Release tests and 8/8 R3 linkage-checker tests
  (`REUSED_EVIDENCE`). Q8 completed local verification of R1–R4.
  [Q11 decision](https://github.com/anothel/AnoPKI-Enterprise/issues/8#issuecomment-7071861202) ·
  [Q8 decision](https://github.com/anothel/AnoPKI-Enterprise/issues/8#issuecomment-7070284329)

Both consumer packets recorded `PASS` for the fresh SDK handoff, hash
verification, and loader resolution on retained binaries. Fresh workload
reruns and protected workflow execution were `NOT_RUN`. Final consumer
acceptance and qualified independent human security review remain pending.
Product SDK pins remain unchanged. [Latest queue](https://github.com/anothel/AnoCrypto-C/issues/15#issuecomment-7071865461)

Q3 remains blocked on original runner-attestation evidence. Q12 requires
explicit owner scope approval and a designated qualified independent human
reviewer. [Q3 issue](https://github.com/anothel/AnoSecureKit-Enterprise/issues/6) ·
[Q12 proposal](https://github.com/anothel/AnoCrypto-C/issues/17#issuecomment-7071863873)

`EXTERNAL_RELEASE_NOT_AUTHORIZED`. The earlier dated checkpoints and Phase 1
closeout below are historical records.

## Strategy A checkpoint — 2026-11-22 KST

Strategy A covers internal installed-SDK stabilization for AnoSecureKit
Enterprise and AnoPKI Enterprise. Core `main@76d4af2e32b8bf9d7a624205f93607a24814843d`
includes the Policy v3 documentation. The Master authorizes bounded ordinary
packets by recording `READY_FOR_IMPLEMENTATION — OWNER_STANDING_POLICY_V3`
on an existing issue. An explicit owner decision can also authorize a packet.
Review and merge remain separate decisions. [Owner-adopted Policy v3 #13](https://github.com/anothel/AnoCrypto-C/issues/13#issuecomment-7069225969) ·
[Current queue #15](https://github.com/anothel/AnoCrypto-C/issues/15)

The installed SDK used in the Linux x86_64 GCC Release preflights came from
`56fb11bc9049780d948308a5225cbbbf6c467a6f`. Its local core suite passed 102/102.
Official SDK artifact selection and downstream acceptance remain pending.
[Artifact tracking #30](https://github.com/anothel/AnoCrypto-C/issues/30) ·
[Exact build and SDK digests](https://github.com/anothel/AnoCrypto-C/issues/15#issuecomment-7062859177)

- AnoSecureKit `954c267e99a4e6c4d1d1db021f0c86e063bcc9fc` passed 9/9 local
  tests with the exploratory SDK identity. [Preflight #5](https://github.com/anothel/AnoSecureKit-Enterprise/issues/5#issuecomment-7064471731)
- AnoPKI's initial `0f3c1e82869a8ee2083559f9c6f7ae322f869a46` run passed
  13/15. The R1+R2 candidate `aebc5ad59250840d74d93ea5ae7195801188f04f`
  passed 15/15 local tests and 27/27 hosted CI jobs. It merged as
  `d2d488696f898ff092ab23fd264941ec8ca6158a`, whose hosted CI passed 27/27.
  Selected-profile local Release evidence is from the candidate. R3/R4 and
  protected workflow qualification remain pending. [Initial preflight #8](https://github.com/anothel/AnoPKI-Enterprise/issues/8#issuecomment-7064479283) ·
  [Candidate verification](https://github.com/anothel/AnoPKI-Enterprise/issues/8#issuecomment-7069333325) ·
  [Merge CI](https://github.com/anothel/AnoPKI-Enterprise/actions/runs/44950830031)

The premerge review and separate approval records for PKI PR #9 and Core PR #31
still require clarification. [PKI postmerge record](https://github.com/anothel/AnoPKI-Enterprise/issues/8#issuecomment-7069407145) ·
[Core postmerge record](https://github.com/anothel/AnoCrypto-C/issues/13#issuecomment-7069407526)

`EXTERNAL_RELEASE_NOT_AUTHORIZED`. The preceding checkpoints are current as of
the date shown. The original Phase 1 record and 2026-11-21 overlay follow.

---

Status: `ENGINEERING_PHASE_1_COMPLETE`

## Post-Phase-1 portfolio overlay — 2026-11-21 (information only)

**Current strategic direction:** The product owner selected **A — internal
installed-SDK consumer stabilization for AnoSecureKit Enterprise and AnoPKI
Enterprise**. The limited Linux x86_64 / GCC / Release / shared-SDK core
validation profile was separately approved and locally executed. The strategy
decision does **not** select a complete downstream integration baseline, close
G0/A5, or authorize broad implementation, pinned-SDK migration, qualified
human-review bypass, KCMVP, customer distribution, or external release.

**Latest observed engineering repository SHA for this note:**
`main@99e3ff22a0d35201e96bf4efdd3a1eab91d2000f`.
The bounded DRBG installed-consumer fix [PR #27](https://github.com/anothel/AnoCrypto-C/pull/27)
was merged as `ccfc0383d993dba8a9bdb676d66a2f662315879a`;
the historical prompt cleanup [PR #28](https://github.com/anothel/AnoCrypto-C/pull/28)
was merged as `99e3ff22a0d35201e96bf4efdd3a1eab91d2000f`.
Both have successful exact-SHA CI/installed smoke evidence, but **their
respective pre-merge independent-review / owner-review records require
clarification**. A merged PR or green CI is not a security approval.

**Planning and review authority:** [GitHub Master work index #15](https://github.com/anothel/AnoCrypto-C/issues/15),
[Jira ACC-4](https://anothel.atlassian.net/browse/ACC-4) (portfolio scope),
[Jira ACC-9](https://anothel.atlassian.net/browse/ACC-9) (downstream evidence),
[Jira ACC-5](https://anothel.atlassian.net/browse/ACC-5) (human-review gates).
For exact issues, see [#11](https://github.com/anothel/AnoCrypto-C/issues/11)
(lifecycle), [#13](https://github.com/anothel/AnoCrypto-C/issues/13)
(reviewer policy), [#16](https://github.com/anothel/AnoCrypto-C/issues/16) /
[#18](https://github.com/anothel/AnoCrypto-C/issues/18) (alias verification),
and [#24](https://github.com/anothel/AnoCrypto-C/issues/24) (DRBG fix / post-merge
review follow-up). Individual changes and downstream pins still need their own
recorded authorization and exact-SHA review.

**Reading rule:** The `CURRENT`, `ACTIVE`, `NEXT`, and `CLOSED DECISION`
sections **below** are the preserved **Phase 1 closeout snapshot**. In
particular, the original `NEXT PRODUCT DECISION: UNDECIDED` and
`FUTURE_WORK_NOT_SELECTED` tokens describe the historical closeout point,
**not today's strategic portfolio choice**. `ACTIVE NONE` does not retroactively
erase the two merged PRs or authorize any new implementation work. Historic
P3-10 source/archive identity, candidate validation OE, hosted review, signing,
and KCMVP statuses must not be silently replaced by today's internal core pilot.

**External release:** `EXTERNAL_RELEASE_NOT_AUTHORIZED`.


## Retained historical policy token

`P3-02 minimal HKDF-SHA-256 API` is a completed historical token, not current
work.

## CURRENT

- AnoCrypto-C runtime baseline: `0.1.0-p3-10-restricted-sha1-ocsp-certid`;
- canonical source commit: `98f544a574f70b387c300f171243b4e87174937a`;
- public headers: 18;
- exported symbols: 85;
- ABI lines: `ANOCRYPTO_C_0` through `ANOCRYPTO_C_7`;
- P1-29 retained compatibility baseline: preserved;
- AnoSecureKit Enterprise parity/no-fallback checkpoint: complete;
- AnoPKI Enterprise P3-11 parity/no-fallback checkpoint: complete;
- AnoPKI Enterprise P3-12 Phase 1 closeout: complete.

## ACTIVE

`NONE`

No implementation, release, hosted, signing, KCMVP, or commercialization task
is authorized by the Phase 1 closeout.

## NEXT

`FUTURE_WORK_NOT_SELECTED`

A future phase may start only after an explicit product decision identifies a
new objective, exact source baselines, scope, owner, and authorization.

## CLOSED DECISION

```text
P3-11: COMPLETE
P3-12: COMPLETE
PHASE 1: CLOSED
CUSTOMER RELEASE: BLOCKED
NEXT PRODUCT DECISION: UNDECIDED
```

## DEFERRED / BLOCKED

- commercialization: `UNDECIDED`;
- customer/external release: `BLOCKED` / `NOT_AUTHORIZED`;
- hosted qualification/review: `NOT_RUN` / `UNREVIEWED`;
- repository and production signing: `UNSIGNED` / `BLOCKED`;
- KCMVP: `DEFERRED` / `NOT_VALIDATED`;
- production HSM/KMS/PKCS#11: not implemented or qualified;
- race-clean claim: prohibited because the final local authorization run did
  not execute the Go `-race` phase.
