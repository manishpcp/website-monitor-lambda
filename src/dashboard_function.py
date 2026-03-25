import boto3
import os
from datetime import datetime, timezone
from boto3.dynamodb.conditions import Attr
from botocore.exceptions import ClientError

AWS_REGION    = os.environ.get("AWS_REGION", "us-east-1")
MONITOR_TABLE = os.environ.get("MONITOR_TABLE", "website_monitor_status")

dynamodb     = boto3.resource("dynamodb", region_name=AWS_REGION)
status_table = dynamodb.Table(MONITOR_TABLE)


def get_all_statuses() -> list[dict]:
    items    = []
    last_key = None
    while True:
        kwargs   = {"ExclusiveStartKey": last_key} if last_key else {}
        response = status_table.scan(**kwargs)
        items.extend(response.get("Items", []))
        last_key = response.get("LastEvaluatedKey")
        if not last_key:
            break
    return sorted(items, key=lambda x: (x.get("status", ""), x.get("name", "")))


def render_html(items: list[dict]) -> str:
    total   = len(items)
    up      = sum(1 for i in items if i.get("status") == "UP")
    down    = sum(1 for i in items if i.get("status") == "DOWN")
    unknown = total - up - down
    now     = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    rows = ""
    for item in items:
        status   = item.get("status", "UNKNOWN")
        rt       = item.get("response_time_ms", "—")
        code     = item.get("status_code", "—")
        checked  = item.get("last_checked", "—")
        error    = item.get("error", "None")
        name     = item.get("name", "—")
        url      = item.get("website_url", "#")

        if status == "UP":
            badge    = '<span class="badge up">● UP</span>'
            row_cls  = ""
        elif status == "DOWN":
            badge    = '<span class="badge down">● DOWN</span>'
            row_cls  = ' class="row-down"'
        else:
            badge    = '<span class="badge unknown">● UNKNOWN</span>'
            row_cls  = ""

        error_display = "" if error in ("None", "", None) else f'<br><small class="error-msg">⚠ {error}</small>'

        rows += f"""
        <tr{row_cls}>
          <td><a href="{url}" target="_blank">{name}</a>{error_display}</td>
          <td><small>{url}</small></td>
          <td>{badge}</td>
          <td>{code}</td>
          <td>{rt} ms</td>
          <td><small>{checked}</small></td>
        </tr>"""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta http-equiv="refresh" content="60">
  <title>Website Uptime Dashboard</title>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
      background: #0f1117; color: #e2e8f0; padding: 24px;
    }}
    h1 {{ font-size: 1.6rem; margin-bottom: 4px; }}
    .subtitle {{ color: #64748b; font-size: 0.85rem; margin-bottom: 24px; }}
    .stats {{
      display: flex; gap: 16px; margin-bottom: 24px; flex-wrap: wrap;
    }}
    .stat {{
      background: #1e2130; border-radius: 10px; padding: 16px 24px;
      min-width: 120px; text-align: center;
    }}
    .stat .val {{ font-size: 2rem; font-weight: 700; }}
    .stat .lbl {{ font-size: 0.75rem; color: #94a3b8; margin-top: 4px; }}
    .val.green {{ color: #22c55e; }}
    .val.red   {{ color: #ef4444; }}
    .val.gray  {{ color: #94a3b8; }}
    .val.blue  {{ color: #60a5fa; }}
    table {{
      width: 100%; border-collapse: collapse;
      background: #1e2130; border-radius: 10px; overflow: hidden;
    }}
    th {{
      background: #2d3148; padding: 12px 16px;
      text-align: left; font-size: 0.78rem;
      color: #94a3b8; text-transform: uppercase; letter-spacing: 0.05em;
    }}
    td {{
      padding: 11px 16px; border-bottom: 1px solid #2d3148;
      font-size: 0.85rem; vertical-align: middle;
    }}
    tr:last-child td {{ border-bottom: none; }}
    tr.row-down {{ background: #2a1a1a; }}
    tr:hover td {{ background: #252840; }}
    a {{ color: #60a5fa; text-decoration: none; }}
    a:hover {{ text-decoration: underline; }}
    .badge {{
      display: inline-block; padding: 3px 10px;
      border-radius: 20px; font-size: 0.78rem; font-weight: 600;
    }}
    .badge.up      {{ background: #14532d; color: #22c55e; }}
    .badge.down    {{ background: #450a0a; color: #ef4444; }}
    .badge.unknown {{ background: #1e293b; color: #94a3b8; }}
    .error-msg {{ color: #f87171; }}
    .refresh-note {{
      text-align: right; color: #475569;
      font-size: 0.75rem; margin-bottom: 10px;
    }}
  </style>
</head>
<body>
  <h1>🖥 Website Uptime Dashboard</h1>
  <p class="subtitle">Last refreshed: {now} &nbsp;|&nbsp; Auto-refreshes every 60 seconds</p>

  <div class="stats">
    <div class="stat"><div class="val blue">{total}</div><div class="lbl">Total Sites</div></div>
    <div class="stat"><div class="val green">{up}</div><div class="lbl">Up</div></div>
    <div class="stat"><div class="val red">{down}</div><div class="lbl">Down</div></div>
    <div class="stat"><div class="val gray">{unknown}</div><div class="lbl">Unknown</div></div>
    <div class="stat"><div class="val {'green' if down == 0 else 'red'}">{round((up/total)*100) if total else 0}%</div><div class="lbl">Uptime</div></div>
  </div>

  <div class="refresh-note">⟳ Page auto-refreshes every 60s</div>

  <table>
    <thead>
      <tr>
        <th>Name</th><th>URL</th><th>Status</th>
        <th>HTTP Code</th><th>Response Time</th><th>Last Checked</th>
      </tr>
    </thead>
    <tbody>{rows}</tbody>
  </table>
</body>
</html>"""


def handler(event, context):
    """Lambda Function URL handler — returns HTML dashboard."""
    try:
        items = get_all_statuses()
        html  = render_html(items)
        return {
            "statusCode": 200,
            "headers":    {"Content-Type": "text/html; charset=utf-8"},
            "body":       html
        }
    except ClientError as e:
        return {
            "statusCode": 500,
            "headers":    {"Content-Type": "text/html"},
            "body":       f"<h2>Error loading dashboard: {e}</h2>"
        }
