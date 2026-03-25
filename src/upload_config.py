# upload_config.py  — run this from project root
import boto3
import sys
import os
from botocore.exceptions import ClientError

def upload_websites_csv(bucket_name: str, csv_path: str = "websites.csv", s3_key: str = "config/websites.csv"):
    """Upload websites.csv to S3 with full error reporting."""

    # Validate file exists
    if not os.path.exists(csv_path):
        print(f"❌ File not found: {csv_path}")
        print("   Creating a sample websites.csv for you...")
        with open(csv_path, "w") as f:
            f.write("name,url,expected_status\n")
            f.write("Google,https://www.google.com,200\n")
            f.write("GitHub,https://www.github.com,200\n")
            f.write("Cloudflare,https://www.cloudflare.com,200\n")
        print(f"   ✅ Created {csv_path} — edit it then re-run this script.")

    s3 = boto3.client("s3")

    try:
        # Check bucket exists and is accessible
        s3.head_bucket(Bucket=bucket_name)
        print(f"✅ Bucket accessible: {bucket_name}")
    except ClientError as e:
        code = e.response["Error"]["Code"]
        if code == "404":
            print(f"❌ Bucket does not exist: {bucket_name}")
        elif code == "403":
            print(f"❌ Access denied to bucket: {bucket_name} — check IAM permissions")
        else:
            print(f"❌ Bucket error [{code}]: {e}")
        sys.exit(1)

    try:
        s3.upload_file(
            Filename=csv_path,
            Bucket=bucket_name,
            Key=s3_key,
            ExtraArgs={"ContentType": "text/csv"}
        )
        print(f"✅ Uploaded: {csv_path} → s3://{bucket_name}/{s3_key}")

        # Verify upload by reading back
        obj      = s3.get_object(Bucket=bucket_name, Key=s3_key)
        content  = obj["Body"].read().decode("utf-8")
        lines    = [l for l in content.strip().splitlines() if l.strip()]
        print(f"✅ Verified: {len(lines) - 1} website(s) found in uploaded CSV")
        print("\n--- CSV Content ---")
        print(content)

    except ClientError as e:
        print(f"❌ Upload failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    # Usage: python upload_config.py <bucket-name>
    if len(sys.argv) < 2:
        print("Usage: python upload_config.py <bucket-name> [csv-path] [s3-key]")
        print("Example: python upload_config.py website-monitor-config-123456789")
        sys.exit(1)

    bucket   = sys.argv[1]
    csv_path = sys.argv[2] if len(sys.argv) > 2 else "websites.csv"
    s3_key   = sys.argv[3] if len(sys.argv) > 3 else "config/websites.csv"

    upload_websites_csv(bucket, csv_path, s3_key)
