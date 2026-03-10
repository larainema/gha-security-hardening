#!/usr/bin/env python3
"""
Step 4: Add least-privilege permissions to GitHub Actions workflows.
Uses Git tree API to batch all file changes into a single commit per repo.
"""

import json
import subprocess
import sys
import base64
import re
import time
import tempfile

ORG = "vexxhost"
FORK_USER = "larainema"
BRANCH_NAME = "fix/add-least-privilege-permissions"
GIT_AUTHOR = "Dong Ma"
GIT_EMAIL = "dong.ma@vexxhost.com"

NO_PERMS = {
    "ansible-collection-containers": ["bump.yaml"],
    "ansible-collection-kubernetes": ["bump.yaml"],
    "ansible-role-etcd": ["release.yml", "test.yml"],
    "atmosphere": ["manila.yml"],
    "atmosphere-cli": ["ci.yaml"],
    "atmosphere-operator": ["ci.yaml", "lint.yml", "test-e2e.yml", "test.yml"],
    "atmosphere.common": ["linters.yml"],
    "devstack-action": ["with-defaults.yml"],
    "github-actions": ["cargo.yml"],
    "keystone-keycloak-backend": ["test.yml"],
    "keystoneauth-websso": ["test.yml"],
    "magnum-cluster-api": ["bump.yml", "image.yml"],
    "maturin-action": ["test.yml", "update.yml"],
    "metrics-server-operator": ["ci.yml", "lint.yml", "test-e2e.yml", "test.yml"],
    "molecule-kind": ["cleanup.yml"],
    "neutron-policy-server": ["ci.yaml"],
    "openstack-exporter": ["lint.yaml"],
    "ovsinit": ["ci.yaml"],
    "runner-images": [
        "create_pull_request.yml", "merge_pull_request.yml",
        "ubuntu2004.yml", "ubuntu2204.yml",
        "update_github_release.yml", "windows2019.yml", "windows2022.yml"
    ],
    "system-config": ["atmosphere-pricing.yml"],
    "terraform-kubernetes-keycloak": ["test.yml"],
    "terraform-kubernetes-mariadb": ["test.yml"],
    "terraform-kubernetes-mysql-database": ["test.yml"],
    "terraform-kubernetes-mysql-grant": ["test.yml"],
    "terraform-kubernetes-mysql-query": ["test.yml"],
    "terraform-kubernetes-mysql-user": ["test.yml"],
    "terraform-kubernetes-tempest-pushgateway": ["test.yaml"],
    "terraform-provider-uptimerobot": ["release.yml"],
    "vault-plugin-secrets-openstack": ["test.yml"],
}

JOB_LEVEL_ONLY = {
    "ansible-collection-containers": ["pr.yaml"],
    "atmosphere": ["pages.yml"],
    "atmosphere-operator": ["image.yaml"],
    "atmosphere.common": ["conventional-commit.yaml"],
    "capo-image-elements": ["ci.yaml"],
    "docker-libvirtd": ["build.yml"],
    "docker-nova-ssh": ["image.yml"],
    "docker-sushy": ["build.yml"],
    "github-actions": ["image.yml", "nix-image.yaml"],
    "ironic-interfaces": ["ci.yaml"],
    "metrics-server-operator": ["release.yml"],
    "migratekit": ["ci.yaml"],
    "multipathd_exporter": ["image.yaml", "pr.yaml"],
    "openstack-helm": ["pr.yaml"],
}


def run(cmd, check=True):
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if check and result.returncode != 0:
        print(f"  CMD FAILED: {cmd[:200]}", flush=True)
        print(f"  STDERR: {result.stderr[:300]}", flush=True)
        return None
    return result.stdout.strip()


def get_file_content(owner, repo, path, ref=None):
    url = f"repos/{owner}/{repo}/contents/{path}"
    if ref:
        url += f"?ref={ref}"
    result = run(f"gh api '{url}' --jq '.content'", check=False)
    if not result:
        return None
    return base64.b64decode(result).decode('utf-8')


