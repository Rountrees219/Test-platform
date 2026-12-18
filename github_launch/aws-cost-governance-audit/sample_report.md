# AWS Cost & Governance Audit

- **Account:** `123456789012`
- **Generated:** 2025-01-15 14:22 UTC
- **Regions scanned:** us-east-1, us-west-2
- **Findings:** 9
- **Estimated avoidable spend:** $412.60 / month

## Findings by severity

| Severity | Count |
| --- | --- |
| medium | 4 |
| low | 5 |

## Findings

| Check | Resource | Region | Est. $/mo | Severity | Detail |
| --- | --- | --- | ---: | --- | --- |
| unattached-ebs-volume | `vol-0a1b2c3d4e5f60718` | us-east-1 | 120.00 | medium | 1200 GiB gp2 volume is unattached |
| stopped-instance | `i-0abc123def4567890` | us-east-1 | 80.00 | medium | Instance m5.xlarge is stopped; attached EBS still billed |
| unattached-ebs-volume | `vol-09f8e7d6c5b4a3210` | us-west-2 | 50.00 | medium | 500 GiB gp2 volume is unattached |
| gp2-volume-migratable-to-gp3 | `vol-0deadbeefcafebabe` | us-east-1 | 40.00 | low | 2000 GiB gp2 volume; gp3 is cheaper at the same size |
| old-ebs-snapshot | `snap-0aa11bb22cc33dd44` | us-east-1 | 25.00 | low | 500 GiB snapshot is 214 days old (threshold 90) |
| unused-elastic-ip | `eipalloc-0123456789abcdef0` | us-east-1 | 3.60 | low | Elastic IP 203.0.113.10 is not associated with a resource |
| idle-instance | `i-0idle000000000001` | us-west-2 | 0.00 | medium | Average CPU 1.4% over 14d (threshold 5.0%) |
| missing-required-tags | `i-0abc123def4567890` | us-east-1 | 0.00 | low | Missing tags: Owner, CostCenter |
| missing-required-tags | `i-0idle000000000001` | us-west-2 | 0.00 | low | Missing tags: Environment, CostCenter |

---

Estimates use conservative us-east-1 on-demand list prices and are intended for triage, not for billing reconciliation.
