# GitHub Actions Security Hardening — vexxhost

Scripts, documentation, and process records for the GitHub Actions security hardening initiative across all [vexxhost](https://github.com/vexxhost) repositories.

**Tracking issue**: [vexxhost/cloudops#12](https://github.com/vexxhost/cloudops/issues/12) — *Implement StepSecurity across all VEXXHOST repositories*

## Background

In February 2026, an autonomous bot called `hackerbot-claw` demonstrated real-world exploitation of GitHub Actions workflows against Microsoft, DataDog, CNCF, and other major open-source projects — achieving arbitrary code execution and token exfiltration. This prompted a comprehensive security hardening initiative across all vexxhost repositories.

See the [full incident report](https://www.stepsecurity.io/blog/hackerbot-claw-github-actions-exploitation) and the [StepSecurity dashboard](https://app.stepsecurity.io/github/vexxhost/actions/dashboard).

## Scope

- **152** non-archived repositories in the vexxhost organization
- **107** repositories with GitHub Actions workflows
- **394** workflow files audited

## Steps Completed

| Step | Description | PRs Created | Status |
|------|-------------|-------------|--------|
| [Step 1](#step-1-stepsecurity-pr-triage) | StepSecurity bot PR triage & CI fixes | 14 fix PRs across 32 bot PRs | ✅ Complete |
| [Step 2](#step-2-harden-runner-coverage-audit) | Harden-Runner coverage audit | — (audit only) | ✅ Complete |
| [Step 3](#step-3-pin-third-party-actions-to-commit-shas) | Pin third-party actions to commit SHAs | 13 | ✅ Complete |
| [Step 4](#step-4-enforce-least-privilege-permissions) | Enforce least-privilege permissions | 37 | ✅ Complete |
| [Step 5](#step-5-audit--fix-vulnerable-workflow-patterns) | Audit & fix vulnerable workflow patterns | 3 | ✅ Complete |

**Total: 67 PRs created** (+ 14 fix PRs for Step 1 = 81 PRs)

---

## Step 1: StepSecurity PR Triage

Reviewed and triaged all 32 StepSecurity bot PRs across the vexxhost org. For each PR with CI failures, diagnosed the root cause and either:
- Created a fix PR to resolve pre-existing CI issues
- Retriggered CI for transient failures
- Commented with details for unfixable issues (infrastructure/config problems)

**Results**: 1 merged, 22 ready/fixed/green, 6 unfixable (commented), 3 skipped

→ [Full comment](docs/comments/step1b-pr-review-summary.md)

## Step 2: Harden-Runner Coverage Audit

Audited all 107 repos with workflows for [StepSecurity Harden-Runner](https://github.com/step-security/harden-runner) coverage:

| Status | Count |
|--------|-------|
| ✅ Have harden-runner | 60 |
| ⏳ Pending via StepSecurity PRs | 31 |
| ❌ Not covered | 16 (15 config-* + github-actions-openstack) |

## Step 3: Pin Third-Party Actions to Commit SHAs

Scanned all workflows for unpinned third-party action references (using mutable tags like `v1` instead of immutable commit SHAs). Built a verified SHA mapping of 49 unique actions and created PRs to pin them all.

**Results**: 13 PRs created

→ [Full comment](docs/comments/step3-sha-pinning.md) · [Script](scripts/pin_actions_api.py)

## Step 4: Enforce Least-Privilege Permissions

Audited all 394 workflow files for missing or overly-broad `permissions` blocks. Analyzed each workflow's action usage to determine minimal required permissions and added explicit `permissions:` declarations.

**Results**: 37 PRs created (60 workflow files modified)

→ [Full comment](docs/comments/step4-least-privilege-permissions.md) · [Audit script](scripts/audit_permissions.sh) · [Fix script](scripts/add_permissions.py)

## Step 5: Audit & Fix Vulnerable Workflow Patterns

Built a custom vulnerability scanner checking for 5 categories of GitHub Actions security issues. Found and fixed all CRITICAL and HIGH severity findings:

| Severity | Findings | Status |
|----------|----------|--------|
| 🔴 CRITICAL | 1 (pwn request) | ✅ Fixed |
| 🟠 HIGH | 4 (expression injection) | ✅ Fixed |
| 🟡 MEDIUM | 184 | Addressed by Steps 3 & 4 |
| 🔵 LOW | 16 | Addressed by Step 4 |
| ℹ️ INFO | 6 | Reviewed — safe |

**Results**: 3 fix PRs created

→ [Full comment](docs/comments/step5-vulnerable-patterns.md) · [Audit script](scripts/audit_vuln_patterns.py) · [Fix script](scripts/fix_vuln_workflows.py)

---

## Repository Structure

```
.
├── README.md                          # This file
├── docs/
│   ├── process.md                     # Detailed process documentation
│   └── comments/                      # Issue comments posted to cloudops#12
│       ├── step0-issue-description.md
│       ├── step1a-initial-status.md
│       ├── step1b-pr-review-summary.md
│       ├── step3-sha-pinning.md
│       ├── step4-least-privilege-permissions.md
│       └── step5-vulnerable-patterns.md
└── scripts/
    ├── pin_actions_api.py             # Step 3: SHA pinning via GitHub API
    ├── audit_permissions.sh           # Step 4: Permissions audit scanner
    ├── add_permissions.py             # Step 4: Add least-privilege permissions
    ├── audit_vuln_patterns.py         # Step 5: Vulnerability pattern scanner
    └── fix_vuln_workflows.py          # Step 5: Fix CRITICAL/HIGH vulnerabilities
```

## Tools & Prerequisites

- [GitHub CLI (`gh`)](https://cli.github.com/) — used for all GitHub API operations
- Python 3.8+ — for automation scripts
- Bash — for shell scripts

All scripts use the GitHub API directly (no local cloning needed) and create PRs via forks for repos without push access.

## Author

Dong Ma ([@larainema](https://github.com/larainema)) · dong.ma@vexxhost.com
