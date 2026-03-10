# Detailed Process Documentation

This document describes the end-to-end process followed to harden GitHub Actions workflows across all vexxhost repositories, as tracked in [vexxhost/cloudops#12](https://github.com/vexxhost/cloudops/issues/12).

## Timeline

- **2026-03-05 to 2026-03-08**: Step 1 — StepSecurity PR triage and CI fixes
- **2026-03-09**: Step 2 — Harden-Runner coverage audit
- **2026-03-09**: Step 3 — SHA pinning of third-party actions
- **2026-03-09**: Step 4 — Least-privilege permissions enforcement
- **2026-03-09**: Step 5 — Vulnerable workflow pattern audit and fixes
- **2026-03-10**: Documentation and repo creation

## Environment

- **GitHub org**: [vexxhost](https://github.com/vexxhost) (152 non-archived repos, 107 with workflows)
- **GitHub user**: [@larainema](https://github.com/larainema)
- **Primary tool**: GitHub CLI (`gh`)
- **Platform**: macOS

---

## Step 1: StepSecurity Bot PR Triage (March 5–8)

### Context

StepSecurity's bot had automatically created 32 PRs across the vexxhost org to add `harden-runner` to workflow files and pin actions to SHAs. Many of these PRs had CI failures that needed manual investigation.

### Process

1. Listed all open StepSecurity PRs:
   ```bash
   gh search prs --owner vexxhost --author step-security-bot --state open
   ```

2. For each PR, checked CI status and diagnosed failures:
   - **Transient failures**: Retriggered with close/reopen or empty commit
   - **Pre-existing bugs**: Created separate fix PRs to resolve underlying issues
   - **Infrastructure issues**: Commented with root cause analysis

3. Created 14 fix PRs across various repos:
   - Go version upgrades (1.14/1.19/1.20 → 1.22/1.26)
   - Deleted action replacements (`ansible-lint-action`, `cloudposse/github-action-terratest`)
   - Code fixes (go vet errors, nil pointer dereferences, missing test dependencies)
   - Permission fixes (`id-token: write` for Depot OIDC)
   - PR title renames for conventional commit checks

### Results

| Category | Count |
|----------|-------|
| Merged | 1 |
| Ready/Fixed/Green | 22 |
| Unfixable (commented) | 6 |
| Skipped (cancelled CI) | 3 |

---

## Step 2: Harden-Runner Coverage Audit (March 9)

### Process

1. Listed all non-archived repos:
   ```bash
   gh repo list vexxhost --no-archived --limit 200 --json name -q '.[].name' | sort
   ```

2. Identified repos with GitHub Actions workflows:
   ```bash
   for repo in $(cat repos.txt); do
     gh api "repos/vexxhost/$repo/contents/.github/workflows" --jq '.[].name' 2>/dev/null && echo "$repo"
   done
   ```

3. Checked each workflow for `step-security/harden-runner` usage

4. Cross-referenced with StepSecurity bot PRs to classify coverage:
   - **Covered**: Already has harden-runner in workflows
   - **Pending**: StepSecurity PR exists but not yet merged
   - **Uncovered**: No harden-runner and no pending PR

### Results

- 60 repos with harden-runner
- 31 repos pending via StepSecurity PRs
- 16 repos uncovered (15 `config-*` repos + `github-actions-openstack`)

The `config-*` repos are Ansible configuration repos with workflows that run on self-hosted runners where harden-runner is less applicable.

---

## Step 3: Pin Third-Party Actions to Commit SHAs (March 9)

### Why

Git tags are mutable — a compromised maintainer or supply chain attack can silently replace a tag's contents. The [tj-actions/changed-files incident](https://www.stepsecurity.io/blog/harden-runner-detection-tj-actions-changed-files-action-is-compromised) demonstrated this in practice. SHA pinning provides immutable references.

### Process

1. **Scanned all repos** for unpinned action references:
   ```bash
   # For each workflow file, find uses: lines with tag references (not 40-char SHAs)
   grep -E 'uses:.*@[^0-9a-f]' *.yml  # simplified
   ```

2. **Built SHA mapping** (`/tmp/sha_mapping.txt`):
   - 49 unique third-party actions identified
   - Each tag resolved to its commit SHA via GitHub API:
     ```bash
     gh api "repos/OWNER/REPO/git/ref/tags/TAG" --jq '.object.sha'
     ```
   - All SHAs verified against the tag they claim to represent

3. **Created PRs** using `scripts/pin_actions_api.py`:
   - Uses GitHub Contents API to read/modify files (no cloning)
   - Preserves version tag as inline comment for readability
   - Example: `uses: action@v1` → `uses: action@abc123...def # v1`

### Script: `pin_actions_api.py`

Key functions:
- `load_mapping()` — reads the action→SHA mapping file
- `apply_pinning(content, mapping)` — regex-based replacement preserving comments
- `process_repo(repo, mapping)` — full pipeline: check existing PRs, create branch, update files, create PR

### Results

13 PRs created across repos with unpinned third-party actions. All remaining repos were already fully pinned (either originally or via StepSecurity PRs).

---

## Step 4: Enforce Least-Privilege Permissions (March 9)

### Why

Without explicit `permissions:` declarations, workflows inherit the default token permissions (which can be `write-all` depending on org/repo settings). Explicitly declaring minimal permissions reduces the blast radius if a workflow is compromised.

### Process

1. **Audited all workflows** using `scripts/audit_permissions.sh`:
   - 394 workflow files scanned across 90 non-config repos
   - Classified each as: has top-level perms, job-level only, or none

2. **Analyzed findings**:
   - 44 workflows with NO permissions (29 repos) — need full analysis
   - 16 workflows with job-level only (14 repos) — need top-level restriction

3. **Determined minimal permissions** per workflow using `scripts/add_permissions.py`:
   - Analyzed action usage patterns to determine required permissions
   - Examples:
     - `actions/checkout` + `run:` → `contents: read`
     - `peter-evans/create-pull-request` → `contents: write` + `pull-requests: write`
     - `docker/build-push-action` → `packages: write` + `contents: read`
     - Job-level only → `permissions: {}` (deny-all at top level)

4. **Created PRs** using Git tree API for atomic multi-file commits:
   - One commit per repo, even when modifying multiple workflow files
   - Used `tempfile` for JSON payloads to avoid shell escaping issues

### Script: `add_permissions.py`

Key functions:
- `analyze_permissions(content)` — determines minimal permissions from action usage
- `add_permissions(content, perms)` — inserts `permissions:` block before `jobs:`
- `process_repo(repo, ...)` — full pipeline using Git tree API (create blobs → tree → commit → ref → PR)

### Results

37 PRs created, 60 workflow files modified, 0 errors.

---

## Step 5: Audit & Fix Vulnerable Workflow Patterns (March 9)

### Why

Certain GitHub Actions patterns are inherently vulnerable to exploitation:
- **Pwn requests**: `pull_request_target` + checkout of fork PR code = arbitrary code execution with write access
- **Expression injection**: Untrusted input (branch names, PR titles) interpolated directly into shell scripts = command injection

### Process

1. **Built vulnerability scanner** (`scripts/audit_vuln_patterns.py`):
   - Scans for 5 categories of vulnerabilities
   - Checks 20+ dangerous GitHub context expressions
   - Multi-line `run:` block parsing

2. **Ran audit** across all repos:
   ```
   CRITICAL: 1  (pwn request)
   HIGH:     4  (expression injection)
   MEDIUM: 184  (no permissions + unpinned actions → Steps 3 & 4)
   LOW:     16  (job-level-only permissions → Step 4)
   INFO:     6  (pull_request_target without checkout → safe)
   ```

3. **Created fix PRs** for all CRITICAL/HIGH findings:

   **CRITICAL — ansible-role-tailscale** (pwn request):
   - Workflow used `pull_request_target` + `checkout@ref: github.event.pull_request.head.sha`
   - Existing mitigation: `environment: E2E` requires manual approval
   - Fix: Added `persist-credentials: false` as defense-in-depth
   - Long-term recommendation: split into two-workflow architecture

   **HIGH — runner-images** (expression injection):
   - `${{ github.event.pull_request.head.ref }}` in PowerShell `Invoke-Expression`
   - Fix: Moved to `env:` block → `$env:PR_BRANCH` in shell

   **HIGH — cluster-api-provider-openstack** (expression injection):
   - `${{ github.head_ref }}` in bash `run:` scripts
   - Fix: Moved to `env:` block → `${HEAD_REF}` in shell

### Scripts

- `audit_vuln_patterns.py` — scanner with 5 check functions
- `fix_vuln_workflows.py` — targeted fixes for each finding, with flexible fallback parsing

### Results

3 fix PRs created, addressing all exploitable vulnerabilities found.

---

## Summary of All PRs Created

| Step | PRs | Description |
|------|-----|-------------|
| Step 1 | 14 | Fix PRs for StepSecurity bot PR CI failures |
| Step 3 | 13 | Pin third-party actions to commit SHAs |
| Step 4 | 37 | Add least-privilege permissions |
| Step 5 | 3 | Fix CRITICAL/HIGH vulnerability patterns |
| **Total** | **67** | |

All PRs were created from the `larainema` GitHub account, using forks for repos without push access and direct branches where possible.
