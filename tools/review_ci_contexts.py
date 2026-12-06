#!/usr/bin/env python3
"""Reconcile local GitHub Actions metadata for an explicitly selected head and event."""

import argparse
import json
import re
import sys


POSITIVE = re.compile(r"[1-9][0-9]{0,18}")
HEAD = re.compile(r"[0-9a-f]{40}")
REPOSITORY = re.compile(r"[A-Za-z0-9-]+/[A-Za-z0-9_.-]+")
QUERY_PAIR = re.compile(r"[a-z_]+=[a-z0-9]+")
WAITING = {"in_progress", "requested", "waiting", "pending"}
UNSUCCESSFUL = {"action_required", "failure", "neutral", "stale", "startup_failure", "timed_out"}


class EvidenceError(ValueError):
    """An input discrepancy with a fixed, metadata-only diagnostic."""


def require(condition, reason):
    if not condition:
        raise EvidenceError(reason)


def object_value(value, reason):
    require(isinstance(value, dict), reason)
    return value


def array_value(value, reason):
    require(isinstance(value, list), reason)
    return value


def field_id(row, key, reason):
    value = row.get(key)
    require(type(value) is int and 0 < value < 10**19, reason)
    return value


def field_name(row, key, reason):
    value = row.get(key)
    require(isinstance(value, str) and value.strip(), reason)
    return value


def native_json(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "DUPLICATE_JSON_KEY")
        result[key] = value
    return result


def invalid_constant(_value):
    raise EvidenceError("INVALID_JSON")


def read_snapshot(path):
    try:
        with open(path, encoding="utf-8") as stream:
            snapshot = json.load(stream, object_pairs_hook=native_json,
                                 parse_constant=invalid_constant)
    except OSError as exc:
        raise EvidenceError("SNAPSHOT_UNREADABLE") from exc
    except EvidenceError:
        raise
    except (ValueError, RecursionError) as exc:
        raise EvidenceError("INVALID_JSON") from exc
    return object_value(snapshot, "INVALID_SNAPSHOT")


def page_query(url, endpoint, fixed_query):
    require(isinstance(url, str), "INVALID_PAGE_URL")
    path, separator, query = url.partition("?")
    require(path == endpoint and separator, "WRONG_PAGE_ENDPOINT")
    parameters = {}
    for pair in query.split("&"):
        require(QUERY_PAIR.fullmatch(pair), "INVALID_PAGE_QUERY")
        key, value = pair.split("=")
        require(key not in parameters, "INVALID_PAGE_QUERY")
        parameters[key] = value
    page = parameters.pop("page", "")
    per_page = parameters.pop("per_page", "")
    require(parameters == fixed_query, "WRONG_PAGE_FILTER")
    require(POSITIVE.fullmatch(page) and POSITIVE.fullmatch(per_page),
            "INVALID_PAGINATION")
    require(int(per_page) <= 100, "INVALID_PAGINATION")
    return int(page), int(per_page)


