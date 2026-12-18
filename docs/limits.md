# Limits

The main limits of Dataflow. The full list is at
[docs.piloterr.com/dataflow/limits](https://docs.piloterr.com/dataflow/limits).

## Pace

A run sends at most `rate_percent` of your plan's per-second rate limit: **50%** by default, from 10% to 100%
per project. When the API answers `429`, the run halves its pace, then climbs back. A run that meets the limit
ends later, with the same results.

To estimate how long a run takes, divide its rows by its pace: 100,000 rows at 10 calls per second take about
2 h 47 min. `POST /v1/inputs/{id}/check` works it out for a file or a list; while a run goes, `eta_seconds` gives
the time left.

## Inputs

| Limit | Value |
|---|---|
| File size, upload or URL | 90 MB |
| Rows per input | 100,000 |
| Columns per input | 1,000 |
| Lines in a list | 500 |
| URL and search previews | 10 a minute per workspace |
| Search input | 100 searches, 1 to 50 pages each (default 5), 1,000 search calls per run |

## Projects, runs and schedules

| Limit | Value |
|---|---|
| Projects per workspace | 500 by default, archived ones aside |
| Runs at a time per project | 1 |
| Runs going at once per workspace | 3 by default (`409 concurrent_runs_limit` past it) |
| Calls in flight per run | 50 |
| Time for one call | 90 s; up to 10 minutes for asynchronous endpoints |
| Attempts per row | 3, for timeouts, network errors, `408` and `5xx` |
| Failed rows before a run fails | More than half of the rows done |
| Paused for lack of credits | 7 days, then the run fails |
| Gap between scheduled runs | 1 hour at least |
| Failed scheduled runs in a row | 5, then the project stops |

## Results

| Limit | Value |
|---|---|
| Results per page | 500 (default 100) |
| Results, exports and frozen rows kept | 30 days after the run ends |
| Download links | 24 hours by default, 7 days at most |

## Notifications

| Limit | Value |
|---|---|
| Alert channels per workspace | 50 |
| Alert subscriptions per project | 20 |
| Destinations per workspace | 20 |
| Deliveries per project | 10 |

## The Dataflow API

Calls to `dataflow.piloterr.com` are free and do not count against your API key's quotas (search previews
aside). Each key may send up to **120 requests a minute** and **10 a second**, and the keys of a workspace
together up to **240 a minute** and **20 a second**. Past either: `429 rate_limited` with `Retry-After`.

The Dataflow API reads the key from the `x-api-key` header only, never from the query string.
