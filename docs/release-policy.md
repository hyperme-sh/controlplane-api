# Release compatibility

This component's declared release line is **0.23**. Owner CI checks
the tracked version policy on pull requests, main updates and tag pushes.
Patch versions advance independently and preserve the accepted package contract.

Keep any candidate metadata, the qualified artifact and its exported contract
tied to the owner build. Preserve immutable published artifacts and record
stable provenance in `releases/accepted`. See [Releasing](releasing.md) for
this repository's current publication channels.

Spanopticon consumes published component artifacts in its own [release and
qualification flow](https://github.com/hyperme-sh/spanopticon/blob/main/docs/releases.md).

## Test qualification and stable acceptance

`test-<commit>` snapshots and the accepted `v0.24.0` record are described in [releasing.md](releasing.md). Automatic package prereleases are not published.
