# 🖥️ Website Uptime Monitor — AWS Serverless

A fully serverless website availability and uptime monitoring system built with
**Python**, **AWS Lambda**, **DynamoDB**, **SNS**, and **S3**. Automatically checks
your websites on a schedule, stores history in DynamoDB, sends email alerts when
status changes, and provides a live HTML dashboard.

---

## 📐 Architecture

```

websites.csv (S3)
│
▼
EventBridge (every 15 min)
│
▼
Lambda: website-uptime-monitor
├── HEAD/GET each website (batched, throttled)
├── DynamoDB: save current status + history
└── SNS: email alert on status change (UP↔DOWN)

Browser → Lambda Function URL → website-uptime-dashboard
└── DynamoDB scan → HTML page

```
![Dashboard](https://pravin-portfolio-manish-useast1.s3.us-east-1.amazonaws.com/dashboard.jpg)
---

## ✨ Features

- ✅ Monitors unlimited websites from an S3 CSV file
- ✅ Detects UP/DOWN status changes and sends email alerts via SNS
- ✅ Stores full check history in DynamoDB with 90-day auto-expiry (TTL)
- ✅ Live HTML dashboard with auto-refresh every 60 seconds
- ✅ Batched + throttled requests — no server overload
- ✅ Uses HEAD requests first (minimal server load), falls back to GET
- ✅ Fully serverless — zero infrastructure to manage
- ✅ One-command deployment via Terraform
- ✅ Pay-per-use pricing — near zero cost for small workloads

---

## 📁 Project Structure

```

website-monitor-lambda/
├── src/
│   ├── lambda_function.py      \# Monitor Lambda handler
│   ├── dashboard_function.py   \# Dashboard Lambda handler
│   ├── checker.py              \# HTTP check logic (HEAD + GET fallback)
│   ├── dynamodb_ops.py         \# DynamoDB read/write operations
│   ├── sns_ops.py              \# SNS email alert logic
│   ├── website_loader.py       \# Load websites from S3 CSV or DynamoDB
│   └── config.py               \# Config from environment variables
├── terraform/
│   ├── main.tf                 \# All AWS infrastructure
│   ├── variables.tf            \# Configurable variables
│   └── outputs.tf              \# Dashboard URL, bucket, SNS ARN
├── websites.csv                \# List of websites to monitor
├── build.sh                    \# Builds Lambda ZIP packages
├── upload_config.py            \# Standalone CSV upload utility
├── requirements.txt            \# Python dependencies
└── README.md

```

---

## 🚀 Installation & Deployment

### Prerequisites

- [Python 3.12+](https://www.python.org/)
- [Terraform >= 1.5](https://developer.hashicorp.com/terraform/downloads)
- [AWS CLI v2](https://aws.amazon.com/cli/) configured with credentials
- AWS IAM user/role with permissions for Lambda, DynamoDB, S3, SNS, IAM, EventBridge

### Step 1 — Clone the Repository

```bash
git clone https://github.com/your-username/website-monitor-lambda.git
cd website-monitor-lambda
```


### Step 2 — Add Your Websites

Edit `websites.csv` with the sites you want to monitor:

```csv
name,website_url,expected_status
Google,https://www.google.com,200
My App,https://myapp.example.com,200
My API,https://api.example.com/health,200
```


### Step 3 — Install Python Dependencies

```bash
pip install -r requirements.txt
```


### Step 4 — Build Lambda ZIP Packages

```bash
# Linux/macOS
chmod +x build.sh && ./build.sh

# Windows PowerShell
bash build.sh
```

This creates `website_monitor.zip` and `dashboard.zip`.

### Step 5 — Deploy with Terraform

```bash
cd terraform
terraform init
terraform apply -var="alert_email=your@email.com"
```

Terraform will create:

- S3 bucket + upload `websites.csv`
- 3 DynamoDB tables (status, history, config)
- 2 Lambda functions (monitor + dashboard)
- SNS topic + email subscription
- EventBridge schedule (every 15 minutes)
- Lambda Function URL for the dashboard
- IAM role with least-privilege policy


### Step 6 — Confirm SNS Email Subscription

Check your inbox for an email from **AWS Notifications** and click
**Confirm subscription** — alerts won't send until confirmed.

### Step 7 — Open Your Dashboard

```bash
terraform output dashboard_url
```

Open the URL in your browser. It auto-refreshes every 60 seconds.

---

## 📋 `websites.csv` Format

| Column | Required | Description |
| :-- | :-- | :-- |
| `name` | ✅ | Display name for the website |
| `website_url` | ✅ | Full URL including `https://` |
| `expected_status` | ✅ | Expected HTTP status code (usually `200`) |

To add/remove websites, edit `websites.csv` and run:

```bash
# Re-upload CSV — takes effect on next Lambda invocation
aws s3 cp websites.csv s3://website-monitor-config-<account-id>/config/websites.csv

# Or re-run terraform apply to upload via Terraform
terraform apply -var="alert_email=your@email.com"
```


---

## ⚙️ Configuration

All settings are controlled via Terraform variables or Lambda environment variables:


| Variable | Default | Description |
| :-- | :-- | :-- |
| `alert_email` | — | Email for SNS uptime alerts |
| `check_interval_minutes` | `15` | How often to check websites |
| `website_source` | `s3` | `s3` or `dynamodb` |
| `s3_key` | `config/websites.csv` | S3 path to CSV file |
| `log_retention_days` | `14` | CloudWatch log retention |
| `lambda_memory` | `256` | Lambda memory in MB |

Lambda environment variables (tunable without redeployment):


| Variable | Default | Description |
| :-- | :-- | :-- |
| `BATCH_SIZE` | `5` | Websites checked per batch |
| `BATCH_DELAY` | `10` | Seconds between batches |
| `MAX_WORKERS` | `2` | Max concurrent HTTP threads |
| `REQUEST_TIMEOUT` | `10` | HTTP request timeout (seconds) |
| `MAX_RETRIES` | `1` | Retries before marking DOWN |


---

## 💰 Estimated Monthly Cost

Based on **100 websites**, checked every **15 minutes** on `us-east-1`:


| Service | Usage | Est. Monthly Cost |
| :-- | :-- | :-- |
| **Lambda** (monitor) | ~2,880 invocations × 300s max × 256MB | ~\$1.20 |
| **Lambda** (dashboard) | ~1,000 views × 1s × 128MB | ~\$0.01 |
| **DynamoDB** (on-demand) | ~415K writes + ~300K reads/month | ~\$0.50 |
| **SNS** | First 1,000 emails free, then \$2/1000 | ~\$0.00 |
| **S3** | < 1MB storage + ~3K GET requests | ~\$0.01 |
| **EventBridge** | First 14M events/month free | ~\$0.00 |
| **CloudWatch Logs** | ~500MB logs/month | ~\$0.25 |
| **Total** |  | **~\$2.00/month** |

> 💡 Costs scale linearly with website count and check frequency.
> Increasing interval to 30 minutes cuts Lambda cost roughly in half.

---

## 🛡️ Best Practices

### Security

- The dashboard Lambda URL is **public** — anyone with the URL can view it.
Add `authorization_type = "AWS_IAM"` in `main.tf` and use AWS Console
or CloudFront + Cognito for authenticated access in production.
- Never commit AWS credentials to Git. Use `aws configure` or IAM roles.
- The Lambda role follows **least-privilege** — only the exact permissions needed.
- S3 bucket has all public access blocked.


### Reliability

- Use `HEAD` requests where possible — they return only status codes,
not full page content, drastically reducing server load.
- Keep `MAX_WORKERS=2` and `BATCH_DELAY=10` to avoid rate-limiting
or overloading your own hosted servers.
- Set `MAX_RETRIES=1` to avoid hammering a down server repeatedly.
- DynamoDB TTL auto-expires history after 90 days — no manual cleanup needed.


### Cost Optimization

- `PAY_PER_REQUEST` billing on DynamoDB means zero cost when idle.
- Increase `check_interval_minutes` to `30` for non-critical sites.
- Set `log_retention_days = 7` to reduce CloudWatch storage cost.
- Lambda `memory_size = 128` is sufficient for the dashboard function.


### Maintenance

- Update `websites.csv` and re-upload to S3 — no Lambda redeployment needed.
- Monitor Lambda errors in CloudWatch Logs:
`/aws/lambda/website-uptime-monitor`
- Run `terraform plan` before every `terraform apply` to preview changes.
- Use S3 bucket versioning (already enabled) to roll back CSV changes.


### Scaling

- Lambda supports up to **1,000 concurrent executions** by default.
- For 1,000+ websites, split into multiple CSV files and deploy
separate Lambda functions per group.
- Enable **DynamoDB auto-scaling** if switching to provisioned capacity mode.

---

## 🔄 Update Websites Without Redeployment

```bash
# Edit websites.csv locally, then upload
aws s3 cp websites.csv s3://website-monitor-config-<account-id>/config/websites.csv

# Changes take effect on the very next Lambda invocation (within 15 minutes)
```


---

## 🧹 Teardown

To destroy all AWS resources:

```bash
cd terraform
terraform destroy -var="alert_email=your@email.com"
```

> ⚠️ This permanently deletes all DynamoDB history data and the S3 bucket.

---

## 🐛 Troubleshooting

| Error | Fix |
| :-- | :-- |
| `NoSuchKey` on S3 | Upload `websites.csv` to S3 manually |
| `AccessDenied` on S3 | Check `s3:GetObject` + `s3:ListBucket` in IAM policy |
| `Forbidden` on dashboard URL | Add `lambda:InvokeFunctionUrl` + `lambda:InvokeFunction` public permissions |
| `ResourceAlreadyExists` log group | Run `terraform import` or delete the log group first |
| `rate(1 minute)` invalid | Use singular: `rate(1 minute)`, plural: `rate(5 minutes)` |
| Git Bash path conversion | Use PowerShell on Windows for Terraform + AWS CLI |
| Server overload | Reduce `MAX_WORKERS`, increase `BATCH_DELAY` and `check_interval_minutes` |


---

## 📜 License

MIT License — free to use, modify, and distribute.

---

## 🙌 Contributing

Pull requests welcome! Please open an issue first to discuss major changes.