def get_default_branch(repo):
    return run(f"gh api 'repos/{ORG}/{repo}' --jq '.default_branch'")


def has_top_level_permissions(content):
    for line in content.split('\n'):
        if re.match(r'^permissions:', line):
            return True
    return False


def analyze_permissions(content):
    perms = {}
    content_lower = content.lower()

    if ('peter-evans/create-pull-request' in content or
            'step-security/create-pull-request' in content):
        perms['contents'] = 'write'
        perms['pull-requests'] = 'write'

    if 'actions/github-script' in content:
        if 'pulls.' in content:
            perms['pull-requests'] = 'write'
        if 'issues.' in content:
            perms['issues'] = 'write'
        if 'repos.updateRelease' in content or 'repos.createRelease' in content:
            perms['contents'] = 'write'
        if 'repos.getReleaseByTag' in content:
            if 'contents' not in perms:
                perms['contents'] = 'read'

    if ('actions/create-release' in content or
            'softprops/action-gh-release' in content):
        perms['contents'] = 'write'

    if 'peaceiris/actions-gh-pages' in content:
        perms['pages'] = 'write'
        perms['id-token'] = 'write'
    if 'actions/deploy-pages' in content:
        perms['pages'] = 'write'
        perms['id-token'] = 'write'

    if ('docker/login-action' in content or
            'docker/build-push-action' in content):
        perms['packages'] = 'write'

    if 'goreleaser' in content_lower:
        perms['contents'] = 'write'

    if ('release-please' in content_lower or
            'googleapis/release-please-action' in content):
        perms['contents'] = 'write'
        perms['pull-requests'] = 'write'

    if ('delete-merged-branch' in content or
            'delete-branch' in content_lower):
        perms['contents'] = 'write'

    if 'git push' in content:
        perms['contents'] = 'write'

    if not perms:
        return {'contents': 'read'}

    if 'contents' not in perms:
        perms['contents'] = 'read'

    return perms


def format_permissions(perms):
    if perms == {}:
        return ['permissions: {}']
    lines = ['permissions:']
    for k, v in sorted(perms.items()):
        lines.append(f'  {k}: {v}')
    return lines


def add_permissions(content, perms):
    lines = content.split('\n')
    insert_idx = None
    for i, line in enumerate(lines):
        if re.match(r'^jobs:', line):
            insert_idx = i
            break
    if insert_idx is None:
        return None
    perm_lines = format_permissions(perms)
    new_lines = lines[:insert_idx]
    if new_lines and new_lines[-1].strip() != '':
        new_lines.append('')
    new_lines.extend(perm_lines)
    new_lines.append('')
    new_lines.extend(lines[insert_idx:])
    return '\n'.join(new_lines)


def ensure_fork(repo):
    result = run(f"gh api 'repos/{FORK_USER}/{repo}' --jq '.full_name'", check=False)
    if result and f"{FORK_USER}/{repo}" in result:
        return True
    print(f"  Forking {ORG}/{repo}...", flush=True)
    run(f"gh repo fork {ORG}/{repo} --clone=false")
    time.sleep(3)
    return True


def check_existing_pr(repo):
    result = run(
        f"gh pr list -R {ORG}/{repo} --author {FORK_USER} "
        f"--search 'least-privilege permissions' "
        f"--json number --jq '.[].number'"
    )
    if result:
        return result.split('\n')[0]
    return None


