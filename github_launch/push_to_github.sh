#!/usr/bin/env bash
# ---------------------------------------------------------------------------
# push_to_github.sh
#
# Creates the three repositories and the profile repo on GitHub and pushes the
# local contents. Run this from the github_launch directory.
#
# Prerequisites:
#   1. GitHub CLI installed:  https://cli.github.com
#   2. Authenticated:         gh auth login
#   3. Your GitHub username:  export GH_USER=lrountree
#
# Usage:
#   cd github_launch
#   export GH_USER=lrountree
#   bash push_to_github.sh
# ---------------------------------------------------------------------------

set -euo pipefail

GH_USER="${GH_USER:-lrountree}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if ! command -v gh >/dev/null 2>&1; then
  echo "gh (GitHub CLI) is not installed. See https://cli.github.com" >&2
  exit 1
fi

if ! gh auth status >/dev/null 2>&1; then
  echo "Not logged in to GitHub. Run: gh auth login" >&2
  exit 1
fi

push_repo() {
  local name="$1"
  local dir="$2"
  local desc="$3"

  echo "==> $name"
  cd "$dir"

  if [ ! -d .git ]; then
    git init -q
    git checkout -q -b main 2>/dev/null || git branch -q -M main
  fi

  git add -A
  if ! git diff --cached --quiet; then
    git -c user.name="$GH_USER" -c user.email="${GIT_EMAIL:-$GH_USER@users.noreply.github.com}" \
      commit -q -m "Initial commit"
  fi

  if gh repo view "$GH_USER/$name" >/dev/null 2>&1; then
    echo "    repo exists, pushing"
    git remote remove origin 2>/dev/null || true
    git remote add origin "https://github.com/$GH_USER/$name.git"
    git push -q -u origin main
  else
    gh repo create "$GH_USER/$name" --public --source=. --remote=origin \
      --description "$desc" --push
  fi
}

push_repo "aws-cost-governance-audit" "$SCRIPT_DIR/aws-cost-governance-audit" \
  "Read-only AWS cost and governance audit with estimated monthly savings"

push_repo "terraform-aws-org-baseline" "$SCRIPT_DIR/terraform-aws-org-baseline" \
  "AWS Organizations baseline: org CloudTrail, encrypted log archive, guardrail SCPs"

push_repo "okta-aws-sso-hardening" "$SCRIPT_DIR/okta-aws-sso-hardening" \
  "Runbook and checklist for Okta to AWS SSO federation, MFA and credential hygiene"

# The profile README lives in a repo named exactly after the GitHub username.
if [ -d "$SCRIPT_DIR/profile" ]; then
  echo "==> profile README"
  cd "$SCRIPT_DIR/profile"
  if [ ! -d .git ]; then
    git init -q
    git checkout -q -b main 2>/dev/null || git branch -q -M main
  fi
  git add -A
  if ! git diff --cached --quiet; then
    git -c user.name="$GH_USER" -c user.email="${GIT_EMAIL:-$GH_USER@users.noreply.github.com}" \
      commit -q -m "Add profile README"
  fi
  if gh repo view "$GH_USER/$GH_USER" >/dev/null 2>&1; then
    git remote remove origin 2>/dev/null || true
    git remote add origin "https://github.com/$GH_USER/$GH_USER.git"
    git push -q -u origin main
  else
    gh repo create "$GH_USER/$GH_USER" --public --source=. --remote=origin \
      --description "GitHub profile" --push
  fi
fi

echo
echo "Done. Repositories:"
echo "  https://github.com/$GH_USER/$GH_USER"
echo "  https://github.com/$GH_USER/aws-cost-governance-audit"
echo "  https://github.com/$GH_USER/terraform-aws-org-baseline"
echo "  https://github.com/$GH_USER/okta-aws-sso-hardening"
