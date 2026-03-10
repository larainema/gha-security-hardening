#!/bin/bash
# Audit workflow permissions for all vexxhost repos
REPOS_FILE="/tmp/all_repos_with_wf.txt"
OUTPUT="/tmp/permissions_audit.txt"
> "$OUTPUT"

while IFS= read -r repo; do
  # Skip config-* repos
  if [[ "$repo" == config-* ]]; then
    continue
  fi
  
  # Get all workflow files on default branch
  default_branch=$(gh api "repos/vexxhost/$repo" --jq '.default_branch' 2>/dev/null)
  if [ -z "$default_branch" ]; then
    continue
  fi
  
  # List workflow files
  wf_files=$(gh api "repos/vexxhost/$repo/contents/.github/workflows?ref=$default_branch" --jq '.[].name' 2>/dev/null)
  if [ -z "$wf_files" ]; then
    continue
  fi
  
  for wf in $wf_files; do
    # Get raw content
    content=$(gh api "repos/vexxhost/$repo/contents/.github/workflows/$wf?ref=$default_branch" --jq '.content' 2>/dev/null | base64 -d 2>/dev/null)
    if [ -z "$content" ]; then
      continue
    fi
    
    # Check for top-level permissions
    has_top_perms="no"
    if echo "$content" | grep -qE '^permissions:'; then
      has_top_perms="yes"
      # Check what the top-level permissions are
      top_perms=$(echo "$content" | sed -n '/^permissions:/,/^[a-z]/p' | head -10)
    fi
    
    # Check for write-all or broad permissions
    has_write_all="no"
    if echo "$content" | grep -qE 'permissions:\s*write-all'; then
      has_write_all="yes"
    fi
    
    # Check for job-level permissions
    has_job_perms="no"
    if echo "$content" | grep -qE '^\s+permissions:'; then
      has_job_perms="yes"
    fi
    
    echo "REPO:$repo FILE:$wf TOP_PERMS:$has_top_perms JOB_PERMS:$has_job_perms WRITE_ALL:$has_write_all BRANCH:$default_branch" >> "$OUTPUT"
  done
  
  echo "Scanned $repo" >&2
done < "$REPOS_FILE"

echo "=== AUDIT COMPLETE ===" >&2
