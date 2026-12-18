---
name: piloterr-dataflow-results
description: "Reads what a Piloterr Dataflow run returned through the Piloterr MCP server's dataflow_* tools: progress, result rows, errors, the per-status report, field completeness, what changed since the previous run, download links, and a retry of the failed rows after showing its cost. Use when the user asks how a Dataflow run went, wants its results, a file, the rows that failed, or what changed between two runs."
---

# Piloterr Dataflow results

Read a Dataflow run's results and help the user act on them. Reading is free; only a retry spends credits.

## Safety rules

- **Never retry without a yes.** `dataflow_retry_failed_rows` calls rows again and bills them. Run
  `dataflow_estimate_retry` first, show the rows and credits it gives, and wait for an explicit yes.
- **Download links only on request.** `dataflow_get_export_link` creates a link that works without any key
  until it expires: create one only when the user asks for a file or a link, and say how long it works.
- **Never invent data.** Quote fields and counts from the tools' answers. When a page holds only part of the
  rows, say so (`total`, `offset`) instead of extrapolating.
- **Never handle keys.** Do not ask for, print or store an API key.
- **Explain access errors.** A `403 api_key_scope` gives the access the tool needs (`required`): tell the user
  to raise the key's Dataflow access under **API → API keys** in the dashboard. A `development` key never gets
  download links.

## Find the run

- The user names a project: `dataflow_list_projects` (search by name), then `dataflow_list_project_runs`; the
  first run is the latest.
- The user says "my last run": `dataflow_list_runs`.
- `dataflow_get_run` gives the status (`queued`, `started`, `finalizing`, `completed`, `failed`, `paused`,
  `cancelling`, `cancelled`), the counters (`total`, `done`, `ok`, `ko`, `not_found`), the `credits` spent,
  `eta_seconds` while it goes, and the failure `reason`.

## Read it

| The user wants | Tool |
|---|---|
| How it went | `dataflow_get_run`, then `dataflow_get_run_report`: rows by HTTP status and row status, with their share and credits |
| The rows | `dataflow_get_run_results`, up to 500 a page (`limit`, `offset`); `status` (`ok`, `not_found`, `error`, `invalid`, `failed`), `http_status`, or a text search `q` |
| Why rows failed | `dataflow_get_run_errors`, grouped by cause |
| Which fields are filled | `dataflow_get_run_fields` (`incomplete: true` for the fields some rows lack) |
| What changed since the previous run | `dataflow_get_run_diff`: `summary` (added, removed, changed, unchanged, failed) and the rows with the fields that changed, `before` and `after`; `change` to keep one kind, `fields` to compare other fields, `against` for another run |
| A file | `dataflow_get_export_link` with `format` (`json`, `ndjson`, `csv`, `xlsx`), and optionally `rows` (`ok` or `ko`), `columns` (CSV and XLSX), `q`, `merged: true` (a run with its retries, latest attempt winning), `expires_in_hours` (up to 168) |

Summarise, do not dump: the counters, the main causes of failure, a few representative rows or changes, then
offer the next step (a file, the failed rows, a retry, a comparison).

## Row statuses

- `ok`: the endpoint answered; the answer is in the row's data.
- `not_found`: the endpoint answered `404`, it found nothing for that row. Not a failure; billed as the API bills
  a `404` (free on some endpoints).
- `error`: the call failed after its attempts (timeouts, `5xx`, other `4xx`). Failed rows cost nothing.
- `invalid`: never sent, the row's values did not fit the mapping (a required parameter empty, a value not
  allowed). Fix the input or the mapping rather than retrying.

## Retry the failed rows

1. `dataflow_estimate_retry`: the rows a retry would call and the credits it may spend, with the user's
   balance (`available`). By default it leaves out rows likely to fail the same way (invalid, `not_found`,
   most `4xx`); `include_non_recoverable: true` takes them too: say so if you use it.
2. Show the numbers and ask. Only after an explicit yes, `dataflow_retry_failed_rows`.
3. The retry is a new run of the same family. Follow it with `dataflow_get_run`; for one file with every row
   at its latest attempt, `dataflow_get_export_link` with `merged: true`.

## Common answers

- `410 results_expired`: results are kept 30 days after a run ends; they are gone. The run's counters stay.
- `409 no_previous_run` on a diff: the project has no earlier completed run; pass `against` to compare with
  another one.
- `409 run_not_finished`: the run is still going; read the rows stored so far, or wait.
- `429 rate_limited`: wait `retry_after` seconds.
- A run `paused` is out of credits: it resumes on its own after a top-up (`dataflow_resume_run` once credits
  are back) and fails after 7 days paused.

Answer in the language the user writes in.
