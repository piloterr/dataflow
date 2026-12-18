---
name: piloterr-dataflow-monitoring
description: "Sets up Piloterr Dataflow monitoring through the Piloterr MCP server's dataflow_* tools: puts a project on a schedule, chooses the fields compared between runs, sends change and failure alerts to Slack, Discord or email, and, with an admin key, pushes events to a webhook or queue or delivers the results by email or to a bucket. Use when the user wants to track prices, stock, rankings, listings or company data over time and be told when something changes or breaks."
---

# Piloterr Dataflow monitoring

Turn a Dataflow project into a watch: it runs on a schedule, compares each run with the previous one, and
tells the user what changed or what broke. If the project does not exist yet, build it first with the
`piloterr-dataflow` skill.

## Safety rules

- **A schedule spends credits on its own.** Before setting one, say what each run may cost (rows × the
  endpoint's `credit_cost`, or `max_cost_per_run`) and how often it runs: a daily run of 300 rows at 100
  credits is up to 30,000 credits a day. Propose a `max_cost_per_run` and wait for an explicit yes.
- **Never replace alerts silently.** `dataflow_set_project_alerts` replaces every subscription of the project.
  Read them with `dataflow_get_project_alerts` first, send the full list back with the user's change, and say
  what you replace.
- **Ask before sending anything out.** Test alerts, test events and deliveries reach real people and servers:
  send them only when the user asks. Adding email recipients outside the workspace sends them a confirmation
  email.
- **Never handle secrets.** Do not ask for, print or store API keys, webhook signing secrets or cloud
  credentials. When a destination or a cloud connection needs credentials, send the user to the dashboard
  (**Dataflow → Settings**) unless they paste them themselves for that purpose. Never rotate a webhook secret
  with `previous_secret_expires_in_hours: 0` unless they ask for an immediate cut-off.
- **Explain access errors.** Alerts need **Read and write**; destinations, deliveries and cloud storage need
  **Admin** and a key outside the `development` category (`403 api_key_scope` gives the access required).

## 1. Schedule

`dataflow_update_project` with `schedule`, sent whole:

```json
{ "interval": "daily", "start_at": "2027-01-04T08:00:00+01:00", "timezone": "Europe/Paris" }
```

- `interval`: `manual` (none), `once`, `hourly`, `daily`, `weekly`, `monthly`, or `cron` with a five-field
  `cron` (`"0 9 * * 1-5"`). Runs are at least 1 hour apart.
- `daily`, `weekly` and `monthly` keep the local time (and weekday or day) of `start_at` in `timezone`.
- `dataflow_get_project` shows `schedule.next_run_at` and `upcoming`: read them back to the user.
- A slot is skipped while the previous run is going or when credits are short; after 5 failed scheduled runs in
  a row the project stops. Sending `schedule` again re-arms it.

## 2. What counts as a change

`tracked_fields` (via `dataflow_update_project`) lists up to 50 result fields the comparison looks at, named as
the CSV export's columns (`price`, `stock`, `headquarters.city`); a name covers the fields under it. Empty: every
field but volatile ones (request ids, fetch times). To pick them, read a finished run with
`dataflow_get_run_fields` and propose the few fields the user cares about: tracking everything makes every run
look changed.

`dataflow_get_run_diff` shows what changed between two runs; it needs a previous completed run.

## 3. Alerts

1. `dataflow_list_alert_channels`. Every workspace has the dashboard notifications channel (`in_app`). To add
   one: `dataflow_add_alert_channel` with `type` `slack` or `discord` and the incoming webhook `url` the user
   gives, or `email` with `recipients` (up to 10).
2. `dataflow_get_project_alerts`, then `dataflow_set_project_alerts` with the full list, one item per channel:

   ```json
   [
     { "channel_id": "…", "events": ["run.changes_detected"], "change_fields": ["price", "stock"] },
     { "channel_id": "…", "events": ["run.failed", "run.paused", "run.error_rate_exceeded", "credits.insufficient", "project.auto_disabled", "source.unreachable"], "error_rate_pct": 10 }
   ]
   ```

   - `run.changes_detected`: rows added, removed or changed since the previous completed run; `change_fields`
     narrows it to those fields. Not sent for the first run.
   - Problems: `run.failed`, `run.paused`, `run.error_rate_exceeded` (`error_rate_pct`, 10 by default),
     `run.empty`, `run.slow` (needs `max_duration_min`), `credits.insufficient`, `schedule.skipped`,
     `project.auto_disabled`, `source.unreachable`, `delivery.failed`.
   - Every finished run: `run.completed`, `run.failed`, `run.cancelled`.
3. Offer `dataflow_test_alert_channel` (1 a minute per channel); send it only on a yes.

## 4. Webhooks and queues (Admin)

A destination receives the chosen events of **every** project of the workspace, signed:
`dataflow_list_destination_types`, then `dataflow_add_destination` with `type` (`webhook`, `aws_sqs`,
`aws_eventbridge`, `gcp_pubsub`, `rabbitmq`, `kafka`, `azure_servicebus`), its `config`, and `topics` (`run.results`
sends the result rows in batches at the end of each run; `*` sends everything). There is no per-project filter:
the receiver filters on `project.id`. A webhook's answer holds its signing secret once: tell the user to store
it, do not repeat it. Check deliveries with `dataflow_list_destination_attempts`.

## 5. Deliveries (Admin)

`dataflow_add_delivery` on a project:

- `type: email` with `recipients` (up to 20), `frequency` `run`, `daily` or `weekly`, and `direct_link: true`
  only if the user wants a download link that works without signing in.
- `type: cloud` with a `connection_id` from `dataflow_list_cloud_connections` and a `path` holding `{format}`
  (default `{project}/{date}/{run_id}.{format}`): every completed run's files are uploaded to the bucket.

## Wrap up

Say what was set, in one short list: when the project runs next, what one run may cost, which fields are
compared, who hears about changes and problems, and where results go. Then stop.

Answer in the language the user writes in.
