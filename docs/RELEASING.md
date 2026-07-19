# Release checklist

The source repository is public at `BrianDavidCouch/daqmx-mcp`. Do not upload packages, create tags/releases, or enable a publishing job without explicit owner approval.

Before release approval: obtain legal/name review for `daqmx-mcp`; add verified project URLs and a private security contact; run Windows NI simulated-device input/output tests; record exact driver/device results in the compatibility matrix; run all CI gates; inspect wheel/sdist; update changelog/date; build in a clean environment; and verify PyPI metadata with `twine check`.

The current release workflow is manual and build-only. A trusted-publishing upload job must be added only after repository/PyPI ownership and approval are established.
