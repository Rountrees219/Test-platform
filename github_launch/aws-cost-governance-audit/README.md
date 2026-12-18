# aws-cost-governance-audit

A read-only AWS cost and governance audit. Point it at one or more regions and it
returns a Markdown (or JSON) report of the most common sources of avoidable spend
and the most common governance gaps, each with a conservative estimated monthly
saving.

It **never mutates anything**. Every API call is a `Describe`, `List` or `Get`.
Safe to run against a production account with read-only credentials.

## What it checks

| Check | Why it matters |
| --- | --- |
| Unattached EBS volumes | You pay for storage that is attached to nothing |
| Unused Elastic IPs | Idle public IPv4 addresses carry a flat monthly charge |
| Old EBS snapshots | Orphaned backups accumulate silently |
| gp2 volumes migratable to gp3 | gp3 is ~20% cheaper at the same size and usually a drop-in |
| Stopped EC2 instances | The instance is free, but attached EBS is still billed |
| Idle EC2 instances | Low average CPU over a lookback window suggests over-provisioning |
| Missing required tags | No `Owner` / `Environment` / `CostCenter` means no cost allocation |

## Install

```bash
git clone https://github.com/lrountree/aws-cost-governance-audit.git
cd aws-cost-governance-audit
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

## Credentials

Create a **read-only** profile. The managed policy `ReadOnlyAccess` is enough.

```bash
aws configure --profile audit
# or use SSO:
aws sso login --profile audit
```

## Run

```bash
# one region, Markdown to stdout
python audit.py --profile audit --region us-east-1

# several regions, write a report file
python audit.py --profile audit --region us-east-1 us-west-2 eu-west-1 --output report.md

# machine-readable, for a pipeline
python audit.py --profile audit --region us-east-1 --json --output report.json

# tune the heuristics
python audit.py --profile audit --region us-east-1 \
  --days 30 --snapshot-age 180 --cpu-threshold 10
```

| Flag | Default | Meaning |
| --- | --- | --- |
| `--profile` | none | AWS CLI profile name |
| `--region` | `us-east-1` | One or more regions to scan |
| `--days` | `14` | CPU lookback window in days |
| `--snapshot-age` | `90` | Flag snapshots older than this many days |
| `--cpu-threshold` | `5.0` | Average CPU % below which an instance is idle |
| `--output` | stdout | Write the report to a file |
| `--json` | off | Emit JSON instead of Markdown |

Exit codes: `0` no findings, `1` findings present, `2` could not run.

## Sample output

See [`sample_report.md`](sample_report.md).

## Notes on the estimates

The dollar figures use conservative us-east-1 on-demand list prices and exist to
**rank** findings, not to reconcile a bill. Adjust the `PRICE_*` constants at the
top of `audit.py` if your rates differ.

## License

MIT
