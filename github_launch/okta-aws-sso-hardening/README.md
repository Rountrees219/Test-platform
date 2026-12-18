# okta-aws-sso-hardening

A practical runbook for federating AWS accounts to Okta, enforcing MFA, and
removing long-lived access keys — the work I have done at two companies. It is
written as an implementation guide you can follow top to bottom, plus a
checklist you can hand to an auditor.

## Why this exists

Most AWS breaches do not start with a zero-day. They start with a long-lived
access key sitting in a `.env` file, a root account with no MFA, or a
console login that was never tied to the identity provider. Federating to Okta
and enforcing MFA removes that entire class of risk, and it is usually the
single highest-leverage security change a small cloud team can make.

## What is in this repo

| File | Purpose |
| --- | --- |
| `README.md` | This runbook |
| `checklist.md` | Auditor-facing checklist with evidence columns |
| `permission-sets.tf` | Example IAM Identity Center permission sets |
| `break-glass.md` | Root and emergency access procedure |

## The model

There are two common ways to federate Okta to AWS:

1. **IAM Identity Center (recommended).** Okta is the identity provider, AWS
   Identity Center is the authorization layer. Users get short-lived
   credentials, permission sets map to roles, and there are no IAM users to
   manage.
2. **Direct SAML federation per account.** Okta SAML app per account, IAM role
   with a trust policy for Okta. More moving parts, but works when Identity
   Center is not available.

This runbook assumes Identity Center, and notes where direct SAML differs.

## Step 1 — Decide the permission model

Before touching Okta, write down who needs what. A workable starting point for
a small team:

| Permission set | Who | AWS managed policy |
| --- | --- | --- |
| `ReadOnly` | Everyone by default | `ReadOnlyAccess` |
| `PowerUser` | Engineers who deploy | `PowerUserAccess` |
| `Billing` | Finance | `AWSBillingReadOnlyAccess` |
| `Admin` | Platform leads only | `AdministratorAccess` |

Keep `Admin` small and require a second approver. Everything else should be
scoped to a permission set.

## Step 2 — Configure Okta as the identity provider

1. In Okta, add the **AWS IAM Identity Center** app from the OIN.
2. Set the SAML attribute statements:
   - `https://aws.amazon.com/SAML/Attributes/RoleSessionName` → `user.email`
   - `https://aws.amazon.com/SAML/Attributes/Role` → the Identity Center
     role and provider ARNs (see step 4)
3. Assign the app to the groups that map to your permission sets.
4. Enforce MFA in Okta: **Security → Multifactor → Sign On Policy**, require
   MFA for the AWS app, and prefer WebAuthn or Okta Verify over SMS.

## Step 3 — Enable Identity Center and connect Okta

1. Enable IAM Identity Center in the management account.
2. Under **Settings → Identity source**, choose **External identity provider**
   and download the AWS SAML metadata.
3. Upload that metadata to the Okta app's **Sign On → Advanced Sign-on
   Settings**.
4. Copy the Okta metadata URL into Identity Center and confirm the connection.

## Step 4 — Create permission sets and assignments

Use `permission-sets.tf` as a starting point, or create them in the console.
Then assign each permission set to the matching Okta group and to the accounts
it should reach.

## Step 5 — Migrate users off IAM users and access keys

This is the part that actually reduces risk.

1. Inventory every IAM user with an access key:
   ```bash
   aws iam generate-credential-report
   aws iam get-credential-report --query Content --output text | base64 -d > creds.csv
   ```
2. For each human user, create the Identity Center assignment, then delete the
   IAM user's console password and access keys.
3. For machine identities, replace access keys with IAM roles (EC2 instance
   profiles, ECS task roles, OIDC federation for CI). Do not leave long-lived
   keys on build agents.
4. Set a password policy and an MFA enforcement SCP as a backstop.

## Step 6 — Harden root and break-glass

Follow `break-glass.md`. Short version: root has hardware MFA, root is never
used for daily work, and there is a documented, tested emergency procedure.

## Step 7 — Verify

- Every human has an Identity Center assignment and no IAM user with keys.
- Okta sign-on policy requires MFA for the AWS app.
- CloudTrail shows console logins coming through the federation.
- A test user can assume each permission set and nothing more.

## License

MIT
