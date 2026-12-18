# Piloterr Dataflow

Run any [Piloterr](https://www.piloterr.com) API endpoint over a list of inputs, once or on a schedule,
and get the results as a file, an alert or a webhook.

Dataflow calls one Piloterr endpoint once for every row of a list. You bring the list (a file, a list of
values, a URL or the results of searches), pick the endpoint, say which column goes into which parameter,
and Dataflow makes the calls for you: at a steady pace, with retries, and on a schedule if you want.

Typical uses: enrich 20,000 companies from a CSV every Monday, check a list of domains every night,
follow the price and stock of 300 Amazon products every day.

This repository holds:

| Folder | What is in it |
|---|---|
| [`docs/`](docs/) | How Dataflow works: concepts, quickstart (curl, Node, Python), limits, the MCP tools and the full API reference. |
| [`endpoints/`](endpoints/) | The catalogue of the Piloterr endpoints a project can run, by category, with their credit cost and required parameters ([`endpoints.json`](endpoints/endpoints.json) for machines), and the [templates](endpoints/templates.md). |
| [`skills/`](skills/) | Agent skills that drive Dataflow through the Piloterr MCP server's `dataflow_*` tools. |
| [`openapi.json`](openapi.json) | The OpenAPI 3 description of `https://dataflow.piloterr.com`. |
| [`scripts/`](scripts/) | Rebuild the catalogue and the API reference, pack the skills. |

## How it works

1. **Add an input.** Upload a CSV, TSV, Excel, ODS, Numbers, JSON or NDJSON file (up to 90 MB and 100,000
   rows), paste up to 500 values, point to a URL that Dataflow reads again before each run, or run up to 100
   searches whose results become the rows.
2. **Create a project.** A project ties the input to one endpoint with a **mapping**: each parameter of the
   endpoint takes a column of the input (`{"column": "website"}`) or a fixed value (`{"value": "com"}`). It
   also sets the pace, a cap on the credits of each run, and the API key its calls go out with.
3. **Run it.** Start a run by hand, or give the project a schedule (hourly, daily, weekly, monthly or cron,
   in your time zone). Each row becomes one call to `api.piloterr.com`. Follow the run live, cancel it, retry
   its failed rows.
4. **Get the results.** Download them as JSON, NDJSON, CSV or Excel, read them page by page, compare two runs,
   receive them by webhook or queue, have them emailed or uploaded to your own bucket, or share them on a
   read-only page.

See [docs/concepts.md](docs/concepts.md) for every term, and [docs/quickstart.md](docs/quickstart.md) for a
first run with the API.

## Credits

Dataflow is included in every plan, the free trial included; only sharing results needs a paid plan.

It costs nothing on top of the endpoints it calls. Every row is a normal call to the Piloterr API, billed like
a call you make yourself: same credit cost, and only billable answers are charged. Managing projects, inputs
and runs through the Dataflow API is free.

- Before a run starts, Dataflow checks that your balance covers it (`402 insufficient_credits` otherwise).
- `max_cost_per_run` caps the credits of each run. Endpoints billed per result or per GB require it.
- A run that runs out of credits pauses and resumes on its own after a top-up; it fails after 7 days paused.

## Where to use it

| Where | How |
|---|---|
| **Dashboard** | **Dataflow** in the menu of [app.piloterr.com](https://app.piloterr.com). |
| **API** | `https://dataflow.piloterr.com`, with the same `x-api-key` as the Piloterr API, once that key has **Dataflow access**. See the [API reference](docs/api-reference.md). |
| **AI assistants** | Claude, ChatGPT, Cursor, Grok Build and any MCP client, through the Piloterr MCP server `https://mcp.piloterr.com/` and its `dataflow_*` tools. See [docs/mcp.md](docs/mcp.md) and the [skills](#agent-skills) below. |

Each API key has its own Dataflow access: **None** (the default), **Read**, **Read and write** or **Admin**.
Set it under **API → API keys** in the dashboard. See [docs/concepts.md](docs/concepts.md#api-keys-and-access).

## Agent skills

Skills teach an AI agent to use Dataflow safely: find the endpoint, check the rows and the cost, and ask
before anything is billed.

| Skill | When to use |
|---|---|
| [**piloterr-dataflow**](skills/piloterr-dataflow/SKILL.md) | Build and run a project: call a Piloterr endpoint over many rows, a file, a list, a URL or a search, once or on a schedule. |
| [**piloterr-dataflow-results**](skills/piloterr-dataflow-results/SKILL.md) | Read what a run returned: progress, results, errors, report, field completeness, exports, comparison with the previous run, retry of the failed rows. |
| [**piloterr-dataflow-monitoring**](skills/piloterr-dataflow-monitoring/SKILL.md) | Watch something over time: schedules, tracked fields, change alerts on Slack, Discord or email, webhooks and queues, deliveries by email or to a bucket. |

### Install

With the open [`skills`](https://www.npmjs.com/package/skills) CLI (Claude Code, Cursor, Codex, Gemini CLI,
Windsurf, Cline, GitHub Copilot and [50+ other agents](https://skills.sh)):

```bash
# Every Dataflow skill, in every detected agent
npx skills add piloterr/dataflow --all

# One skill
npx skills add piloterr/dataflow --skill piloterr-dataflow

# One agent, installed globally
npx skills add piloterr/dataflow --all -a claude-code --global
```

The same skills are also part of [piloterr/skills](https://github.com/piloterr/skills), with the other Piloterr
skills. This repository is also a Claude Code and Grok plugin (`.claude-plugin/`, `.grok-plugin/`), with the
MCP server preconfigured in [`.mcp.json`](.mcp.json).

### Connect the MCP server

1. Create an account at [app.piloterr.com](https://app.piloterr.com).
2. Add the MCP server `https://mcp.piloterr.com/` to your agent. Sign in with your Piloterr account (OAuth),
   or send an API key in the `x-api-key` header. **API → MCP** in the dashboard gives the command for your client.
3. Give the agent's key the Dataflow access it needs, under **API → API keys**: **Read** to read results,
   **Read and write** to create and run projects, **Admin** for webhooks, deliveries and cloud storage.

Then ask, for example:

> With Piloterr Dataflow, get the company details of stripe.com, notion.so and figma.com every Monday at 9:00
> Paris time, and alert me on Slack when something changes.

## Endpoints

A project calls one of the Piloterr API's endpoints: search engines, companies, people and social networks,
e-commerce, real estate, jobs, classifieds, websites… See [endpoints/](endpoints/README.md) for the catalogue,
and [endpoints/templates.md](endpoints/templates.md) for ready-made projects.

The live list, with each endpoint's id, parameters and current cost, is
`GET https://dataflow.piloterr.com/v1/endpoints` (free), or the MCP tool `dataflow_list_endpoints`.

## Keep this repository up to date

```bash
# Endpoint catalogue, from the public Piloterr OpenAPI document
python3 scripts/build-endpoints.py --openapi path/to/piloterr.json

# ...or from what your workspace can run right now (review before committing)
PILOTERR_API_KEY=... python3 scripts/build-endpoints.py --live

# API reference, from openapi.json
python3 scripts/build-api-reference.py

# Zip of the skills, in dist/
./scripts/pack-zip.sh
```

## Links

- Documentation: [docs.piloterr.com/dataflow](https://docs.piloterr.com/dataflow)
- API reference: [docs.piloterr.com/dataflow/reference](https://docs.piloterr.com/dataflow/reference)
- MCP server: [docs.piloterr.com/mcp](https://docs.piloterr.com/mcp)
- Pricing: [piloterr.com/pricing](https://www.piloterr.com/pricing)

---

A [WebAPI Group](https://webapi.group/) product.
