# Release compatibility

This component's declared release line is **0.23**. Owner CI checks
the tracked version policy on pull requests, main updates and tag pushes.
Patch versions advance independently and preserve the accepted package contract.

Use the version tag to identify a release and the whole-artifact digest to
verify its bytes. Package contract tests run against the owner build. Preserve
the published artifacts associated with each immutable version tag.
See [Releasing](releasing.md) for the current publication channels.

Spanopticon consumes published component artifacts in its own [release and
qualification flow](https://github.com/hyperme-sh/spanopticon/blob/main/docs/releases.md).

## Test qualification and stable acceptance

`test-<commit>` snapshots and the stable `v0.24.0` release are described in [releasing.md](releasing.md). Automatic package prereleases are not published.

For v0.24.0, the original record gives the release ID, source revision and
whole-artifact digests for the wheel, sdist and release manifest.
[Archived v0.24.0 provenance](https://github.com/hyperme-sh/controlplane-api/blob/8db49046c978d2f1cda94b44a97e42b82a80bb49/releases/accepted/provenance.json)
