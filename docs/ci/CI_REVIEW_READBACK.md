# Offline CI metadata review

Use [the reader](../../tools/review_ci_contexts.py) to compare required check
contexts with local GitHub REST snapshots for one exact commit and one event.
The reader uses Python 3 and its standard library. It opens the supplied local
JSON file and prints a metadata-only JSON result. GitHub CI and independent
manual review remain authoritative. Run the reader separately for
`pull_request` and `push`, even when both use the same SHA.
[Implementation scope](https://github.com/anothel/AnoCrypto-C/issues/17#issuecomment-7465600590)

## Prepare a snapshot

Use an existing authorized read-only capture method, then run the reader
offline. Capture the active repository ruleset that explicitly covers only
`refs/heads/main`, workflow runs for the head across all events, commit
check runs with `filter=all`, and attempt 1 jobs for each selected run. Record
the exact request URL alongside each native response body. Follow pagination
through the last page and use the same page size throughout each listing.
Use canonical GitHub repository casing. Keep snapshots outside the worktree.

| Snapshot key | GitHub REST path under `https://api.github.com/repos/OWNER/REPO` |
| --- | --- |
| `ruleset` | `/rulesets/RULESET_ID` |
| `run_pages` | `/actions/runs?head_sha=HEAD&page=N&per_page=P` |
| `check_run_pages` | `/commits/HEAD/check-runs?filter=all&page=N&per_page=P` |
| `job_pages`, keyed by the decimal run ID as a string | `/actions/runs/RUN_ID/attempts/1/jobs?page=N&per_page=P` |

The bundle has one object with these four keys. The ruleset value is the
native response object. The two listing values are arrays of page objects.
Each value in `job_pages` is also an array of page objects. For example, a
workflow run page has this shape (an empty listing is shown).

```json
{
  "url": "https://api.github.com/repos/anothel/AnoCrypto-C/actions/runs?head_sha=a687e73099e136d2ada0244a973d3509a25df6f6&page=1&per_page=5",
  "body": {"total_count": 0, "workflow_runs": []}
}
```

Keep each response's original `total_count` and page boundaries. Job pages
carry `jobs` and check-run pages carry `check_runs`. Supply explicit `page`
and `per_page` parameters even for a single page. The reader compares
endpoint and query scope, reconciles consistent totals and expected row counts,
requires contiguous unique page numbers, and checks identifiers for duplicates.
It rejects workflow-run searches at GitHub's 1,000-result filtered-search
limit. Collect a fresh snapshot if counts or identities change between pages.
The request URLs and native fields provide consistency evidence from the
supplied snapshot. The capture method is responsible for source authenticity,
freshness, and completeness within the API's visible results.
[GitHub workflow runs](https://docs.github.com/en/rest/actions/workflow-runs#list-workflow-runs-for-a-repository)
[GitHub workflow jobs](https://docs.github.com/en/rest/actions/workflow-jobs#list-jobs-for-a-workflow-run-attempt)
[GitHub check runs](https://docs.github.com/en/rest/checks/runs#list-check-runs-for-a-git-reference)

Only retain metadata needed for the join. Native job steps, check output,
annotations, artifacts, messages, credentials, headers with secrets, and logs
are unnecessary. The reader does not echo response text, context names, file
paths, or URLs. The native metadata used is:

- The ruleset's ID, source, target, enforcement, ref conditions, self URL,
  and explicitly app-bound required context names.
- The workflow run's repository ID, full name and URL, run and workflow IDs
  and URLs, suite ID and URL, head SHA, event, attempt, status, and conclusion.
- The attempt job's run ID and API URL, attempt, head SHA, job ID and URLs,
  check-run URL, name, status, and conclusion.
- The check run's ID and API URL, head SHA, suite and app IDs, job details
  and HTML URLs, name, status, and conclusion.

The reader verifies that every selected job points to the check run through
its native `check_run_url` and that the check run points back to the same
job and run through its native details URL. It compares both records'
exact context names and checks the suite, app, and head. The event comes
from the workflow run and the attempt comes from the workflow run and job.
A foreign check row can be excluded after its head, run, suite, and URLs
bind to a workflow run outside the selected IDs. Every selected job and
check must join one-to-one, and each required context must be attributed
once across the selected workflows.

## Run the reader

Use the exact IDs from your captured records and the app bound to the active
ruleset. Repeat `--run` for each workflow selected for the same event. The
following commands refer to the historical PR #70 head used for fixture
verification. They expect the corresponding local snapshot at `readback.json`.

```bash
python3 tools/review_ci_contexts.py --snapshot readback.json \
  --repository anothel/AnoCrypto-C --repository-id 1292280788 \
  --ruleset-id 27592801 --app-id 15368 \
  --head a687e73099e136d2ada0244a973d3509a25df6f6 --event pull_request \
  --run 47571371196:1 --run 47571371132:1

python3 tools/review_ci_contexts.py --snapshot readback.json \
  --repository anothel/AnoCrypto-C --repository-id 1292280788 \
  --ruleset-id 27592801 --app-id 15368 \
  --head a687e73099e136d2ada0244a973d3509a25df6f6 --event push \
  --run 47571338407:1 --run 47571338391:1
```

`METADATA_MATCH` exits 0 and reports the selected event and head,
required and matched context counts, the ignored check count, and per-run
counts sorted by run ID. `NOT_VERIFIED` exits 1 and reports a diagnostic
code for a metadata, input, or scope discrepancy. Check the original
snapshot when investigating a diagnostic. The reader requires completed
success in the joined records, including the selected workflow runs.
Unexpected contexts and missing, duplicate, conflicting, cancelled, skipped,
queued, noncompleted, or unknown records block a metadata match.

This initial reader supports first attempts with complete provenance for
GitHub Actions checks under the selected repository ruleset. A selected
retry or mixed attempt lineage returns `NOT_VERIFIED`. Check suites from
other systems without a corresponding Actions run in the snapshot also
return `NOT_VERIFIED`. Review additional rulesets, repository state, Git
trees, required local evidence, approval, and merge and release decisions
through the existing review process. `EXTERNAL_RELEASE_NOT_AUTHORIZED`.

## Verification performed

The implementation was exercised with 54 CLI invocations using a scratch
runner kept outside the tracked files. Two invocations used minimized
historical native records and the commands above. The PR selection matched
21 + 4 contexts, and the push selection independently matched 21 + 4
contexts. Each invocation excluded 25 checks bound to the other event.
The source fixture contained four workflow runs and ten check-run pages.
[Historical native schema review](https://github.com/anothel/AnoCrypto-C/issues/17#issuecomment-7445823381)

The 12 proposal controls and 40 additional synthetic controls produced the
expected exit code and result. The additional controls included a 25-context
push alongside a PR with a missing context, omitted pages in each listing,
malformed JSON, duplicate keys and pagination, wrong repository and native
suite/job/run links, stale and ambiguous retries, and stable output after
permuting pages and selections. These outcomes cover the reader's metadata
behavior. Candidate hosted jobs and their manual review are separate from
the historical and synthetic fixture results.
[Proposed controls](https://github.com/anothel/AnoCrypto-C/issues/17#issuecomment-7445676517)
