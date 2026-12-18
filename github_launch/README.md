# GitHub launch kit

Four repositories that back the three sellable offers in the placement plan.
Each one is small enough to read in ten minutes and specific enough that a
hiring manager or client can see the work.

## Contents

| Folder | Repo | What it proves |
| --- | --- | --- |
| `aws-cost-governance-audit/` | `aws-cost-governance-audit` | Real Python tooling against the AWS API, focused on the 90% cost-reduction story |
| `terraform-aws-org-baseline/` | `terraform-aws-org-baseline` | Terraform, Organizations, CloudTrail, KMS, SCPs — the governance story |
| `okta-aws-sso-hardening/` | `okta-aws-sso-hardening` | Okta SSO, MFA, credential hygiene — the identity story |
| `profile/` | `<username>` | The profile README shown at the top of the GitHub profile |

## Publish in about 15 minutes

You need the GitHub CLI (`gh`) installed and logged in. If it is not installed:

```bash
# macOS
brew install gh
# Debian/Ubuntu
sudo apt install gh
```

Then:

```bash
gh auth login

cd github_launch
export GH_USER=lrountree
bash push_to_github.sh
```

The script creates the repos if they do not exist, initializes git if needed,
commits, and pushes. It is safe to run again.

## If you prefer to do it by hand

For each repo folder:

```bash
cd aws-cost-governance-audit
git init -b main
git add -A
git commit -m "Initial commit"
gh repo create lrountree/aws-cost-governance-audit --public --source=. --push
```

For the profile README, the repo name must match the GitHub username exactly:

```bash
cd profile
git init -b main
git add -A
git commit -m "Add profile README"
gh repo create lrountree/lrountree --public --source=. --push
```

## After pushing

1. Open each repo and confirm the README renders.
2. On the profile repo, make sure the README is visible at
   `https://github.com/lrountree`.
3. Add topics to each repo (Settings → Topics): `aws`, `terraform`,
   `cloud-security`, `cost-optimization`, `okta`, `sso`, `fedramp`.
4. Run `python audit.py --profile <readonly-profile> --region us-east-1` once
   against a test account and paste the output into the README as a real
   example. A real report is worth more than the sample.

## One caution

`audit.py` needs `boto3`, which is not installed in the sandbox where this kit
was assembled, so it was syntax-checked but not run against a live account.
Run it once locally before you link to it.
