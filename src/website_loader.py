import csv
import io
import boto3
from config import WEBSITE_SOURCE, S3_BUCKET, S3_KEY, AWS_REGION, WEBSITE_CONFIG_TABLE


def load_websites() -> list[dict]:
    if WEBSITE_SOURCE == "dynamodb":
        return _load_from_dynamodb()
    return _load_from_s3()


def _load_from_s3() -> list[dict]:
    s3  = boto3.client("s3", region_name=AWS_REGION)
    obj = s3.get_object(Bucket=S3_BUCKET, Key=S3_KEY)
    return _parse_csv(obj["Body"].read().decode("utf-8"))


def _load_from_dynamodb() -> list[dict]:
    dynamodb = boto3.resource("dynamodb", region_name=AWS_REGION)
    table = dynamodb.Table(WEBSITE_CONFIG_TABLE)  # type: ignore
    resp  = table.scan()
    items = resp.get("Items", [])
    return [
        {
            "name":            item["name"],
            "url":             item["website_url"],
            "expected_status": int(item.get("expected_status", 200)),
        }
        for item in items if item.get("website_url") and item.get("name")
    ]


def _parse_csv(raw_csv: str) -> list[dict]:
    reader   = csv.DictReader(io.StringIO(raw_csv.strip()))
    websites = []

    if not reader.fieldnames:
        raise ValueError("CSV appears empty or has no headers.")

    # Support both 'url' and 'website_url' column names
    fields   = [f.strip().lower() for f in reader.fieldnames]
    url_col  = "website_url" if "website_url" in fields else "url"

    if url_col not in fields or "name" not in fields:
        raise ValueError(
            f"CSV missing required columns. Found: {reader.fieldnames}. "
            f"Required: 'name' and 'url' or 'website_url'"
        )

    for i, row in enumerate(reader, start=2):
        url  = row.get(url_col, "").strip()
        name = row.get("name",  "").strip()

        if not url or not name:
            print(f"[Loader] Skipping row {i} — missing name or url")
            continue
        if not url.startswith("http"):
            print(f"[Loader] Skipping row {i} — invalid URL: {url}")
            continue

        websites.append({
            "name":            name,
            "url":             url,
            "expected_status": int(row.get("expected_status", 200) or 200),
        })

    return websites
