#!/usr/bin/env python3
"""
Audit GitHub Actions workflows for vulnerable patterns:
1. pull_request_target with untrusted checkout (PR head ref)
2. Direct injection of untrusted input into run: scripts (expression injection)
3. Unpinned actions (tag-based, not SHA-pinned) — already handled in step 3
4. Excessive token permissions (write-all, broad permissions)
"""

import json
import base64
import re
import subprocess
import sys


def gh_api(endpoint):
    cmd = ["gh", "api", endpoint]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        return None
    if result.stdout.strip():
        return json.loads(result.stdout)
    return None


# Dangerous GitHub context expressions that can be injection vectors
# These should NEVER appear directly in `run:` blocks
DANGEROUS_CONTEXTS = [
    r'\$\{\{\s*github\.event\.issue\.title',
    r'\$\{\{\s*github\.event\.issue\.body',
    r'\$\{\{\s*github\.event\.comment\.body',
    r'\$\{\{\s*github\.event\.pull_request\.title',
    r'\$\{\{\s*github\.event\.pull_request\.body',
    r'\$\{\{\s*github\.event\.pull_request\.head\.ref',
    r'\$\{\{\s*github\.event\.pull_request\.head\.label',
    r'\$\{\{\s*github\.event\.review\.body',
    r'\$\{\{\s*github\.event\.review_comment\.body',
    r'\$\{\{\s*github\.event\.pages\.\*\.page_name',
    r'\$\{\{\s*github\.event\.commits\.\*\.message',
    r'\$\{\{\s*github\.event\.commits\.\*\.author\.email',
    r'\$\{\{\s*github\.event\.commits\.\*\.author\.name',
    r'\$\{\{\s*github\.event\.head_commit\.message',
    r'\$\{\{\s*github\.event\.head_commit\.author\.email',
    r'\$\{\{\s*github\.event\.head_commit\.author\.name',
    r'\$\{\{\s*github\.event\.discussion\.title',
    r'\$\{\{\s*github\.event\.discussion\.body',
    r'\$\{\{\s*github\.head_ref',
]


def check_pull_request_target_checkout(content, filename):
    """Check for pull_request_target with checkout of PR head (pwn request)."""
    findings = []
    
    # Check if workflow uses pull_request_target
    if not re.search(r'pull_request_target', content):
        return findings
    
    # Check if it checks out the PR head ref (dangerous)
    # Pattern 1: checkout with ref: ${{ github.event.pull_request.head.sha }}
    # Pattern 2: checkout with ref: ${{ github.event.pull_request.head.ref }}
    # Pattern 3: checkout with ref: ${{ github.head_ref }}
    dangerous_checkout_patterns = [
        r'uses:\s*actions/checkout.*\n\s*with:\s*\n\s*ref:\s*\$\{\{\s*github\.event\.pull_request\.head\.(sha|ref)',
        r'uses:\s*actions/checkout.*\n\s*with:\s*\n\s*ref:\s*\$\{\{\s*github\.head_ref',
        r'uses:\s*actions/checkout.*\n\s*with:\s*\n(?:\s+\S.*\n)*?\s*ref:\s*\$\{\{\s*github\.event\.pull_request\.head\.(sha|ref)',
        r'uses:\s*actions/checkout.*\n\s*with:\s*\n(?:\s+\S.*\n)*?\s*ref:\s*\$\{\{\s*github\.head_ref',
    ]
    
    for pattern in dangerous_checkout_patterns:
        if re.search(pattern, content, re.MULTILINE):
            findings.append({
                "type": "CRITICAL",
                "pattern": "pull_request_target_checkout",
                "detail": "Workflow uses pull_request_target and checks out the PR head ref. This allows arbitrary code execution from forks (pwn request vulnerability).",
                "file": filename,
            })
            break
    
    # Even without explicit checkout of PR head, pull_request_target with any
    # run: that references PR data is risky
    if not findings:
        # Check if there's a run: block that uses PR head data
        has_run = bool(re.search(r'run:\s*\|?\s*\n', content) or re.search(r'run:\s*\S', content))
        if has_run:
            findings.append({
                "type": "INFO",
                "pattern": "pull_request_target_usage",
                "detail": "Workflow uses pull_request_target. Verify it does not process untrusted PR code.",
                "file": filename,
            })
    
    return findings


def check_expression_injection(content, filename):
    """Check for script injection via GitHub context expressions in run: blocks."""
    findings = []
    
    # Extract all run: blocks
    # Simple approach: find lines with dangerous expressions
    lines = content.split('\n')
    in_run_block = False
    run_indent = 0
    
    for i, line in enumerate(lines):
        stripped = line.strip()
        
        # Detect start of run: block  
        run_match = re.match(r'^(\s*)(?:-\s+)?run:\s*(.*)', line)
        if run_match:
            indent = len(run_match.group(1))
            rest = run_match.group(2).strip()
            
            if rest.startswith('|'):
                in_run_block = True
                run_indent = indent
            elif rest:
                # Single-line run
                for pattern in DANGEROUS_CONTEXTS:
                    if re.search(pattern, rest, re.IGNORECASE):
                        findings.append({
                            "type": "HIGH",
                            "pattern": "expression_injection",
                            "detail": f"Line {i+1}: Untrusted input directly used in run: script. Expression: {re.search(pattern, rest, re.IGNORECASE).group(0)}",
                            "file": filename,
                        })
            continue
        
        # Inside a multi-line run block
        if in_run_block:
            if stripped == '' or (line.strip() and not line.startswith(' ' * (run_indent + 1)) and not stripped.startswith('#')):
                # Check if we've exited the run block
                if stripped and not line.startswith(' ' * (run_indent + 2)):
                    in_run_block = False
                    continue
            
            for pattern in DANGEROUS_CONTEXTS:
                if re.search(pattern, line, re.IGNORECASE):
                    findings.append({
                        "type": "HIGH",
                        "pattern": "expression_injection",
                        "detail": f"Line {i+1}: Untrusted input directly used in run: script. Expression: {re.search(pattern, line, re.IGNORECASE).group(0)}",
                        "file": filename,
                    })
    
    return findings


