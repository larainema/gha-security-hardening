## Step 4: Enforce least-privilege permissions for GitHub Actions workflows

### Summary
Audited all 394 workflow files across 90 non-config repos (excluding LibreChat) for missing or overly-broad `permissions` blocks. Created PRs to add explicit least-privilege `permissions` declarations to all workflows that were missing them.

### Methodology
1. Scanned all workflow files for `permissions:` declarations at both top-level and job-level
2. Identified **44 workflow files** (29 repos) with **no permissions at all** — these inherit default token permissions which is overly broad
3. Identified **16 workflow files** (14 repos) with **job-level permissions only** but no top-level restriction
4. For each workflow, analyzed the actions used (checkout, create-pull-request, docker build-push, goreleaser, github-script, etc.) to determine the **minimal required permissions**
5. Added `permissions:` block before `jobs:` with only the permissions actually needed
6. For workflows with job-level-only permissions, added `permissions: {}` at top level as defense-in-depth

### Permission mappings applied
| Workflow pattern | Permissions assigned |
|---|---|
| CI/lint/test (checkout + run) | `contents: read` |
| Bump workflows (create-pull-request) | `contents: write`, `pull-requests: write` |
| Docker build+push workflows | `packages: write`, `contents: read` |
| GoReleaser release workflows | `contents: write` |
| GitHub Script (PR operations) | `pull-requests: write`, `contents: read/write` |
| Branch cleanup workflows | `contents: write` |
| Job-level only (defense-in-depth) | `permissions: {}` (top-level restriction) |

### Results
**37 PRs created** (60 workflow files modified across 37 repos):

| Repo | PR |
|------|-----|
| ansible-collection-containers | [#98](https://github.com/vexxhost/ansible-collection-containers/pull/98) |
| ansible-collection-kubernetes | [#236](https://github.com/vexxhost/ansible-collection-kubernetes/pull/236) |
| ansible-role-etcd | [#57](https://github.com/vexxhost/ansible-role-etcd/pull/57) |
| atmosphere | [#3743](https://github.com/vexxhost/atmosphere/pull/3743) |
| atmosphere-cli | [#37](https://github.com/vexxhost/atmosphere-cli/pull/37) |
| atmosphere-operator | [#34](https://github.com/vexxhost/atmosphere-operator/pull/34) |
| atmosphere.common | [#110](https://github.com/vexxhost/atmosphere.common/pull/110) |
| capo-image-elements | [#128](https://github.com/vexxhost/capo-image-elements/pull/128) |
| devstack-action | [#3](https://github.com/vexxhost/devstack-action/pull/3) |
| docker-libvirtd | [#49](https://github.com/vexxhost/docker-libvirtd/pull/49) |
| docker-nova-ssh | [#6](https://github.com/vexxhost/docker-nova-ssh/pull/6) |
| docker-sushy | [#8](https://github.com/vexxhost/docker-sushy/pull/8) |
| github-actions | [#43](https://github.com/vexxhost/github-actions/pull/43) |
| ironic-interfaces | [#17](https://github.com/vexxhost/ironic-interfaces/pull/17) |
| keystone-keycloak-backend | [#78](https://github.com/vexxhost/keystone-keycloak-backend/pull/78) |
| keystoneauth-websso | [#56](https://github.com/vexxhost/keystoneauth-websso/pull/56) |
| magnum-cluster-api | [#893](https://github.com/vexxhost/magnum-cluster-api/pull/893) |
| maturin-action | [#6](https://github.com/vexxhost/maturin-action/pull/6) |
| metrics-server-operator | [#5](https://github.com/vexxhost/metrics-server-operator/pull/5) |
| migratekit | [#141](https://github.com/vexxhost/migratekit/pull/141) |
| molecule-kind | [#2](https://github.com/vexxhost/molecule-kind/pull/2) |
| multipathd_exporter | [#79](https://github.com/vexxhost/multipathd_exporter/pull/79) |
| neutron-policy-server | [#13](https://github.com/vexxhost/neutron-policy-server/pull/13) |
| openstack-exporter | [#2](https://github.com/vexxhost/openstack-exporter/pull/2) |
| openstack-helm | [#22](https://github.com/vexxhost/openstack-helm/pull/22) |
| ovsinit | [#16](https://github.com/vexxhost/ovsinit/pull/16) |
| runner-images | [#3](https://github.com/vexxhost/runner-images/pull/3) |
| system-config | [#1173](https://github.com/vexxhost/system-config/pull/1173) |
| terraform-kubernetes-keycloak | [#8](https://github.com/vexxhost/terraform-kubernetes-keycloak/pull/8) |
| terraform-kubernetes-mariadb | [#8](https://github.com/vexxhost/terraform-kubernetes-mariadb/pull/8) |
| terraform-kubernetes-mysql-database | [#8](https://github.com/vexxhost/terraform-kubernetes-mysql-database/pull/8) |
| terraform-kubernetes-mysql-grant | [#8](https://github.com/vexxhost/terraform-kubernetes-mysql-grant/pull/8) |
| terraform-kubernetes-mysql-query | [#7](https://github.com/vexxhost/terraform-kubernetes-mysql-query/pull/7) |
| terraform-kubernetes-mysql-user | [#8](https://github.com/vexxhost/terraform-kubernetes-mysql-user/pull/8) |
| terraform-kubernetes-tempest-pushgateway | [#6](https://github.com/vexxhost/terraform-kubernetes-tempest-pushgateway/pull/6) |
| terraform-provider-uptimerobot | [#31](https://github.com/vexxhost/terraform-provider-uptimerobot/pull/31) |
| vault-plugin-secrets-openstack | [#33](https://github.com/vexxhost/vault-plugin-secrets-openstack/pull/33) |

### Notes
- No workflows had `write-all` or `permissions: write-all` — good baseline
- Workflows using PATs (e.g., `VEXXHOST_BOT_PAT`) are not constrained by the `permissions` block (it only controls `GITHUB_TOKEN`), but adding it is still defense-in-depth best practice
- All changes were batched into a single commit per repo using the Git tree API
- 0 errors across all 37 repos