def process_repo(repo, no_perm_files, job_level_files):
    print(f"\n{'='*60}", flush=True)
    print(f"Processing: {repo}", flush=True)
    print(f"  No-perm files: {no_perm_files}", flush=True)
    print(f"  Job-level-only files: {job_level_files}", flush=True)

    existing = check_existing_pr(repo)
    if existing:
        print(f"  SKIP: PR #{existing} already exists", flush=True)
        return "skip"

    default_branch = get_default_branch(repo)
    if not default_branch:
        print(f"  ERROR: Could not get default branch", flush=True)
        return "error"

    can_push = run(f"gh api 'repos/{ORG}/{repo}' --jq '.permissions.push'", check=False)
    use_fork = (can_push != "true")

    if use_fork:
        ensure_fork(repo)
        push_owner = FORK_USER
        run(f"gh api -X POST 'repos/{FORK_USER}/{repo}/merge-upstream' "
            f"-f branch={default_branch}", check=False)
        time.sleep(1)
    else:
        push_owner = ORG

    file_changes = []

    for wf_file in no_perm_files:
        path = f".github/workflows/{wf_file}"
        content = get_file_content(ORG, repo, path, ref=default_branch)
        if not content:
            print(f"  SKIP: Could not read {path}", flush=True)
            continue
        if has_top_level_permissions(content):
            print(f"  SKIP: {wf_file} already has top-level permissions", flush=True)
            continue
        perms = analyze_permissions(content)
        new_content = add_permissions(content, perms)
        if not new_content:
            print(f"  SKIP: Could not modify {wf_file}", flush=True)
            continue
        perm_str = ', '.join(f'{k}: {v}' for k, v in sorted(perms.items()))
        file_changes.append((path, new_content, perm_str))
        print(f"  PREPARED: {wf_file} -> {perm_str}", flush=True)

    for wf_file in job_level_files:
        path = f".github/workflows/{wf_file}"
        content = get_file_content(ORG, repo, path, ref=default_branch)
        if not content:
            print(f"  SKIP: Could not read {path}", flush=True)
            continue
        if has_top_level_permissions(content):
            print(f"  SKIP: {wf_file} already has top-level permissions", flush=True)
            continue
        new_content = add_permissions(content, {})
        if not new_content:
            print(f"  SKIP: Could not modify {wf_file}", flush=True)
            continue
        file_changes.append((path, new_content, "permissions: {} (defense-in-depth)"))
        print(f"  PREPARED: {wf_file} -> permissions: {{}}", flush=True)

    if not file_changes:
        print(f"  No changes needed for {repo}", flush=True)
        return "no_changes"

    # Git Data API: create tree + commit
    base_sha = run(
        f"gh api 'repos/{push_owner}/{repo}/git/ref/heads/{default_branch}' "
        f"--jq '.object.sha'"
    )
    if not base_sha:
        print(f"  ERROR: Could not get base SHA", flush=True)
        return "error"

    base_tree = run(
        f"gh api 'repos/{push_owner}/{repo}/git/commits/{base_sha}' "
        f"--jq '.tree.sha'"
    )
    if not base_tree:
        print(f"  ERROR: Could not get base tree", flush=True)
        return "error"

    tree_items = []
    for path, new_content, desc in file_changes:
        content_b64 = base64.b64encode(new_content.encode('utf-8')).decode('utf-8')
        blob_data = json.dumps({"content": content_b64, "encoding": "base64"})
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            f.write(blob_data)
            blob_file = f.name
        blob_result = run(
            f"gh api -X POST 'repos/{push_owner}/{repo}/git/blobs' --input '{blob_file}'"
        )
        if not blob_result:
            print(f"  ERROR: Could not create blob for {path}", flush=True)
            continue
        blob_sha = json.loads(blob_result).get('sha')
        if blob_sha:
            tree_items.append({"path": path, "mode": "100644", "type": "blob", "sha": blob_sha})

    if not tree_items:
        print(f"  ERROR: No blobs created", flush=True)
        return "error"

    tree_data = json.dumps({"base_tree": base_tree, "tree": tree_items})
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        f.write(tree_data)
        tree_file = f.name
    tree_result = run(
        f"gh api -X POST 'repos/{push_owner}/{repo}/git/trees' --input '{tree_file}'"
    )
    if not tree_result:
        print(f"  ERROR: Could not create tree", flush=True)
        return "error"
    new_tree_sha = json.loads(tree_result).get('sha')

    commit_msg = "ci: enforce least-privilege permissions for GitHub Actions workflows"
    commit_data = json.dumps({
        "message": commit_msg,
        "tree": new_tree_sha,
        "parents": [base_sha],
        "author": {"name": GIT_AUTHOR, "email": GIT_EMAIL}
    })
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        f.write(commit_data)
        commit_file = f.name
    commit_result = run(
        f"gh api -X POST 'repos/{push_owner}/{repo}/git/commits' --input '{commit_file}'"
    )
    if not commit_result:
        print(f"  ERROR: Could not create commit", flush=True)
        return "error"
    new_commit_sha = json.loads(commit_result).get('sha')

    create_ref = run(
        f"gh api -X POST 'repos/{push_owner}/{repo}/git/refs' "
        f"-f ref='refs/heads/{BRANCH_NAME}' -f sha='{new_commit_sha}'",
        check=False
    )
    if not create_ref:
        run(
            f"gh api -X PATCH 'repos/{push_owner}/{repo}/git/refs/heads/{BRANCH_NAME}' "
            f"-f sha='{new_commit_sha}' -F force=true"
        )

    files_list = '\n'.join(f'- `{fc[0].split("/")[-1]}`: {fc[2]}' for fc in file_changes)
    pr_body = (
        "## Enforce least-privilege permissions\n\n"
        "This PR adds explicit `permissions` blocks to GitHub Actions workflow files "
        "that currently have no permissions defined, following the principle of least privilege.\n\n"
        "### Changes\n"
        f"{files_list}\n\n"
        "### Why\n"
        "Without explicit permissions, workflows inherit the default token permissions "
        "configured at the repository or organization level. By explicitly declaring "
        "the minimum required permissions, we reduce the blast radius if a workflow "
        "is compromised.\n\n"
        "### References\n"
        "- [GitHub Actions security hardening](https://docs.github.com/en/actions/security-for-github-actions/security-guides/security-hardening-for-github-actions)\n"
        "- [Automatic token authentication permissions](https://docs.github.com/en/actions/security-for-github-actions/security-guides/automatic-token-authentication#permissions-for-the-github_token)\n"
    )

    head = f"{FORK_USER}:{BRANCH_NAME}" if use_fork else BRANCH_NAME
    pr_title = "ci: enforce least-privilege permissions for GitHub Actions workflows"

    with tempfile.NamedTemporaryFile(mode='w', suffix='.md', delete=False) as f:
        f.write(pr_body)
        body_file = f.name

    result = run(
        f"gh pr create -R {ORG}/{repo} "
        f"--head '{head}' "
        f"--base '{default_branch}' "
        f"--title '{pr_title}' "
        f"--body-file '{body_file}'"
    )

    if result:
        print(f"  PR created: {result}", flush=True)
        return "success"
    else:
        print(f"  Failed to create PR", flush=True)
        return "error"


def main():
    if len(sys.argv) > 1:
        target_repos = sys.argv[1:]
    else:
        target_repos = sorted(set(list(NO_PERMS.keys()) + list(JOB_LEVEL_ONLY.keys())))

    results = {"success": [], "skip": [], "error": [], "no_changes": []}

    for repo in target_repos:
        no_perm_files = NO_PERMS.get(repo, [])
        job_level_files = JOB_LEVEL_ONLY.get(repo, [])
        result = process_repo(repo, no_perm_files, job_level_files)
        results[result].append(repo)
        time.sleep(1)

    print(f"\n{'='*60}", flush=True)
    print("SUMMARY", flush=True)
    print(f"{'='*60}", flush=True)
    print(f"  Success: {len(results['success'])} repos - {results['success']}", flush=True)
    print(f"  Skipped: {len(results['skip'])} repos - {results['skip']}", flush=True)
    print(f"  No changes: {len(results['no_changes'])} repos - {results['no_changes']}", flush=True)
    print(f"  Errors: {len(results['error'])} repos - {results['error']}", flush=True)


if __name__ == "__main__":
    main()
