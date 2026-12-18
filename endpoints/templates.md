# Templates

A template is a ready-made project for a common use: the endpoint, the mapping its example file fits, a
suggested schedule, the alerts to subscribe to and the fields compared between runs. You bring the rows.

| Template | Endpoint | Your file's columns | Schedule | Fields compared between runs |
|---|---|---|---|---|
| `linkedin-company-enrichment`: size, industry, headquarters and description of each company, from its website | LinkedIn Company Info `/v2/linkedin/company/info`, 100 credits / row | `company`, `website` (`domain` ← `website`) | Monthly | `staff_count`, `staff_range`, `industry`, `headquarter`, `tagline` |
| `company-database`: revenue, staff range, location, technologies and social networks of each domain | Company Database `/v2/company`, 100 credits / row | `domain` (`query` ← `domain`) | Monthly | `revenue`, `staff_range`, `location`, `technologies`, `monthly_visitors` |
| `amazon-price-tracking`: price, stock and coupon of each product every day, with an alert when one changes | Amazon Product `/v2/amazon/product`, 100 credits / row | `asin`, `marketplace` (`query` ← `asin`, `domain` ← `marketplace`) | Daily | `price`, `stock`, `coupon` |
| `website-contacts`: the contact emails and phone numbers each website shows | Website Email Phone Extractor `/v2/website/email_phone_extractor`, 100 credits / row | `website` (`query` ← `website`) | Manual | — |
| `linkedin-profile-enrichment`: headline, current position, experience and education of each profile URL | LinkedIn Profile Info `/v2/linkedin/profile/info`, 100 credits / row | `name`, `linkedin_url` (`query` ← `linkedin_url`) | Manual | `headline`, `card_current_position` |

Every template subscribes its alert channels to the failure events (`run.failed`, `run.paused`,
`run.error_rate_exceeded`, `credits.insufficient`, `project.auto_disabled`, `source.unreachable`), plus
`run.changes_detected` for the scheduled ones. Only templates whose endpoint can run are listed by the API.

## Use one

```bash
# The list, live
curl https://dataflow.piloterr.com/v1/templates -H "x-api-key: $PILOTERR_API_KEY"

# The example file: replace its rows with yours, keep the column names
curl https://dataflow.piloterr.com/v1/templates/amazon-price-tracking/sample \
  -H "x-api-key: $PILOTERR_API_KEY" -o amazon-price-tracking.csv

# Upload your rows
INPUT=$(curl -s https://dataflow.piloterr.com/v1/inputs -H "x-api-key: $PILOTERR_API_KEY" \
  -F file=@amazon-price-tracking.csv | jq -r .id)

# Create the project
curl https://dataflow.piloterr.com/v1/templates/amazon-price-tracking/projects \
  -H "x-api-key: $PILOTERR_API_KEY" -H "content-type: application/json" \
  -d "{\"input\": {\"type\": \"file\", \"input_id\": \"$INPUT\"}, \"name\": \"Prices – US\"}"
```

The body also takes `mapping` (when your columns have other names), `schedule` (`{"interval": "manual"}` for
none), `alert_channel_ids`, `max_cost_per_run` and `api_key_id`. When the project has a schedule, its first run
starts on its own.

From an AI assistant: `dataflow_list_templates`, `dataflow_get_template_sample`,
`dataflow_create_project_from_template`.
