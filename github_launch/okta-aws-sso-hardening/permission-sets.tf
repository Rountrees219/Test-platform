# --------------------------------------------------------------------------- #
# Example IAM Identity Center permission sets
#
# These are illustrative. Adjust names, session durations and policies to your
# organization. Requires an IAM Identity Center instance to already exist.
# --------------------------------------------------------------------------- #

data "aws_ssoadmin_instances" "this" {}

locals {
  sso_instance_arn = tolist(data.aws_ssoadmin_instances.this.arns)[0]
  identity_store_id = tolist(data.aws_ssoadmin_instances.this.identity_store_ids)[0]
}

resource "aws_ssoadmin_permission_set" "read_only" {
  name             = "ReadOnly"
  description      = "Read-only access to all resources"
  instance_arn     = local.sso_instance_arn
  session_duration = "PT8H"
}

resource "aws_ssoadmin_managed_policy_attachment" "read_only" {
  instance_arn       = local.sso_instance_arn
  permission_set_arn = aws_ssoadmin_permission_set.read_only.arn
  managed_policy_name = "ReadOnlyAccess"
}

resource "aws_ssoadmin_permission_set" "power_user" {
  name             = "PowerUser"
  description      = "Deploy and manage resources, but not IAM or billing"
  instance_arn     = local.sso_instance_arn
  session_duration = "PT8H"
}

resource "aws_ssoadmin_managed_policy_attachment" "power_user" {
  instance_arn       = local.sso_instance_arn
  permission_set_arn = aws_ssoadmin_permission_set.power_user.arn
  managed_policy_name = "PowerUserAccess"
}

resource "aws_ssoadmin_permission_set" "billing" {
  name             = "Billing"
  description      = "Read-only billing and cost access"
  instance_arn     = local.sso_instance_arn
  session_duration = "PT4H"
}

resource "aws_ssoadmin_managed_policy_attachment" "billing" {
  instance_arn       = local.sso_instance_arn
  permission_set_arn = aws_ssoadmin_permission_set.billing.arn
  managed_policy_name = "AWSBillingReadOnlyAccess"
}

resource "aws_ssoadmin_permission_set" "admin" {
  name             = "Admin"
  description      = "Full administrative access; keep the assignment list small"
  instance_arn     = local.sso_instance_arn
  session_duration = "PT4H"
}

resource "aws_ssoadmin_managed_policy_attachment" "admin" {
  instance_arn       = local.sso_instance_arn
  permission_set_arn = aws_ssoadmin_permission_set.admin.arn
  managed_policy_name = "AdministratorAccess"
}

# Example account assignment: give the ReadOnly set to a group in one account.
# Replace the group ID and account ID with your own.
#
# resource "aws_ssoadmin_account_assignment" "read_only_group" {
#   instance_arn       = local.sso_instance_arn
#   permission_set_arn = aws_ssoadmin_permission_set.read_only.arn
#   principal_id       = "906a1b2c3d4e5f678"
#   principal_type     = "GROUP"
#   target_id          = "123456789012"
#   target_type        = "AWS_ACCOUNT"
# }
