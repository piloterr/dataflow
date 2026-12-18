# Quickstart with the API

Send a CSV of companies through **Company Database** (`/v2/company`) and download the results.
It costs at most 100 credits per company.

## Before you start

1. Create an account at [app.piloterr.com](https://app.piloterr.com).
2. Under **API → API keys**, take a key and set its **Dataflow access** to **Read and write**
   (**Admin** for webhooks, cloud storage, deliveries and shares). A key without it answers `403 api_key_scope`.
3. Save this file as `companies.csv`:

```csv
website
stripe.com
notion.so
figma.com
```

## The steps

| Step | Route |
|---|---|
| Find the endpoint's id | `GET /v1/endpoints` (add `?search=company` to filter) |
| Upload the file | `POST /v1/inputs` (`multipart/form-data`), returns the input's `id` and `columns` |
| Create the project | `POST /v1/projects` with `endpoint_id`, `input` and `mapping`. It does not start a run. |
| Start a run | `POST /v1/projects/{id}/runs`: `202` with the run, or `402 insufficient_credits` |
| Wait | `GET /v1/runs/{id}` until `status` is `completed`, `failed` or `cancelled` |
| Download | `GET /v1/runs/{id}/export?format=csv` |

To send a `POST` again after a network error without doing it twice, add an `Idempotency-Key` header.

## curl

```bash
# Needs curl and jq.
KEY="x-api-key: YOUR_API_KEY"
API=https://dataflow.piloterr.com

ENDPOINT=$(curl -s $API/v1/endpoints -H "$KEY" \
  | jq -r '.items[] | select(.path == "/v2/company") | .id')

INPUT=$(curl -s $API/v1/inputs -H "$KEY" -F file=@companies.csv | jq -r .id)

PROJECT=$(curl -s $API/v1/projects -H "$KEY" -H 'content-type: application/json' -d "{
  \"name\": \"Enrich companies\",
  \"endpoint_id\": \"$ENDPOINT\",
  \"input\": {\"type\": \"file\", \"input_id\": \"$INPUT\"},
  \"mapping\": {\"query\": {\"column\": \"website\"}},
  \"output_formats\": [\"csv\"]
}" | jq -r .id)

RUN=$(curl -s -X POST $API/v1/projects/$PROJECT/runs -H "$KEY" | jq -r .id)

# Wait for the run to end.
while true; do
  STATUS=$(curl -s $API/v1/runs/$RUN -H "$KEY" | jq -r .status)
  echo "$STATUS"
  case $STATUS in completed|failed|cancelled) break ;; esac
  sleep 5
done

curl -s "$API/v1/runs/$RUN/export?format=csv" -H "$KEY" -o results.csv
```

## Node

```js
// Node 20 or later: fetch, FormData and openAsBlob are built in.
import { openAsBlob } from "node:fs"
import { writeFile } from "node:fs/promises"

const API = "https://dataflow.piloterr.com"
const KEY = { "x-api-key": process.env.PILOTERR_API_KEY }

async function call(method, path, body) {
  const json = body && !(body instanceof FormData)
  const res = await fetch(API + path, {
    method,
    headers: json ? { ...KEY, "content-type": "application/json" } : KEY,
    body: json ? JSON.stringify(body) : body,
  })
  if (!res.ok) throw new Error(`${method} ${path}: ${res.status} ${await res.text()}`)
  return res
}

const { items } = await (await call("GET", "/v1/endpoints")).json()
const endpoint = items.find(e => e.path === "/v2/company")

const form = new FormData()
form.append("file", await openAsBlob("companies.csv"), "companies.csv")
const input = await (await call("POST", "/v1/inputs", form)).json()

const project = await (
  await call("POST", "/v1/projects", {
    name: "Enrich companies",
    endpoint_id: endpoint.id,
    input: { type: "file", input_id: input.id },
    mapping: { query: { column: "website" } },
    output_formats: ["csv"],
  })
).json()

let run = await (await call("POST", `/v1/projects/${project.id}/runs`)).json()
while (!["completed", "failed", "cancelled"].includes(run.status)) {
  await new Promise(resolve => setTimeout(resolve, 5000))
  run = await (await call("GET", `/v1/runs/${run.id}`)).json()
  console.log(run.status, `${run.done}/${run.total}`)
}

const csv = await call("GET", `/v1/runs/${run.id}/export?format=csv`)
await writeFile("results.csv", Buffer.from(await csv.arrayBuffer()))
```

## Python

```python
# pip install requests
import os
import time

import requests

API = "https://dataflow.piloterr.com"
session = requests.Session()
session.headers["x-api-key"] = os.environ["PILOTERR_API_KEY"]

def call(method, path, **kwargs):
    res = session.request(method, API + path, timeout=60, **kwargs)
    res.raise_for_status()
    return res

endpoints = call("GET", "/v1/endpoints").json()["items"]
endpoint = next(e for e in endpoints if e["path"] == "/v2/company")

with open("companies.csv", "rb") as f:
    input_ = call("POST", "/v1/inputs", files={"file": ("companies.csv", f)}).json()

project = call("POST", "/v1/projects", json={
    "name": "Enrich companies",
    "endpoint_id": endpoint["id"],
    "input": {"type": "file", "input_id": input_["id"]},
    "mapping": {"query": {"column": "website"}},
    "output_formats": ["csv"],
}).json()

run = call("POST", f"/v1/projects/{project['id']}/runs").json()
while run["status"] not in ("completed", "failed", "cancelled"):
    time.sleep(5)
    run = call("GET", f"/v1/runs/{run['id']}").json()
    print(run["status"], f"{run['done']}/{run['total']}")

with open("results.csv", "wb") as f:
    f.write(call("GET", f"/v1/runs/{run['id']}/export", params={"format": "csv"}).content)
```

A run can also stop in `paused` when your workspace runs out of credits. It resumes on its own after a
top-up, so keep waiting. A run still paused after 7 days fails.

## Next

- Check which rows a mapping would skip, and how long a run takes, before running: `POST /v1/inputs/{id}/check`.
- Run it every Monday: `PATCH /v1/projects/{id}` with `{"schedule": {"interval": "weekly", "start_at": "2027-01-04T09:00:00+01:00", "timezone": "Europe/Paris"}}`.
- Start from a ready-made project: [templates](../endpoints/templates.md).
- Let an AI assistant do it: [MCP](mcp.md).
