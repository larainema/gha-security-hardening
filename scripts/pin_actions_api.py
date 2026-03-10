#!/usr/bin/env python3
"""Pin GitHub Actions to commit SHAs using GitHub API (no cloning needed)."""

import subprocess
import json
import base64
import re
import sys
import time

MAPPING_FILE = "/tmp/sha_mapping.txt"
BRANCH_NAME = "chore/pin-github-actions-to-sha"
GH_USER = "larainema"
COMMIT_MSG = "chore: pin third-party GitHub Actions to commit SHAs"

PR_BODY = """## Summary

Pin all third-party GitHub Actions to full commit SHAs instead of mutable version tags.

This prevents supply chain attacks where a compromised tag could silently inject malicious code into CI/CD pipelines (similar to the [tj-actions/changed-files incident](https://www.stepsecurity.io/blog/harden-runner-detection-tj-actions-changed-files-action-is-compromised)).

### Changes

- Replace tag-based references (e.g., `@v4`) with full 40-character commit SHA pins
- Add version comments (e.g., `# v4`) for human readability

### Why

- **Immutability**: Git tags can be force-pushed, but commit SHAs cannot be changed
- **Supply chain security**: Prevents tag hijacking attacks
- **Auditability**: Each pinned version is traceable to an exact commit
"""

def load_mapping():
    mapping = {}
    with open(MAPPING_FILE) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            action_tag, sha = line.split('=')
            action, tag = action_tag.rsplit('@', 1)
            mapping[(action, tag)] = sha
    return mapping

def gh_api(path, method="GET", input_data=None):
    cmd = ["gh", "api", path]
    if method != "GET":
        cmd.extend(["-X", method])
    if input_data:
        cmd.extend(["-f", f"message={input_data.get('message', '')}"])
        if 'content' in input_data:
            cmd.extend(["-f", f"content={input_data['content']}"])
        if 'sha' in input_data:
            cmd.extend(["-f", f"sha={input_data['sha']}"])
        if 'branch' in input_data:
            cmd.extend(["-f", f"branch={input_data['branch']}"])
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if result.returncode != 0:
        return None
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError:
        return result.stdout

def gh_cmd(*args):
    result = subprocess.run(["gh"] + list(args), capture_output=True, text=True, timeout=60)
    return result.stdout.strip(), result.returncode

def apply_pinning(content, mapping):
    """Apply SHA pinning to workflow file content. Returns (new_content, changed)."""
    lines = content.split('\n')
    new_lines = []
    changed = False
    
    for line in lines:
        new_line = line
        for (action, tag), sha in mapping.items():
            # Match patterns like:
            # uses: action@tag
            # uses: action@tag # comment
            # uses: 'action@tag'
            # uses: 'action@tag' # comment
            patterns = [
                # Standard: uses: action@tag (optional comment)
                (rf"(uses:\s*){re.escape(action)}@{re.escape(tag)}(\s*#.*)?\s*$",
                 rf"\g<1>{action}@{sha} # {tag}"),
                # Quoted: uses: 'action@tag' (optional comment)
                (rf"(uses:\s*)'{re.escape(action)}@{re.escape(tag)}'(\s*#.*)?\s*$",
                 rf"\g<1>{action}@{sha} # {tag}"),
            ]
            for pattern, replacement in patterns:
                new_line_candidate = re.sub(pattern, replacement, new_line)
                if new_line_candidate != new_line:
                    new_line = new_line_candidate
                    changed = True
                    break
        new_lines.append(new_line)
    
    return '\n'.join(new_lines), changed

