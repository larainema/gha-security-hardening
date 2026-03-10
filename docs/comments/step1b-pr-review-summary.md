

Here's a full summary of all StepSecurity PR work done today across vexxhost repos:

---

## StepSecurity PRs — Summary (March 6, 2026)

### ✅ Fixed — All CI Passing

| Repo | StepSecurity PR | Issue | Fix | Fix PR |
|------|----------------|-------|-----|--------|
| **atmosphere** | [#3725](https://github.com/vexxhost/atmosphere/pull/3725) | chart-vendor failure + DCO mismatch | Created patch file for Dockerfile digest pinning; fixed DCO with `--signoff --reset-author` | Same PR |
| **github-actions** | [#42](https://github.com/vexxhost/github-actions/pull/42) | Transient runner failure | Retriggered with empty commit | — |
| **system-config** | [#1171](https://github.com/vexxhost/system-config/pull/1171) | Transient runner failure | Close/reopen to retrigger | — |
| **docker-libvirtd** | [#47](https://github.com/vexxhost/docker-libvirtd/pull/47) | Transient runner failure | Close/reopen to retrigger | — |
| **vault-plugin-secrets-openstack** | [#31](https://github.com/vexxhost/vault-plugin-secrets-openstack/pull/31) | `go-test-coverage` v2.18.0 container image unavailable | Updated to v2.18.3 | [#32](https://github.com/vexxhost/vault-plugin-secrets-openstack/pull/32) |
| **neutron-policy-server** | [#10](https://github.com/vexxhost/neutron-policy-server/pull/10) | `neutron-lib` 3.23.0 removed `ACCESS_READONLY` | Pinned `neutron-lib<3.23.0` | [#11](https://github.com/vexxhost/neutron-policy-server/pull/11) |
| **docker-kubernetes-entrypoint** | [#5](https://github.com/vexxhost/docker-kubernetes-entrypoint/pull/5) | Go 1.23.1 EOL + Depot OIDC fork issue | Updated Go to 1.26.0, pushed from upstream branch | [#7](https://github.com/vexxhost/docker-kubernetes-entrypoint/pull/7) |
| **terraform-kubernetes-tempest-pushgateway** | [#3](https://github.com/vexxhost/terraform-kubernetes-tempest-pushgateway/pull/3) | Go 1.14 EOL, `setup-go@v1` broken on Ubuntu 24.04 | Updated Go to 1.22, actions to modern versions | [#4](https://github.com/vexxhost/terraform-kubernetes-tempest-pushgateway/pull/4) |
| **docker-nova-ssh** | [#3](https://github.com/vexxhost/docker-nova-ssh/pull/3) | Depot OIDC missing `id-token: write` permission | Added `permissions: id-token: write` to test job | [#4](https://github.com/vexxhost/docker-nova-ssh/pull/4) |
| **atmosphere-cli** | [#35](https://github.com/vexxhost/atmosphere-cli/pull/35) | govet error (`*string` with `%q`) + nil pointer dereference | Dereferenced pointer, added nil check | [#36](https://github.com/vexxhost/atmosphere-cli/pull/36) |
| **magnum-cluster-api** | [#891](https://github.com/vexxhost/magnum-cluster-api/pull/891) | Zuul hydrophone test transient failure | Posted `recheck` comment | — |
| **navos** | [#68](https://github.com/vexxhost/navos/pull/68) | golangci-lint v2.10.1 `QF1012` (pre-existing) | Replaced `WriteString(fmt.Sprintf(...))` with `fmt.Fprintf(...)` | [#69](https://github.com/vexxhost/navos/pull/69) |
| **atmosphere.common** | [#109](https://github.com/vexxhost/atmosphere.common/pull/109) | PR title not conventional commit + metal3 transient | Renamed title to `ci: ...`; retriggered metal3 | Same PR |
| **multipathd_exporter** | [#77](https://github.com/vexxhost/multipathd_exporter/pull/77) | PR title not conventional commit | Renamed title to `ci: ...` | Same PR |
| **ansible-collection-containers** | [#97](https://github.com/vexxhost/ansible-collection-containers/pull/97) | PR title not conventional commit | Renamed title to `ci: ...` | Same PR |
| **openstack-helm** | [#21](https://github.com/vexxhost/openstack-helm/pull/21) | PR title not conventional commit | Renamed title to `ci: ...` | Same PR |
| **terraform-kubernetes-mariadb** | [#6](https://github.com/vexxhost/terraform-kubernetes-mariadb/pull/6) | Go 1.20 EOL + missing kind/terraform in CI | Updated Go to 1.22, replaced `cloudposse/github-action-terratest` with explicit steps | [#7](https://github.com/vexxhost/terraform-kubernetes-mariadb/pull/7) |

### ❌ No Write Access

| Repo | StepSecurity PR | Issue |
|------|----------------|-------|
| **network-exporter** | [#3](https://github.com/vexxhost/network-exporter/pull/3) | No write access to repo |
| **migratekit** | [#140](https://github.com/vexxhost/migratekit/pull/140) | No write access to repo |

### 📝 Commented — Pre-existing Issues (Not Fixable in Scope)

| Repo | StepSecurity PR | Issue | Comment |
|------|----------------|-------|---------|
| **docker-sushy** | [#6](https://github.com/vexxhost/docker-sushy/pull/6) | Depot OIDC project not configured for repo | Commented — infrastructure config issue |
| **ansible-role-etcd** | [#54](https://github.com/vexxhost/ansible-role-etcd/pull/54) | `ansible-lint-action` repo deleted + `community.crypto` missing | Commented — test infra broken since 2022 |
| **atmosphere-operator** | [#32](https://github.com/vexxhost/atmosphere-operator/pull/32) | Controller tests `repository cannot be empty` | Commented — pre-existing since Aug 2025 |
| **nix-openstack** | [#10](https://github.com/vexxhost/nix-openstack/pull/10) | FlakeHub auth + stale `flake.lock` | Commented — stale Nix inputs since Oct 2025 |
| **oidc-utils** | [#6](https://github.com/vexxhost/oidc-utils/pull/6) | Okta added new OIDC field + Keycloak TLS cert broken | Was investigating fix (DisallowUnknownFields) |

