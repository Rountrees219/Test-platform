# terraform-aws-org-baseline

A Terraform module that stands up the baseline every AWS Organization should
have before a single workload lands in it: an organization-wide CloudTrail
trail, an encrypted and versioned log archive bucket, a CloudWatch log group
for real-time alerting, and a set of guardrail SCPs that deny the actions no
member account should ever be able to take.

## What it creates

- **Organization CloudTrail trail** — multi-region, log-file validation on,
  global service events included, encrypted with a customer-managed KMS key
- **S3 log archive bucket** — public access blocked, versioned, SSE-KMS,
  lifecycle expiry, bucket policy that denies insecure transport
- **CloudWatch log group** — with a retention policy and a delivery role
- **KMS key** — rotating, with a policy that lets CloudTrail encrypt
- **Guardrail SCPs** — deny root user, deny leaving the organization, deny
  disabling CloudTrail, deny regions outside an allowlist

## Usage

```hcl
module "org_baseline" {
  source = "github.com/lrountree/terraform-aws-org-baseline"

  region                    = "us-east-1"
  org_id                    = "o-abc123def4"
  allowed_regions           = ["us-east-1", "us-west-2"]
  enable_scp_attachment     = true
}
```

Then:

```bash
terraform init
terraform plan  -var-file=terraform.tfvars
terraform apply -var-file=terraform.tfvars
```

Copy `terraform.tfvars.example` to `terraform.tfvars` and fill in your
organization ID first.

## Inputs

| Name | Description | Default |
| --- | --- | --- |
| `region` | Home region for trail, bucket and KMS key | `us-east-1` |
| `org_id` | AWS Organizations ID | required |
| `trail_name` | Name of the trail | `org-baseline-trail` |
| `log_retention_days` | CloudWatch log group retention | `365` |
| `snapshot_retention_days` | S3 log object expiry | `2555` |
| `kms_deletion_window_days` | KMS key deletion window | `30` |
| `allowed_regions` | Regions permitted by the region SCP | `["us-east-1","us-west-2"]` |
| `enable_scp_attachment` | Attach guardrail SCPs to the org root | `false` |
| `tags` | Tags applied via provider `default_tags` | see `variables.tf` |

## Outputs

`trail_arn`, `log_bucket`, `kms_key_arn`, `log_group_name`, `scp_policy_ids`.

## Notes

- SCP attachment requires **management account** credentials. Leave
  `enable_scp_attachment = false` if you are applying from a member account and
  attach the policies separately.
- The S3 bucket name is derived from the account ID and region so it is unique
  without a random suffix.
- The region SCP only denies the services listed in `deny_regions_outside_allowlist`.
  Add services to that list as your estate grows.

## License

MIT
