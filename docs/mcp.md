# Dataflow from an AI assistant (MCP)

The Piloterr MCP server, `https://mcp.piloterr.com/`, exposes the Dataflow API as tools whose names start
with `dataflow_`, next to the Piloterr API's own tools. Claude, ChatGPT, Cursor, Grok Build and any MCP
client can use them.

## Connect

1. Add the MCP server `https://mcp.piloterr.com/` to your client. Sign in with your Piloterr account (OAuth),
   or send an API key in the `x-api-key` header. The dashboard page **API → MCP** gives the command or the
   configuration for your client. In Claude Code:

   ```bash
   claude mcp add --transport http piloterr https://mcp.piloterr.com/
   ```

   This repository's [`.mcp.json`](../.mcp.json) does the same for clients that read it.

2. Give the key Dataflow access. When you sign in, the app gets its own key, named after it (for example
   `mcp-claude-code`), and a new key starts with **None**. Open **API → API keys**, edit that key and pick a
   level; the change applies within 30 seconds.

| Access | What the assistant can do |
|---|---|
| **None** | Only `dataflow_check_api_key`, which says the key's access. |
| **Read** | List and read endpoints, projects, runs, results, download links, templates and alerts. |
| **Read and write** | Also create inputs and projects, start, cancel, resume and retry runs, and manage alert channels. |
| **Admin** | Also destinations (webhooks and queues), cloud storage connections, deliveries, and shares: the pages that show results to people without an account. |

Give the assistant's key only the access it needs: with **Read** it can create download links that work
without a key; with **Admin** it can send your results to any webhook, queue, bucket or email address.

3. Install the [skills](../skills/) so the assistant follows the safe workflow (check rows and cost, ask
   before anything is billed):

   ```bash
   npx skills add piloterr/dataflow --all
   ```

## The tools

| Group | Tools | Access |
|---|---|---|
| Account and endpoints | `dataflow_check_api_key`, `dataflow_list_endpoints`, `dataflow_list_api_keys` | None, Read |
| Inputs | `dataflow_create_list_input`, `dataflow_create_upload_url`, `dataflow_parse_input`, `dataflow_check_input_rows`, `dataflow_preview_url_input`, `dataflow_preview_search_input` | Read and write |
| Projects and templates | `dataflow_list_projects`, `dataflow_get_project`, `dataflow_get_project_input`, `dataflow_create_project`, `dataflow_update_project`, `dataflow_archive_projects`, `dataflow_duplicate_project`, `dataflow_preview_project_input`, `dataflow_list_templates`, `dataflow_get_template`, `dataflow_get_template_sample`, `dataflow_create_project_from_template` | Read, Read and write |
| Runs and results | `dataflow_start_run`, `dataflow_list_project_runs`, `dataflow_list_runs`, `dataflow_get_run`, `dataflow_cancel_run`, `dataflow_resume_run`, `dataflow_get_run_results`, `dataflow_get_run_errors`, `dataflow_get_run_report`, `dataflow_get_run_fields`, `dataflow_get_run_diff`, `dataflow_get_export_link`, `dataflow_list_export_links`, `dataflow_estimate_retry`, `dataflow_retry_failed_rows` | Read, Read and write |
| Alerts | `dataflow_list_alert_channels`, `dataflow_add_alert_channel`, `dataflow_enable_alert_channel`, `dataflow_disable_alert_channel`, `dataflow_test_alert_channel`, `dataflow_get_project_alerts`, `dataflow_set_project_alerts` | Read, Read and write |
| Destinations | `dataflow_list_destination_types`, `dataflow_list_destinations`, `dataflow_get_destination`, `dataflow_add_destination`, `dataflow_update_destination`, `dataflow_rotate_destination_secret`, `dataflow_test_destination`, `dataflow_list_destination_attempts`, `dataflow_list_destination_notices`, `dataflow_resend_destination_event` | Admin |
| Deliveries and cloud storage | `dataflow_list_deliveries`, `dataflow_add_delivery`, `dataflow_update_delivery`, `dataflow_send_delivery`, `dataflow_list_email_addresses`, `dataflow_send_email_confirmation`, `dataflow_list_cloud_connections`, `dataflow_get_cloud_connection`, `dataflow_add_cloud_connection`, `dataflow_update_cloud_connection`, `dataflow_test_new_cloud_connection`, `dataflow_test_cloud_connection` | Admin |
| Share pages' branding | `dataflow_get_branding`, `dataflow_update_branding` | Admin |
| Shares | `dataflow_list_shares`, `dataflow_list_project_shares`, `dataflow_get_share`, `dataflow_preview_share`, `dataflow_create_share`, `dataflow_update_share`, `dataflow_extend_share`, `dataflow_get_share_link`, `dataflow_regenerate_share_link`, `dataflow_send_share_link`, `dataflow_revoke_share` | Admin |

## Share results

A share is a page of a run's results that people open without an account. With an **Admin** key, ask for example:

> Share the latest run of my "Amazon prices" project for a week, with the title, the price and an average price,
> and let people download it.

1. The assistant reads the columns with `dataflow_get_run_fields` and shows what a visitor would see with
   `dataflow_preview_share`, which creates nothing.
2. It names the project, the run, the columns, the permissions and the expiry, and points out the columns that
   look internal or personal. **Anyone who has the link sees the page**: check this list before you say yes.
3. `dataflow_create_share` creates the page and gives you its link. `dataflow_send_share_link` emails the link of
   an active share to the addresses you give.

Later, `dataflow_list_shares` finds a share, `dataflow_get_share` reads its settings, `dataflow_update_share`
changes them, `dataflow_extend_share` gives it a new expiry and `dataflow_get_share_link` shows its link again. A
password you give the assistant is part of your conversation: to keep it out of there, set it in the dashboard.

A key of the `development` category gets neither download links nor the **Admin** tools.

## Nothing is deleted at once

No tool deletes a project or a run's results at once. Deleting a project (`purge=true`), revoking download links,
revoking all of a project's shares together, and removing an alert channel, a destination, a delivery, a cloud
connection or an email address stay in the dashboard and the API.

These tools are flagged as destructive:

- `dataflow_cancel_run` stops a run (no new call starts); what was already called, and its credits, stay.
- `dataflow_archive_projects` archives up to 100 projects: their schedules are removed, and they are deleted with
  their data 30 days later. Until then, `dataflow_update_project` with `archived: false` brings one back, without
  its schedule.
- `dataflow_set_project_alerts` replaces every alert subscription of a project (an empty list removes them all).
- `dataflow_rotate_destination_secret` with `previous_secret_expires_in_hours: 0` stops the webhook's previous
  signing secret at once.
- `dataflow_update_share` replaces the settings it is given (columns, permissions, password) as a whole.
- `dataflow_regenerate_share_link` replaces a share's link: the old one stops at once for everyone who has it.
- `dataflow_revoke_share` closes a share's page for good. The project's results stay.

Uploading a file and downloading result files have no tool: use a list or URL input, or
`dataflow_create_upload_url`, and `dataflow_get_run_results` or `dataflow_get_export_link`.

## What it costs

A tool call is a Dataflow API call made with your key. Reading is free. Runs spend credits as in the dashboard:
each row is one call of the endpoint at its credit cost, up to the project's `max_cost_per_run`. Previewing a
search input runs one billed call, and so does creating a project with a search input (or changing its search).
Previews and tests are rate-limited: the answer gives `retry_after`, in seconds.
