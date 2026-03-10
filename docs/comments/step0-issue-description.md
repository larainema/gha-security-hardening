## Why we are implementing StepSecurity

A recent automated attack campaign by an autonomous bot called `hackerbot-claw` has demonstrated just how vulnerable GitHub Actions workflows are to exploitation. Over a single week (Feb 21–28, 2026), this bot:

- Targeted repositories belonging to **Microsoft, DataDog, CNCF, and other major open source projects**
- Achieved **arbitrary code execution in at least 4 out of 7 targets**
- **Exfiltrated a GITHUB_TOKEN with write permissions** from `avelino/awesome-go` (140k+ stars)
- Used **5 different exploitation techniques** including poisoned scripts, direct injection, and manipulating AI code reviewers

Full details: https://www.stepsecurity.io/blog/hackerbot-claw-github-actions-exploitation

This is not theoretical — these are real, successful attacks against production repositories. We are now in an era where **AI agents attack other AI agents**, and you cannot defend against automation with manual controls.

## What StepSecurity does for us

[StepSecurity](https://www.stepsecurity.io/) provides automated guardrails for GitHub Actions:

- **Harden-Runner**: Real-time network egress monitoring that detects and blocks unauthorized outbound calls from CI runners — preventing token exfiltration and payload downloads
- **Workflow hardening**: Automated scanning and fixes for vulnerable patterns like `pull_request_target` with untrusted checkouts, unpinned actions, and excessive permissions
- **Supply chain protection**: Pinning actions to full commit SHAs, enforcing least-privilege permissions, and detecting compromised dependencies

StepSecurity already detected and helped mitigate the [tj-actions/changed-files supply chain compromise](https://www.stepsecurity.io/blog/harden-runner-detection-tj-actions-changed-files-action-is-compromised) that affected thousands of repositories. Having this in place will significantly reduce our attack surface.

## Dashboard

The StepSecurity dashboard for our organization is available here:
👉 https://app.stepsecurity.io/github/vexxhost/actions/dashboard

## What needs to happen

We need to roll out StepSecurity across **all VEXXHOST repositories**. This includes:

1. Enabling Harden-Runner on all GitHub Actions workflows
2. Auditing and fixing vulnerable workflow patterns (e.g., `pull_request_target` + untrusted checkout)
3. Pinning all third-party actions to commit SHAs
4. Enforcing least-privilege `permissions` blocks on all workflows
5. Setting up ongoing monitoring and alerts for anomalous CI/CD behavior

I have sent org invites to everyone tagged below.

cc @ricolin @yaguangtang @okozachenko1203 @larainema @fitbeard — **Who can take ownership of driving this initiative across all our repos?** We need someone to lead the rollout, track progress, and ensure full coverage. Please volunteer or suggest how we can divide the work.