def check_excessive_permissions(content, filename):
    """Check for overly broad permissions."""
    findings = []
    
    # Check for write-all
    if re.search(r'permissions:\s*write-all', content):
        findings.append({
            "type": "HIGH",
            "pattern": "write_all_permissions",
            "detail": "Workflow grants write-all permissions to GITHUB_TOKEN.",
            "file": filename,
        })
    
    # Check for no permissions block at all (inherits default)
    has_top_perms = bool(re.search(r'^permissions\s*:', content, re.MULTILINE))
    has_job_perms = bool(re.search(r'^\s+permissions\s*:', content, re.MULTILINE))
    
    if not has_top_perms and not has_job_perms:
        findings.append({
            "type": "MEDIUM",
            "pattern": "no_permissions",
            "detail": "No permissions block — inherits default (potentially broad) token permissions.",
            "file": filename,
        })
    elif not has_top_perms and has_job_perms:
        findings.append({
            "type": "LOW",
            "pattern": "no_top_level_permissions",
            "detail": "Has job-level permissions but no top-level permissions block as safety net.",
            "file": filename,
        })
    
    return findings


def check_unpinned_actions(content, filename):
    """Check for actions not pinned to SHA."""
    findings = []
    
    uses_pattern = re.compile(r'uses:\s*([^@\s]+)@([^\s#]+)')
    
    for match in uses_pattern.finditer(content):
        action = match.group(1)
        version = match.group(2)
        
        # Skip local actions
        if action.startswith('.') or action.startswith('./'):
            continue
        
        # Skip docker:// references
        if action.startswith('docker://'):
            continue
        
        # Check if it's a SHA (40 hex chars)
        if re.match(r'^[0-9a-f]{40}$', version):
            continue
        
        # It's a tag-based reference
        findings.append({
            "type": "MEDIUM",
            "pattern": "unpinned_action",
            "detail": f"Action {action}@{version} is not pinned to a commit SHA.",
            "file": filename,
        })
    
    return findings


def scan_repo(repo_name, skip_librechat=True):
    """Scan all workflows in a repo for vulnerable patterns."""
    if skip_librechat and repo_name == "LibreChat":
        return []
    
    # Get default branch
    repo_data = gh_api(f"repos/vexxhost/{repo_name}")
    if not repo_data:
        return []
    default_branch = repo_data["default_branch"]
    
    # List workflow files
    wf_data = gh_api(f"repos/vexxhost/{repo_name}/contents/.github/workflows?ref={default_branch}")
    if not wf_data:
        return []
    
    wf_files = [f["name"] for f in wf_data if f["name"].endswith((".yml", ".yaml"))]
    
    all_findings = []
    
    for wf_name in wf_files:
        try:
            data = gh_api(f"repos/vexxhost/{repo_name}/contents/.github/workflows/{wf_name}?ref={default_branch}")
            if not data:
                continue
            content = base64.b64decode(data["content"]).decode("utf-8")
        except Exception:
            continue
        
        findings = []
        findings.extend(check_pull_request_target_checkout(content, wf_name))
        findings.extend(check_expression_injection(content, wf_name))
        findings.extend(check_excessive_permissions(content, wf_name))
        findings.extend(check_unpinned_actions(content, wf_name))
        
        for f in findings:
            f["repo"] = repo_name
        
        all_findings.extend(findings)
    
    return all_findings


def main():
    repos_file = "/tmp/all_repos_with_wf.txt"
    
    # Filter: specific repos or all
    target_repos = None
    if len(sys.argv) > 1:
        target_repos = sys.argv[1:]
    
    with open(repos_file) as f:
        repos = [line.strip() for line in f if line.strip()]
    
    if target_repos:
        repos = [r for r in repos if r in target_repos]
    
    # Skip config-* repos
    repos = [r for r in repos if not r.startswith("config-")]
    
    all_findings = []
    
    for i, repo in enumerate(repos):
        print(f"[{i+1}/{len(repos)}] Scanning {repo}...", file=sys.stderr, flush=True)
        findings = scan_repo(repo)
        all_findings.extend(findings)
    
    # Output results grouped by severity
    print("\n" + "=" * 80)
    print("VULNERABILITY AUDIT RESULTS")
    print("=" * 80)
    
    by_severity = {"CRITICAL": [], "HIGH": [], "MEDIUM": [], "LOW": [], "INFO": []}
    for f in all_findings:
        by_severity[f["type"]].append(f)
    
    for severity in ["CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"]:
        items = by_severity[severity]
        if not items:
            continue
        print(f"\n{'='*40}")
        print(f"  {severity} ({len(items)} findings)")
        print(f"{'='*40}")
        for item in items:
            print(f"\n  Repo: {item['repo']}")
            print(f"  File: {item['file']}")
            print(f"  Pattern: {item['pattern']}")
            print(f"  Detail: {item['detail']}")
    
    # Summary
    print(f"\n{'='*80}")
    print("SUMMARY")
    print(f"{'='*80}")
    for severity in ["CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"]:
        count = len(by_severity[severity])
        if count:
            print(f"  {severity}: {count}")
    print(f"  TOTAL: {len(all_findings)}")
    
    # Save to file
    with open("/tmp/vuln_audit_results.json", "w") as f:
        json.dump(all_findings, f, indent=2)
    print(f"\nDetailed results saved to /tmp/vuln_audit_results.json")


if __name__ == "__main__":
    main()