def collect_pages(pages, endpoint, fixed_query, list_key):
    """Check exact request scope and a contiguous, count-consistent page set."""
    reason = f"{list_key.upper()}_PAGINATION"
    pages = array_value(pages, reason)
    require(pages, reason)
    indexed = {}
    total = page_size = None
    for value in pages:
        page = object_value(value, reason)
        number, size = page_query(page.get("url"), endpoint, fixed_query)
        body = object_value(page.get("body"), reason)
        count = body.get("total_count")
        require(type(count) is int and count >= 0, reason)
        if total is None:
            total, page_size = count, size
        require(count == total and size == page_size and number not in indexed, reason)
        indexed[number] = array_value(body.get(list_key), reason)
    page_count = max(1, (total + page_size - 1) // page_size)
    require(len(indexed) == page_count, reason)
    rows = []
    for number in range(1, page_count + 1):
        require(number in indexed, reason)
        items = indexed[number]
        require(len(items) == min(page_size, total - (number - 1) * page_size), reason)
        rows.extend(items)
    return rows


def require_success(row, kind):
    status, conclusion = row.get("status"), row.get("conclusion")
    require(isinstance(status, str), f"{kind}_UNKNOWN_STATUS")
    require(status != "queued", f"{kind}_QUEUED")
    if status != "completed":
        subtype = "NONCOMPLETED" if status in WAITING else "UNKNOWN_STATUS"
        raise EvidenceError(f"{kind}_{subtype}")
    if conclusion == "success":
        return
    if isinstance(conclusion, str):
        if conclusion in {"cancelled", "skipped"}:
            raise EvidenceError(f"{kind}_{conclusion.upper()}")
        if conclusion in UNSUCCESSFUL:
            raise EvidenceError(f"{kind}_UNSUCCESSFUL")
    raise EvidenceError(f"{kind}_UNKNOWN_CONCLUSION")


def ruleset_contexts(value, selection, api):
    ruleset = object_value(value, "INVALID_RULESET")
    ruleset_id = field_id(ruleset, "id", "INVALID_RULESET")
    require(ruleset_id == selection.ruleset_id, "WRONG_RULESET_ID")
    require(ruleset.get("source") == selection.repository and
            ruleset.get("source_type") == "Repository", "WRONG_RULESET_REPOSITORY")
    require(ruleset.get("target") == "branch" and ruleset.get("enforcement") == "active",
            "RULESET_NOT_ACTIVE_BRANCH")
    conditions = object_value(ruleset.get("conditions"), "INVALID_RULESET")
    require(conditions == {"ref_name": {"include": ["refs/heads/main"], "exclude": []}},
            "UNSUPPORTED_RULESET_CONDITIONS")
    links = object_value(ruleset.get("_links"), "INVALID_RULESET")
    self_link = object_value(links.get("self"), "INVALID_RULESET")
    require(self_link.get("href") == f"{api}/rulesets/{ruleset_id}", "WRONG_RULESET_URL")
    records = []
    for value in array_value(ruleset.get("rules"), "INVALID_RULESET"):
        rule = object_value(value, "INVALID_RULESET")
        if field_name(rule, "type", "INVALID_RULESET") == "required_status_checks":
            records.append(object_value(rule.get("parameters"), "INVALID_RULESET"))
    require(len(records) == 1, "AMBIGUOUS_REQUIRED_STATUS_RULE")
    contexts = set()
    for value in array_value(records[0].get("required_status_checks"), "INVALID_RULESET"):
        row = object_value(value, "INVALID_RULESET")
        name = field_name(row, "context", "INVALID_CONTEXT")
        require(name not in contexts, "DUPLICATE_RULESET_CONTEXT")
        require(field_id(row, "integration_id", "INVALID_RULESET_APP") == selection.app_id,
                "WRONG_RULESET_APP")
        contexts.add(name)
    require(contexts, "NO_REQUIRED_CONTEXTS")
    return contexts


def workflow_runs(rows, selection, api, web):
    runs = {}
    suites = set()
    for value in rows:
        row = object_value(value, "INVALID_RUN")
        run = field_id(row, "id", "INVALID_RUN_ID")
        suite = field_id(row, "check_suite_id", "INVALID_RUN_SUITE")
        workflow = field_id(row, "workflow_id", "INVALID_WORKFLOW_ID")
        field_id(row, "run_attempt", "INVALID_RUN_ATTEMPT")
        field_name(row, "event", "INVALID_RUN_EVENT")
        repo = object_value(row.get("repository"), "INVALID_RUN_REPOSITORY")
        require(field_id(repo, "id", "INVALID_RUN_REPOSITORY") == selection.repository_id and
                repo.get("full_name") == selection.repository and repo.get("url") == api,
                "WRONG_RUN_REPOSITORY")
        require(row.get("head_sha") == selection.head, "WRONG_RUN_HEAD")
        require(row.get("url") == f"{api}/actions/runs/{run}" and
                row.get("html_url") == f"{web}/actions/runs/{run}" and
                row.get("check_suite_url") == f"{api}/check-suites/{suite}" and
                row.get("workflow_url") == f"{api}/actions/workflows/{workflow}",
                "WRONG_RUN_URL")
        require(run not in runs, "DUPLICATE_RUN_ID")
        require(suite not in suites, "DUPLICATE_RUN_SUITE")
        runs[run] = row
        suites.add(suite)
    return runs


def index_checks(rows, runs, selection, api, web):
    """Bind every check to a known run before any event or run is excluded."""
    checks = {}
    details = re.compile(re.escape(web) + r"/actions/runs/([1-9][0-9]{0,18})/job/([1-9][0-9]{0,18})")
    job_ids = set()
    for value in rows:
        row = object_value(value, "INVALID_CHECK")
        check = field_id(row, "id", "INVALID_CHECK_ID")
        require(check not in checks, "DUPLICATE_CHECK_ID")
        require(row.get("head_sha") == selection.head, "WRONG_CHECK_HEAD")
        require(row.get("url") == f"{api}/check-runs/{check}", "WRONG_CHECK_URL")
        detail_url = field_name(row, "details_url", "INVALID_CHECK_DETAILS_URL")
        match = details.fullmatch(detail_url)
        require(match is not None and row.get("html_url") == detail_url, "WRONG_CHECK_DETAILS_URL")
        run, job = map(int, match.groups())
        require(run in runs, "UNBOUND_CHECK_RUN")
        suite = object_value(row.get("check_suite"), "INVALID_CHECK_SUITE")
        require(field_id(suite, "id", "INVALID_CHECK_SUITE") == runs[run]["check_suite_id"],
                "WRONG_CHECK_SUITE")
        require(job not in job_ids, "DUPLICATE_CHECK_JOB")
        job_ids.add(job)
        checks[check] = (run, job, row)
    return checks


def selected_jobs(rows, run, checks, contexts, selection, api, web, seen_checks, seen_names):
    require(rows, "NO_SELECTED_JOBS")
    count = 0
    check_url = re.compile(re.escape(api) + r"/check-runs/([1-9][0-9]{0,18})")
    for value in rows:
        row = object_value(value, "INVALID_JOB")
        job = field_id(row, "id", "INVALID_JOB_ID")
        require(field_id(row, "run_id", "INVALID_JOB_RUN") == run and
                row.get("run_url") == f"{api}/actions/runs/{run}", "WRONG_JOB_RUN")
        require(field_id(row, "run_attempt", "INVALID_JOB_ATTEMPT") == 1,
                "RETRY_LINEAGE_NOT_VERIFIED")
        require(row.get("head_sha") == selection.head, "WRONG_JOB_HEAD")
        require(row.get("url") == f"{api}/actions/jobs/{job}" and
                row.get("html_url") == f"{web}/actions/runs/{run}/job/{job}", "WRONG_JOB_URL")
        match = check_url.fullmatch(field_name(row, "check_run_url", "INVALID_JOB_CHECK_URL"))
        require(match is not None, "WRONG_JOB_CHECK_URL")
        check = int(match[1])
        require(check in checks, "MISSING_JOB_CHECK")
        require(check not in seen_checks, "DUPLICATE_JOB")
        check_run, check_job, check_row = checks[check]
        require((check_run, check_job) == (run, job), "WRONG_CHECK_JOB")
        name = field_name(row, "name", "INVALID_JOB_CONTEXT")
        require(name == field_name(check_row, "name", "INVALID_CHECK_CONTEXT"), "CONFLICTING_CONTEXT")
        require(name in contexts, "UNEXPECTED_CONTEXT")
        require(name not in seen_names, "DUPLICATE_CONTEXT")
        app = object_value(check_row.get("app"), "INVALID_CHECK_APP")
        require(field_id(app, "id", "INVALID_CHECK_APP") == selection.app_id, "WRONG_CHECK_APP")
        require_success(row, "JOB")
        require_success(check_row, "CHECK")
        seen_checks.add(check)
        seen_names.add(name)
        count += 1
    return count


def review(snapshot, selection):
    api = f"https://api.github.com/repos/{selection.repository}"
    web = f"https://github.com/{selection.repository}"
    contexts = ruleset_contexts(snapshot.get("ruleset"), selection, api)

    run_rows = collect_pages(snapshot.get("run_pages"), f"{api}/actions/runs",
                             {"head_sha": selection.head}, "workflow_runs")
    # GitHub limits filtered workflow-run searches to at most 1,000 results.
    require(len(run_rows) < 1000, "WORKFLOW_RUN_SEARCH_LIMIT")
    runs = workflow_runs(run_rows, selection, api, web)
    selected = dict(selection.run)
    require(len(selected) == len(selection.run), "DUPLICATE_SELECTED_RUN")
    workflows = set()
    for run, attempt in sorted(selected.items()):
        require(run in runs, "MISSING_SELECTED_RUN")
        row = runs[run]
        require(row["event"] == selection.event, "WRONG_SELECTED_EVENT")
        require(attempt == row["run_attempt"] == 1, "RETRY_LINEAGE_NOT_VERIFIED")
        require(row["workflow_id"] not in workflows, "DUPLICATE_SELECTED_WORKFLOW")
        workflows.add(row["workflow_id"])

    check_rows = collect_pages(snapshot.get("check_run_pages"),
                               f"{api}/commits/{selection.head}/check-runs",
                               {"filter": "all"}, "check_runs")
    checks = index_checks(check_rows, runs, selection, api, web)
    job_pages = object_value(snapshot.get("job_pages"), "INVALID_JOB_PAGES")
    require(job_pages.keys() <= {str(run) for run in runs}, "UNBOUND_JOB_PAGES")
    seen_checks, seen_names = set(), set()
    reports = []
    for run in sorted(selected):
        endpoint = f"{api}/actions/runs/{run}/attempts/1/jobs"
        job_rows = collect_pages(job_pages.get(str(run)), endpoint, {}, "jobs")
        count = selected_jobs(job_rows, run, checks, contexts, selection, api, web,
                              seen_checks, seen_names)
        require_success(runs[run], "RUN")
        reports.append({"id": run, "attempt": 1, "suite_id": runs[run]["check_suite_id"],
                        "matched_contexts": count})

    selected_checks = {check for check, (run, _job, _row) in checks.items() if run in selected}
    require(seen_checks == selected_checks, "UNMATCHED_SELECTED_CHECK")
    require(seen_names == contexts, "MISSING_CONTEXT")
    return {"result": "METADATA_MATCH", "event": selection.event, "head_sha": selection.head,
            "repository_id": selection.repository_id, "ruleset_id": selection.ruleset_id,
            "app_id": selection.app_id, "required_contexts": len(contexts),
            "matched_contexts": len(seen_names), "ignored_checks": len(checks) - len(seen_checks),
            "runs": reports}


def numeric_arg(value):
    if not POSITIVE.fullmatch(value):
        raise argparse.ArgumentTypeError("expected a positive integer ID")
    return int(value)


def selection_arg(value):
    run, _, attempt = value.partition(":")
    return numeric_arg(run), numeric_arg(attempt)


class ArgumentParser(argparse.ArgumentParser):
    def error(self, _message):
        # argparse errors can include raw argument values.
        raise EvidenceError("INVALID_ARGUMENTS")


def arguments():
    parser = ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--snapshot", required=True, help="local JSON bundle")
    parser.add_argument("--repository", required=True, help="canonical owner/name")
    parser.add_argument("--repository-id", required=True, type=numeric_arg)
    parser.add_argument("--ruleset-id", required=True, type=numeric_arg)
    parser.add_argument("--app-id", required=True, type=numeric_arg)
    parser.add_argument("--head", required=True, help="full lowercase commit SHA")
    parser.add_argument("--event", required=True, choices=("pull_request", "push"))
    parser.add_argument("--run", required=True, action="append", type=selection_arg,
                        metavar="RUN_ID:ATTEMPT", help="repeat for each selected workflow run")
    result = parser.parse_args()
    require(REPOSITORY.fullmatch(result.repository) and HEAD.fullmatch(result.head),
            "INVALID_ARGUMENTS")
    return result


def main():
    try:
        selection = arguments()
        report = review(read_snapshot(selection.snapshot), selection)
    except EvidenceError as exc:
        print(json.dumps({"result": "NOT_VERIFIED", "reason": str(exc)}, sort_keys=True))
        return 1
    print(json.dumps(report, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
