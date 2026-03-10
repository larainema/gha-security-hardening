## Step 3: Pin all third-party GitHub Actions to commit SHAs

### Summary
Scanned all 107 repos with GitHub Actions workflows for unpinned third-party action references (using tags like `v1`, `v2`, `main` instead of full commit SHAs). Created PRs to pin all third-party actions to their commit SHAs with inline version comments for readability.

### Methodology
1. Scanned all workflow files across 107 repos for action references using tags/branches
2. Excluded first-party actions (`actions/*`, `github/*`) that were already pinned via StepSecurity PRs
3. Built a SHA mapping of 49 unique third-party actions → commit SHAs (all verified via GitHub API)
4. Created a Python script that uses the GitHub API to modify workflow files and create PRs

### Results
**13 PRs created** across repos that had unpinned third-party actions:

| Repo | PR |
|------|-----|
| ansible-role-etcd | [#56](https://github.com/vexxhost/ansible-role-etcd/pull/56) |
| atmosphere | [#3742](https://github.com/vexxhost/atmosphere/pull/3742) |
| devstack-action | [#2](https://github.com/vexxhost/devstack-action/pull/2) |
| docker-nova-ssh | [#5](https://github.com/vexxhost/docker-nova-ssh/pull/5) |
| docker-sushy | [#7](https://github.com/vexxhost/docker-sushy/pull/7) |
| magnum-cluster-api | [#892](https://github.com/vexxhost/magnum-cluster-api/pull/892) |
| metrics-server-operator | [#4](https://github.com/vexxhost/metrics-server-operator/pull/4) |
| navos | [#70](https://github.com/vexxhost/navos/pull/70) |
| neutron-policy-server | [#12](https://github.com/vexxhost/neutron-policy-server/pull/12) |
| nix-openstack | [#11](https://github.com/vexxhost/nix-openstack/pull/11) |
| oidc-utils | [#8](https://github.com/vexxhost/oidc-utils/pull/8) |
| system-config | [#1172](https://github.com/vexxhost/system-config/pull/1172) |
| terraform-kubernetes-tempest-pushgateway | [#5](https://github.com/vexxhost/terraform-kubernetes-tempest-pushgateway/pull/5) |

### Example change
```yaml
# Before
- uses: gofrolist/molecule-action@v2.3.4

# After  
- uses: gofrolist/molecule-action@37ae74e8285e8feeea03e888c232e1e39b236553 # v2.3.4
```

### Notes
- All remaining repos already had their actions fully pinned (either originally or via StepSecurity PRs from Step 1)
- Each SHA was verified against the GitHub API to ensure it matches the expected tag
- Version comments (e.g., `# v2.3.4`) are preserved inline for human readability

