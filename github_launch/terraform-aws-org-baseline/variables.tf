variable "region" {
  description = "Home region for the trail, log bucket and KMS key."
  type        = string
  default     = "us-east-1"
}

variable "org_id" {
  description = "AWS Organizations ID, e.g. o-abc123def4."
  type        = string
}

variable "trail_name" {
  description = "Name of the organization-wide CloudTrail trail."
  type        = string
  default     = "org-baseline-trail"
}

variable "log_retention_days" {
  description = "Retention for the CloudWatch log group that receives CloudTrail events."
  type        = number
  default     = 365
}

variable "snapshot_retention_days" {
  description = "Days to keep CloudTrail log objects in S3 before expiring."
  type        = number
  default     = 2555
}

variable "kms_deletion_window_days" {
  description = "Waiting period before the CloudTrail KMS key is destroyed."
  type        = number
  default     = 30
}

variable "allowed_regions" {
  description = "Regions the organization is permitted to operate in (used by the region SCP)."
  type        = list(string)
  default     = ["us-east-1", "us-west-2"]
}

variable "enable_scp_attachment" {
  description = "Attach the guardrail SCPs to the organization root. Requires management account credentials."
  type        = bool
  default     = false
}

variable "tags" {
  description = "Tags applied to every resource via the provider default_tags block."
  type        = map(string)
  default = {
    ManagedBy   = "terraform"
    Environment = "shared"
    CostCenter  = "platform"
  }
}
