# Break-glass and root access procedure

The goal is simple: root is never used for daily work, but there is a tested,
auditable way to get in when Identity Center is unavailable.

## Standing state

- Root account has **hardware MFA** (not SMS, not TOTP on a phone that can be
  lost with the laptop).
- Root account has **no access keys**.
- Root credentials are stored in a sealed envelope or a password manager that
  requires two approvers to open.
- An SCP denies root usage in member accounts. The management account root is
  the only root that can act.

## When to use it

Only when the identity provider is down, the Identity Center instance is
misconfigured, or you need to change account-level settings that require root
(the account email, the account name, closing the account).

## Procedure

1. **Announce.** Post in the incident channel that break-glass is being used
   and who is doing it. Two people should be aware.
2. **Retrieve.** Open the sealed credential store with a second approver
   present.
3. **Sign in.** Sign in to the AWS console as root for the management account.
   Complete the hardware MFA challenge.
4. **Do the minimum.** Make only the change required to restore normal access.
5. **Rotate.** Change the root password immediately after use. If the hardware
   token was exposed, replace it.
6. **Record.** Write an incident note: who, when, why, what changed, what was
   rotated.
7. **Review.** Confirm the root activity appears in CloudTrail and that the
   alert fired.

## Testing

Test the procedure twice a year. A break-glass plan that has never been
exercised is a plan you do not have. Record the date of the last test in
`checklist.md`.

## Prevention

Most break-glass events are avoidable. Keep at least two Identity Center
administrators, monitor the identity provider, and make sure the recovery
email on the root account is a distribution list that survives any one person
leaving.
