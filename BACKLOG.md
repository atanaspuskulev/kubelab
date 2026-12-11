# Kubelab — Technical Backlog

## Additional platform support

- [ ] Fedora Atomic / immutable distributions — first priority
  - Investigate rpm-ostree and kernel module requirements.
  - Implement and test installation.
- [ ] Debian
  - Investigate Debian Fast Track repositories.
  - Reuse the existing APT backend.
  - Verify VirtualBox version availability.
- [ ] RHEL
- [ ] Rocky Linux
- [ ] AlmaLinux
- [ ] openSUSE
- [ ] Arch Linux
- [ ] macOS
- [ ] Windows

## VirtualBox integration testing

- [ ] Fresh installation on native Fedora.
- [ ] Upgrade an existing incompatible VirtualBox version.
- [ ] Verify post-installation rediscovery.
- [ ] Verify kernel module functionality.
- [ ] Verify installation idempotency.
- [ ] Test remote provisioning on lab_server.

## Testing improvements

- [ ] Test undefined installed version.
- [ ] Add automated component test execution through GitHub Actions.

## Documentation

- [ ] Document supported platforms and requirements.
- [ ] Document package manager architecture.
- [ ] Document global configuration.
- [ ] Document RPM Fusion configuration and DNF4/DNF5 differences.
- [ ] Document component and integration testing procedures.
