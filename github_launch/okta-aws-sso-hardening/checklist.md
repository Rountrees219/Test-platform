# Okta → AWS SSO hardening checklist

Use this as an audit artifact. Each row has a place to record evidence.

## Identity provider

| # | Control | Done | Evidence |
| --- | --- | --- | --- |
| 1 | Okta is the identity provider for AWS IAM Identity Center | [ ] | SAML metadata URL |
| 2 | SAML attribute statements map `RoleSessionName` and `Role` | [ ] | Okta app config screenshot |
| 3 | Okta groups map 1:1 to permission sets | [ ] | Group-to-permission-set table |
| 4 | Sign-on policy requires MFA for the AWS app | [ ] | Okta policy screenshot |
| 5 | SMS is disabled as an MFA factor | [ ] | Okta factor settings |

## Permission sets

| # | Control | Done | Evidence |
| --- | --- | --- | --- |
| 6 | `ReadOnly` assigned by default | [ ] | Identity Center assignment list |
| 7 | `Admin` limited to named individuals with a second approver | [ ] | Approver record |
| 8 | No permission set grants `*:*` except `Admin` | [ ] | Permission set export |
| 9 | Session duration set to 8 hours or less | [ ] | Permission set config |

## Credential hygiene

| # | Control | Done | Evidence |
| --- | --- | --- | --- |
| 10 | No human IAM user has an access key | [ ] | Credential report |
| 11 | No human IAM user has a console password | [ ] | Credential report |
| 12 | Machine identities use roles, not access keys | [ ] | Role inventory |
| 13 | CI/CD uses OIDC federation | [ ] | Pipeline config |
| 14 | Access key age alarm at 90 days | [ ] | CloudWatch alarm |

## Root and break-glass

| # | Control | Done | Evidence |
| --- | --- | --- | --- |
| 15 | Root account has hardware MFA | [ ] | Root MFA screenshot |
| 16 | Root access keys do not exist | [ ] | Root account summary |
| 17 | Root is not used for daily work | [ ] | CloudTrail root activity review |
| 18 | Break-glass procedure documented and tested | [ ] | Test record date |
| 19 | Break-glass credentials stored in a sealed, audited location | [ ] | Storage record |

## Detection

| # | Control | Done | Evidence |
| --- | --- | --- | --- |
| 20 | CloudTrail organization trail is enabled | [ ] | Trail ARN |
| 21 | Alerts on root login, MFA change, key creation | [ ] | Alarm list |
| 22 | SCP denies root user in member accounts | [ ] | SCP attachment |