def process_repo(repo, mapping):
    print(f"\n{'='*50}")
    print(f"Processing: {repo}")
    print(f"{'='*50}")
    
    # Check for existing PR
    out, _ = gh_cmd("pr", "list", "-R", f"vexxhost/{repo}",
                     "--search", "pin third-party GitHub Actions",
                     "--json", "number,title", "--limit", "5")
    if out and out != "[]":
        prs = json.loads(out)
        for pr in prs:
            if "pin" in pr.get("title", "").lower() and "sha" in pr.get("title", "").lower():
                print(f"  SKIP: PR #{pr['number']} already exists")
                return "skipped_pr_exists"
    
    # Get default branch
    repo_info = gh_api(f"repos/vexxhost/{repo}")
    if not repo_info:
        print(f"  ERROR: Cannot access repo")
        return "error"
    default_branch = repo_info.get("default_branch", "main")
    can_push = repo_info.get("permissions", {}).get("push", False)
    
    # List workflow files
    wf_files = gh_api(f"repos/vexxhost/{repo}/contents/.github/workflows")
    if not wf_files or isinstance(wf_files, str):
        print(f"  SKIP: No workflows")
        return "skipped_no_workflows"
    
    # Check each workflow file for unpinned actions
    files_to_update = {}  # filename -> (new_content, blob_sha)
    
    for wf in wf_files:
        if not wf['name'].endswith(('.yml', '.yaml')):
            continue
        
        file_info = gh_api(f"repos/vexxhost/{repo}/contents/.github/workflows/{wf['name']}")
        if not file_info or 'content' not in file_info:
            continue
        
        content = base64.b64decode(file_info['content']).decode('utf-8')
        new_content, changed = apply_pinning(content, mapping)
        
        if changed:
            files_to_update[wf['name']] = (new_content, file_info['sha'])
    
    if not files_to_update:
        print(f"  SKIP: No unpinned actions found")
        return "skipped_no_changes"
    
    print(f"  Files to update: {', '.join(files_to_update.keys())}")
    
    # Create branch from default branch
    # Get the SHA of the default branch
    ref_info = gh_api(f"repos/vexxhost/{repo}/git/ref/heads/{default_branch}")
    if not ref_info:
        print(f"  ERROR: Cannot get default branch ref")
        return "error"
    base_sha = ref_info['object']['sha']
    
    if can_push:
        target_repo = f"vexxhost/{repo}"
        pr_head = BRANCH_NAME
    else:
        # Fork the repo
        print(f"  Forking repo...")
        gh_cmd("repo", "fork", f"vexxhost/{repo}", "--clone=false")
        time.sleep(3)
        
        # Skip sync - fork is already up to date when just created
        time.sleep(5)
        
        target_repo = f"{GH_USER}/{repo}"
        pr_head = f"{GH_USER}:{BRANCH_NAME}"
    
    # Create branch
    create_ref = subprocess.run(
        ["gh", "api", f"repos/{target_repo}/git/refs", "-X", "POST",
         "-f", f"ref=refs/heads/{BRANCH_NAME}",
         "-f", f"sha={base_sha}"],
        capture_output=True, text=True, timeout=60
    )
    if create_ref.returncode != 0:
        if "Reference already exists" in create_ref.stderr:
            # Delete and recreate
            subprocess.run(
                ["gh", "api", f"repos/{target_repo}/git/refs/heads/{BRANCH_NAME}",
                 "-X", "DELETE"],
                capture_output=True, text=True, timeout=60
            )
            time.sleep(1)
            subprocess.run(
                ["gh", "api", f"repos/{target_repo}/git/refs", "-X", "POST",
                 "-f", f"ref=refs/heads/{BRANCH_NAME}",
                 "-f", f"sha={base_sha}"],
                capture_output=True, text=True, timeout=60
            )
        else:
            print(f"  ERROR creating branch: {create_ref.stderr[:200]}")
            return "error"
    
    # Update files on the branch
    for filename, (new_content, blob_sha) in files_to_update.items():
        encoded = base64.b64encode(new_content.encode('utf-8')).decode('utf-8')
        update_result = subprocess.run(
            ["gh", "api", f"repos/{target_repo}/contents/.github/workflows/{filename}",
             "-X", "PUT",
             "-f", f"message={COMMIT_MSG}",
             "-f", f"content={encoded}",
             "-f", f"sha={blob_sha}",
             "-f", f"branch={BRANCH_NAME}"],
            capture_output=True, text=True, timeout=60
        )
        if update_result.returncode != 0:
            print(f"  ERROR updating {filename}: {update_result.stderr[:200]}")
            return "error"
        print(f"  Updated: {filename}")
    
    # Create PR
    pr_result = subprocess.run(
        ["gh", "pr", "create",
         "-R", f"vexxhost/{repo}",
         "--title", "chore: pin third-party GitHub Actions to commit SHAs",
         "--body", PR_BODY,
         "--head", pr_head],
        capture_output=True, text=True, timeout=60
    )
    if pr_result.returncode != 0:
        print(f"  ERROR creating PR: {pr_result.stderr[:200]}")
        return "error"
    
    pr_url = pr_result.stdout.strip()
    print(f"  PR created: {pr_url}")
    return "created"

def main():
    mapping = load_mapping()
    print(f"Loaded {len(mapping)} action->SHA mappings")
    
    # Get repo list
    if len(sys.argv) > 1:
        repos = sys.argv[1:]
    else:
        with open("/tmp/non_config_unpinned.txt") as f:
            repos = [r.strip() for r in f if r.strip()]
    
    results = {"created": [], "skipped_pr_exists": [], "skipped_no_changes": [],
               "skipped_no_workflows": [], "error": []}
    
    for repo in repos:
        try:
            result = process_repo(repo, mapping)
            results[result].append(repo)
        except Exception as e:
            print(f"  EXCEPTION: {e}")
            results["error"].append(repo)
    
    print(f"\n{'='*50}")
    print("SUMMARY")
    print(f"{'='*50}")
    print(f"PRs created: {len(results['created'])} - {results['created']}")
    print(f"Skipped (PR exists): {len(results['skipped_pr_exists'])} - {results['skipped_pr_exists']}")
    print(f"Skipped (no changes): {len(results['skipped_no_changes'])} - {results['skipped_no_changes']}")
    print(f"Skipped (no workflows): {len(results['skipped_no_workflows'])} - {results['skipped_no_workflows']}")
    print(f"Errors: {len(results['error'])} - {results['error']}")

if __name__ == "__main__":
    main()
