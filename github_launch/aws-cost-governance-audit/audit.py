#!/usr/bin/env python3
"""
aws-cost-governance-audit
=========================

A read-only AWS cost and governance audit.

Scans one or more regions for the most common sources of avoidable spend and
the most common governance gaps, then prints a Markdown report with a rough
estimated monthly savings figure per finding.

This tool NEVER mutates anything. Every API call it makes is a Describe, List
or Get. It is safe to run against a production account with read-only
credentials.

Checks
------
1. Unattached EBS volumes            (paying for storage nobody uses)
2. Unused Elastic IPs                 (flat charge for idle addresses)
3. Old EBS snapshots                  (orphaned backups)
4. gp2 volumes that should be gp3     (gp3 is ~20% cheaper at equal size)
5. Stopped EC2 instances              (still billed for attached EBS)
6. Idle EC2 instances                 (low CPU over a lookback window)
7. Untagged resources                 (blocks cost allocation and ownership)

Usage
-----
    pip install -r requirements.txt
    aws configure --profile audit            # read-only credentials
    python audit.py --profile audit --region us-east-1 us-west-2
    python audit.py --profile audit --region us-east-1 --json --output report.json
    python audit.py --profile audit --region us-east-1 --output report.md

Exit codes
----------
    0  audit completed, no findings
    1  audit completed, findings present
    2  audit could not run (bad credentials, no regions, etc.)
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Iterable

try:
    import boto3
    from botocore.exceptions import BotoCoreError, ClientError
except ImportError:  # pragma: no cover - handled at runtime
    print(
        "boto3 is required. Install it with: pip install -r requirements.txt",
        file=sys.stderr,
    )
    raise SystemExit(2)


# --------------------------------------------------------------------------- #
# Pricing assumptions (us-east-1 on-demand list prices, USD).
# Deliberately conservative; only used for the "estimated monthly" column.
# --------------------------------------------------------------------------- #

PRICE_PER_GB_GP2 = 0.10
PRICE_PER_GB_GP3 = 0.08
PRICE_PER_GB_SNAPSHOT = 0.05
PRICE_EIP_UNUSED = 3.60  # flat monthly charge for an unattached public IPv4

HOURS_PER_MONTH = 730

# Tags every billable resource is expected to carry. Missing any of these is
# reported as a governance finding.
REQUIRED_TAGS = ("Owner", "Environment", "CostCenter")


# --------------------------------------------------------------------------- #
# Data model
# --------------------------------------------------------------------------- #


@dataclass
class Finding:
    check: str
    resource_id: str
    region: str
    detail: str
    est_monthly_usd: float = 0.0
    severity: str = "low"


@dataclass
class AuditResult:
    account_id: str
    generated_at: str
    regions: list[str] = field(default_factory=list)
    findings: list[Finding] = field(default_factory=list)

    @property
    def total_monthly_usd(self) -> float:
        return round(sum(f.est_monthly_usd for f in self.findings), 2)

    def by_severity(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for f in self.findings:
            counts[f.severity] = counts.get(f.severity, 0) + 1
        return counts


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #


def _tags_to_dict(tags: Iterable[dict[str, str]] | None) -> dict[str, str]:
    return {t["Key"]: t["Value"] for t in (tags or [])}


def _missing_tags(tag_dict: dict[str, str]) -> list[str]:
    return [k for k in REQUIRED_TAGS if not tag_dict.get(k)]


def _warn(region: str, exc: Exception) -> None:
    print(f"  ! {region}: {type(exc).__name__}: {exc}", file=sys.stderr)


# --------------------------------------------------------------------------- #
# Checks
# --------------------------------------------------------------------------- #


def check_unattached_volumes(ec2, region: str) -> list[Finding]:
    """EBS volumes in the 'available' state are billed but attached to nothing."""
    findings: list[Finding] = []
    paginator = ec2.get_paginator("describe_volumes")
    for page in paginator.paginate(Filters=[{"Name": "status", "Values": ["available"]}]):
        for vol in page["Volumes"]:
            size = vol.get("Size", 0)
            findings.append(
                Finding(
                    check="unattached-ebs-volume",
                    resource_id=vol["VolumeId"],
                    region=region,
                    detail=f"{size} GiB {vol.get('VolumeType', 'unknown')} volume is unattached",
                    est_monthly_usd=round(size * PRICE_PER_GB_GP2, 2),
                    severity="medium",
                )
            )
    return findings


def check_unused_eips(ec2, region: str) -> list[Finding]:
    """Unassociated Elastic IPs carry a flat hourly charge."""
    findings: list[Finding] = []
    for addr in ec2.describe_addresses().get("Addresses", []):
        if addr.get("AssociationId"):
            continue
        findings.append(
            Finding(
                check="unused-elastic-ip",
                resource_id=addr.get("AllocationId", addr.get("PublicIp", "unknown")),
                region=region,
                detail=f"Elastic IP {addr.get('PublicIp', '?')} is not associated with a resource",
                est_monthly_usd=PRICE_EIP_UNUSED,
                severity="low",
            )
        )
    return findings


def check_old_snapshots(ec2, region: str, snapshot_age_days: int) -> list[Finding]:
    """Snapshots older than N days are flagged as candidates for cleanup."""
    findings: list[Finding] = []
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(days=snapshot_age_days)
    paginator = ec2.get_paginator("describe_snapshots")
    for page in paginator.paginate(OwnerIds=["self"]):
        for snap in page["Snapshots"]:
            start = snap.get("StartTime")
            if start is None or start >= cutoff:
                continue
            size = snap.get("VolumeSize", 0)
            findings.append(
                Finding(
                    check="old-ebs-snapshot",
                    resource_id=snap["SnapshotId"],
                    region=region,
                    detail=f"{size} GiB snapshot is {(now - start).days} days old (threshold {snapshot_age_days})",
                    est_monthly_usd=round(size * PRICE_PER_GB_SNAPSHOT, 2),
                    severity="low",
                )
            )
    return findings


def check_gp2_volumes(ec2, region: str) -> list[Finding]:
    """gp3 is roughly 20% cheaper than gp2 at the same size and is usually a drop-in."""
    findings: list[Finding] = []
    paginator = ec2.get_paginator("describe_volumes")
    for page in paginator.paginate(Filters=[{"Name": "volume-type", "Values": ["gp2"]}]):
        for vol in page["Volumes"]:
            size = vol.get("Size", 0)
            findings.append(
                Finding(
                    check="gp2-volume-migratable-to-gp3",
                    resource_id=vol["VolumeId"],
                    region=region,
                    detail=f"{size} GiB gp2 volume; gp3 is cheaper at the same size",
                    est_monthly_usd=round(size * (PRICE_PER_GB_GP2 - PRICE_PER_GB_GP3), 2),
                    severity="low",
                )
            )
    return findings


def check_instances(
    ec2,
    cloudwatch,
    region: str,
    cpu_threshold: float,
    lookback_days: int,
) -> list[Finding]:
    """Flag stopped instances (EBS still billed) and idle running instances."""
    findings: list[Finding] = []
    paginator = ec2.get_paginator("describe_instances")
    for page in paginator.paginate():
        for reservation in page["Reservations"]:
            for inst in reservation["Instances"]:
                state = inst["State"]["Name"]
                iid = inst["InstanceId"]

                if state == "stopped":
                    est = 0.0
                    for mapping in inst.get("BlockDeviceMappings", []):
                        ebs = mapping.get("Ebs")
                        if not ebs:
                            continue
                        try:
                            vol = ec2.describe_volumes(VolumeIds=[ebs["VolumeId"]])["Volumes"][0]
                            est += vol.get("Size", 0) * PRICE_PER_GB_GP2
                        except (ClientError, BotoCoreError, KeyError, IndexError):
                            continue
                    findings.append(
                        Finding(
                            check="stopped-instance",
                            resource_id=iid,
                            region=region,
                            detail=f"Instance {inst.get('InstanceType', '?')} is stopped; attached EBS still billed",
                            est_monthly_usd=round(est, 2),
                            severity="medium",
                        )
                    )

                elif state == "running":
                    try:
                        end = datetime.now(timezone.utc)
                        start = end - timedelta(days=lookback_days)
                        metrics = cloudwatch.get_metric_statistics(
                            Namespace="AWS/EC2",
                            MetricName="CPUUtilization",
                            Dimensions=[{"Name": "InstanceId", "Value": iid}],
                            StartTime=start,
                            EndTime=end,
                            Period=3600,
                            Statistics=["Average"],
                        )
                        points = metrics.get("Datapoints", [])
                        if points:
                            avg = sum(p["Average"] for p in points) / len(points)
                            if avg < cpu_threshold:
                                findings.append(
                                    Finding(
                                        check="idle-instance",
                                        resource_id=iid,
                                        region=region,
                                        detail=(
                                            f"Average CPU {avg:.1f}% over {lookback_days}d "
                                            f"(threshold {cpu_threshold}%)"
                                        ),
                                        est_monthly_usd=0.0,
                                        severity="medium",
                                    )
                                )
                    except (ClientError, BotoCoreError):
                        pass

                missing = _missing_tags(_tags_to_dict(inst.get("Tags")))
                if missing:
                    findings.append(
                        Finding(
                            check="missing-required-tags",
                            resource_id=iid,
                            region=region,
                            detail="Missing tags: " + ", ".join(missing),
                            est_monthly_usd=0.0,
                            severity="low",
                        )
                    )
    return findings


# --------------------------------------------------------------------------- #
# Rendering
# --------------------------------------------------------------------------- #


def render_markdown(result: AuditResult) -> str:
    lines: list[str] = []
    lines.append("# AWS Cost & Governance Audit")
    lines.append("")
    lines.append(f"- **Account:** `{result.account_id}`")
    lines.append(f"- **Generated:** {result.generated_at}")
    lines.append(f"- **Regions scanned:** {', '.join(result.regions) or 'none'}")
    lines.append(f"- **Findings:** {len(result.findings)}")
    lines.append(f"- **Estimated avoidable spend:** ${result.total_monthly_usd:,.2f} / month")
    lines.append("")

    sev = result.by_severity()
    if sev:
        lines.append("## Findings by severity")
        lines.append("")
        lines.append("| Severity | Count |")
        lines.append("| --- | --- |")
        for level in ("high", "medium", "low"):
            if level in sev:
                lines.append(f"| {level} | {sev[level]} |")
        lines.append("")

    if not result.findings:
        lines.append("No findings. Nothing to clean up.")
        lines.append("")
        return "\n".join(lines)

    lines.append("## Findings")
    lines.append("")
    lines.append("| Check | Resource | Region | Est. $/mo | Severity | Detail |")
    lines.append("| --- | --- | --- | ---: | --- | --- |")
    for f in sorted(result.findings, key=lambda x: (-x.est_monthly_usd, x.check)):
        lines.append(
            f"| {f.check} | `{f.resource_id}` | {f.region} | "
            f"{f.est_monthly_usd:,.2f} | {f.severity} | {f.detail} |"
        )
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append(
        "Estimates use conservative us-east-1 on-demand list prices and are "
        "intended for triage, not for billing reconciliation."
    )
    lines.append("")
    return "\n".join(lines)


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Read-only AWS cost and governance audit.")
    p.add_argument("--profile", default=None, help="AWS CLI profile name")
    p.add_argument(
        "--region",
        nargs="+",
        default=["us-east-1"],
        help="One or more regions to scan (default: us-east-1)",
    )
    p.add_argument("--days", type=int, default=14, help="CPU lookback window in days")
    p.add_argument(
        "--snapshot-age",
        type=int,
        default=90,
        help="Flag snapshots older than this many days",
    )
    p.add_argument(
        "--cpu-threshold",
        type=float,
        default=5.0,
        help="Average CPU %% below which an instance is considered idle",
    )
    p.add_argument("--output", default=None, help="Write the report to this file")
    p.add_argument(
        "--json",
        action="store_true",
        help="Emit JSON instead of Markdown (machine-readable)",
    )
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    try:
        session = boto3.Session(profile_name=args.profile)
        account_id = session.client("sts").get_caller_identity()["Account"]
    except (ClientError, BotoCoreError) as exc:
        print(f"Could not authenticate to AWS: {exc}", file=sys.stderr)
        return 2

    result = AuditResult(
        account_id=account_id,
        generated_at=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        regions=list(args.region),
    )

    for region in args.region:
        print(f"Scanning {region} ...", file=sys.stderr)
        ec2 = session.client("ec2", region_name=region)
        cloudwatch = session.client("cloudwatch", region_name=region)

        checks = (
            ("unattached volumes", lambda: check_unattached_volumes(ec2, region)),
            ("unused elastic IPs", lambda: check_unused_eips(ec2, region)),
            ("old snapshots", lambda: check_old_snapshots(ec2, region, args.snapshot_age)),
            ("gp2 volumes", lambda: check_gp2_volumes(ec2, region)),
            (
                "instances",
                lambda: check_instances(
                    ec2, cloudwatch, region, args.cpu_threshold, args.days
                ),
            ),
        )

        for _label, fn in checks:
            try:
                result.findings.extend(fn())
            except Exception as exc:  # noqa: BLE001 - keep the audit going
                _warn(region, exc)

    if args.json:
        payload = asdict(result)
        payload["total_monthly_usd"] = result.total_monthly_usd
        text = json.dumps(payload, indent=2)
    else:
        text = render_markdown(result)

    if args.output:
        with open(args.output, "w", encoding="utf-8") as fh:
            fh.write(text)
        print(f"Report written to {args.output}", file=sys.stderr)
    else:
        print(text)

    return 1 if result.findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
