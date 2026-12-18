# --------------------------------------------------------------------------- #
# Guardrail SCPs
#
# These are service control policies that deny a small set of actions no
# workload account should ever perform. They are attached to the organization
# root only when var.enable_scp_attachment is true, because attachment requires
# management account credentials.
# --------------------------------------------------------------------------- #

data "aws_iam_policy_document" "deny_root_user" {
  statement {
    sid       = "DenyRootAccountUsage"
    effect    = "Deny"
    actions   = ["*"]
    resources = ["*"]

    condition {
      test     = "StringLike"
      variable = "aws:PrincipalArn"
      values   = ["arn:aws:iam::*:root"]
    }
  }
}

resource "aws_organizations_policy" "deny_root_user" {
  name        = "deny-root-user"
  description = "Prevents use of the root user in member accounts."
  type        = "SERVICE_CONTROL_POLICY"
  content     = data.aws_iam_policy_document.deny_root_user.json
}

data "aws_iam_policy_document" "deny_leave_org" {
  statement {
    sid       = "DenyLeaveOrganization"
    effect    = "Deny"
    actions   = ["organizations:LeaveOrganization"]
    resources = ["*"]
  }
}

resource "aws_organizations_policy" "deny_leave_org" {
  name        = "deny-leave-org"
  description = "Prevents member accounts from removing themselves from the organization."
  type        = "SERVICE_CONTROL_POLICY"
  content     = data.aws_iam_policy_document.deny_leave_org.json
}

data "aws_iam_policy_document" "deny_disable_cloudtrail" {
  statement {
    sid    = "DenyDisableCloudTrail"
    effect = "Deny"
    actions = [
      "cloudtrail:DeleteTrail",
      "cloudtrail:StopLogging",
      "cloudtrail:UpdateTrail",
    ]
    resources = ["*"]
  }
}

resource "aws_organizations_policy" "deny_disable_cloudtrail" {
  name        = "deny-disable-cloudtrail"
  description = "Protects the organization trail from being disabled or deleted."
  type        = "SERVICE_CONTROL_POLICY"
  content     = data.aws_iam_policy_document.deny_disable_cloudtrail.json
}

data "aws_iam_policy_document" "deny_regions_outside_allowlist" {
  statement {
    sid    = "DenyRegionsOutsideAllowlist"
    effect = "Deny"
    actions = [
      "ec2:*",
      "rds:*",
      "s3:*",
      "lambda:*",
      "dynamodb:*",
    ]
    resources = ["*"]

    condition {
      test     = "StringNotEquals"
      variable = "aws:RequestedRegion"
      values   = var.allowed_regions
    }
  }
}

resource "aws_organizations_policy" "deny_regions_outside_allowlist" {
  name        = "deny-regions-outside-allowlist"
  description = "Restricts workloads to an approved set of regions."
  type        = "SERVICE_CONTROL_POLICY"
  content     = data.aws_iam_policy_document.deny_regions_outside_allowlist.json
}

resource "aws_organizations_policy_attachment" "guardrails" {
  for_each = var.enable_scp_attachment ? {
    deny_root_user              = aws_organizations_policy.deny_root_user.id
    deny_leave_org              = aws_organizations_policy.deny_leave_org.id
    deny_disable_cloudtrail     = aws_organizations_policy.deny_disable_cloudtrail.id
    deny_regions_outside_allowlist = aws_organizations_policy.deny_regions_outside_allowlist.id
  } : {}

  policy_id = each.value
  target_id = var.org_id
}
