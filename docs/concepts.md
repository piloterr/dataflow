# Concepts

| Term | What it is |
|---|---|
| **Input** | The rows to process. Each row is a set of named columns, every value is text. |
| **Project** | One endpoint, one input, a mapping, settings (pace, max credits per run, output formats, API key) and an optional schedule. |
| **Mapping** | For each parameter of the endpoint: a column of the input, or a fixed value. |
| **Run** | One pass over the input. It freezes the rows when it starts: changing the input never changes a run in progress. |
| **Schedule** | When a project runs on its own: once, hourly, daily, weekly, monthly, or a cron expression in your time zone. |
| **Alert channel** | Dashboard notifications, a Slack or Discord webhook, or email recipients, that hear about runs. |
| **Destination** | Your webhook, queue, topic or event bus, which receives the workspace's events and, if you want, the result rows. |
| **Delivery** | A project's results emailed, or uploaded to your own bucket, after each run. |
| **Share** | A read-only page of a project's results, opened with a link, for people without an account. |
| **Template** | A ready-made project for a common use: endpoint, mapping, example file, suggested schedule and alerts. |

## Inputs

| Kind | How | Read |
|---|---|---|
| **File** | `POST /v1/inputs` (multipart, up to 90 MB), or `POST /v1/inputs/uploads` for big files; then `{"type": "file", "input_id": "…"}` in the project | Once |
| **List** | `POST /v1/inputs/list`, up to 500 lines; then `{"type": "list", "input_id": "…"}` | Once |
| **URL** | `{"type": "url", "url": "…"}` in the project | Again before every run |
| **Search** | `{"type": "search", "endpoint_id": "…", "queries": ["…"]}` in the project: up to 100 searches whose results become the rows | Searched again before every run |
| **Another project's results** | `{"type": "project", "project_id": "…"}` | After each completed run of that project |

Files: CSV, TSV, Excel, ODS, Numbers, JSON or NDJSON. A list input has one column, `value`. A search input's
columns are the fields of the search results, plus `search_query`. Uploaded files and lists that no project
uses are deleted 30 days after they were last written.

## Mapping

```json
{
  "query": { "column": "website" },
  "domain": { "value": "com" }
}
```

- Every required parameter must be mapped, every column must exist in the input, every parameter must be one
  the endpoint takes; otherwise `422 mapping_invalid`, with the problems in `error.details`.
- Values are trimmed. An empty value leaves the parameter out of that row's call.
- A row that cannot be sent (required parameter empty, value not allowed, not a number…) is not called and not
  billed: its status is `invalid`. `POST /v1/inputs/{id}/check` counts those rows before any run, for free.

## Project settings

| Setting | Default | Effect |
|---|---|---|
| `rate_percent` | `50` | Share of your plan's per-second rate limit the run may use, 10 to 100. |
| `max_cost_per_run` | `null` | Cap on the credits of each run. Required for endpoints billed per result or per GB. |
| `output_formats` | `["json"]` | `json`, `ndjson`, `csv`, `xlsx`. |
| `api_key_id` | `null` | The key the calls go out with. `null`: the managed key **Dataflow (managed)**. |
| `tracked_fields` | `[]` | Up to 50 result fields the comparison between runs looks at. Empty: every field but volatile ones. |
| `export_link_ttl_hours` | `24` | How long download links in `run.completed` and emails work, 1 hour to 7 days. |

## Runs

```
queued → started → finalizing → completed
                              ↘ failed
paused (out of credits) → resumes after a top-up, fails after 7 days
cancelling → cancelled
```

- One run at a time per project, 3 runs going at once per workspace by default.
- Each row gets one result: `ok`, `not_found` (the API answered `404`), `error`, or `invalid` (never sent).
- A row is tried up to 3 times for timeouts, network errors, `408` and `5xx`. A `429` slows the run down and
  sends the row again later, without using an attempt.
- A run fails when more than half of the rows done failed, when it reaches `max_cost_per_run`, or when its
  input cannot be read.
- `POST /v1/runs/{id}/retry-failed` calls only the failed rows again, in a new run of the same family.

## Schedules

```json
{ "schedule": { "interval": "cron", "cron": "0 9 * * 1-5", "timezone": "Europe/Paris" } }
```

`interval` is `manual` (the default), `once`, `hourly`, `daily`, `weekly`, `monthly` or `cron`; `start_at` sets
the first run and, for `daily`, `weekly` and `monthly`, the time of day. Runs are at least one hour apart. A slot
is skipped (`schedule.skipped`) when the previous run is still going or credits are short. After 5 failed
scheduled runs in a row, the project stops (`project.auto_disabled`).

## Results

- `GET /v1/runs/{id}/results`: page by page, 500 rows at most per page, filtered by status.
- `GET /v1/runs/{id}/export?format=csv`: the whole run as `json`, `ndjson`, `csv` or `xlsx`;
  `?merged=true` merges a run and its retries, the latest attempt of each row winning.
- `GET /v1/runs/{id}/export/link`: a signed download link that works without the key until it expires.
- `GET /v1/runs/{id}/diff`: rows added, removed or changed since the project's previous run.
- `GET /v1/runs/{id}/errors`, `/report`, `/fields`: why rows failed, how every row ended, how many rows
  fill each field.

Results, exports and frozen rows are kept **30 days** after the run ends; then `410 results_expired`.

## Events

Alert channels and destinations hear about the same events:

| Event | When |
|---|---|
| `run.started`, `run.resumed`, `run.completed`, `run.cancelled` | A run's life. |
| `run.failed` | A run fails, with its `reason`. |
| `run.paused` | The workspace is out of credits. |
| `run.error_rate_exceeded` | A run ends with at least `error_rate_pct` % of failed rows (10% by default). |
| `run.slow` | A run takes more than `max_duration_min` minutes. |
| `run.empty` | A run ends without a single successful row. |
| `run.changes_detected` | A completed run's results differ from the previous completed run. |
| `credits.insufficient` | A scheduled run is skipped for lack of credits. |
| `schedule.skipped`, `chain.skipped` | A scheduled or chained run does not start. |
| `project.auto_disabled` | The project stops after 5 failed scheduled runs in a row. |
| `source.unreachable` | A URL or search input cannot be read. |
| `delivery.failed` | An email or cloud storage delivery still fails after its retries. |

Alert channels: dashboard notifications, Slack, Discord, email. Destinations: `webhook`, `aws_sqs`,
`aws_eventbridge`, `gcp_pubsub`, `rabbitmq`, `kafka`, `azure_servicebus` (20 per workspace). Webhooks are signed.

## API keys and access

The Dataflow API takes the same `x-api-key` as the Piloterr API, in the header only. Each key has its own
**Dataflow access**, each level including the ones above it:

| Access | What the key can do |
|---|---|
| **None** | Nothing but `GET /v1/account`. Every new key starts here. |
| **Read** | Read projects, runs, results and their exports, alerts, templates, the endpoints, the workspace's API keys and download links. |
| **Read and write** | Also create, edit, run, cancel and delete projects, upload inputs, manage alert channels, revoke download links. |
| **Admin** | Also destinations, cloud storage connections, deliveries and their email addresses, shares, and deleting a project for good (`purge=true`). |

A key in the `development` category never gets what **Admin** adds, nor download links, whatever its access:
they send results out of the workspace. A route the key's access does not cover answers `403 api_key_scope`,
with the access it needs in `error.details.required`.

The **Dataflow (managed)** key the dashboard and projects use by default works for Dataflow alone. Use one of
your own keys for your scripts.
