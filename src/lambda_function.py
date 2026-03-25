import json
from concurrent.futures import ThreadPoolExecutor, as_completed

from website_loader import load_websites       # ← replaces config.WEBSITES
from checker import check_website
from dynamodb_ops import get_previous_status, save_current_status, save_history
from sns_ops import send_alert


def process_result(result: dict):
    url             = result["website_url"]
    previous_status = get_previous_status(url)
    new_status      = result["status"]
    status_changed  = (previous_status != new_status)

    save_current_status(result)
    save_history(result)

    if status_changed:
        send_alert(result, previous_status)

    return {
        "name":     result["name"],
        "status":   new_status,
        "changed":  status_changed,
        "previous": previous_status,
        "rt_ms":    str(result["response_time"]),
    }


def handler(event, context):
    """AWS Lambda entry point — triggered by EventBridge every N minutes."""

    # Load websites fresh on every invocation — picks up CSV/DynamoDB changes live
    try:
        websites = load_websites()
    except Exception as e:
        print(f"[ERROR] Failed to load websites: {e}")
        return {"statusCode": 500, "body": str(e)}

    print(f"[Monitor] Checking {len(websites)} website(s)...")
    results = []

    with ThreadPoolExecutor(max_workers=min(len(websites), 10)) as executor:
        futures = {executor.submit(check_website, site): site for site in websites}
        for future in as_completed(futures):
            try:
                result  = future.result()
                summary = process_result(result)
                results.append(summary)
                print(
                    f"  [{summary['name']}] {summary['status']} | {summary['rt_ms']}ms"
                    + (" ⚠️  STATUS CHANGED" if summary["changed"] else "")
                )
            except Exception as e:
                site = futures[future]
                print(f"[ERROR] Checking [{site['name']}]: {e}")

    return {
        "statusCode": 200,
        "body": json.dumps({"checked": len(results), "results": results})
    }
