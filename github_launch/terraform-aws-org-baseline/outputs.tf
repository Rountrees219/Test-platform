output "trail_arn" {
  description = "ARN of the organization CloudTrail trail."
  value       = aws_cloudtrail.org.arn
}

output "log_bucket" {
  description = "S3 bucket receiving CloudTrail logs."
  value       = aws_s3_bucket.cloudtrail.id
}

output "kms_key_arn" {
  description = "KMS key used to encrypt CloudTrail logs."
  value       = aws_kms_key.cloudtrail.arn
}

output "log_group_name" {
  description = "CloudWatch log group receiving CloudTrail events."
  value       = aws_cloudwatch_log_group.cloudtrail.name
}

output "scp_policy_ids" {
  description = "IDs of the guardrail SCPs created."
  value = {
    deny_root_user              = aws_organizations_policy.deny_root_user.id
    deny_leave_org              = aws_organizations_policy.deny_leave_org.id
    deny_disable_cloudtrail     = aws_organizations_policy.deny_disable_cloudtrail.id
    deny_regions_outside_allowlist = aws_organizations_policy.deny_regions_outside_allowlist.id
  }
}
