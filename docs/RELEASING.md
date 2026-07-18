# Release checklist

Do not publish, push, create a public repository, upload packages, or trigger a release without explicit owner approval.

Before that approval: obtain legal/name review for the working name `daqmx-mcp`; select the real GitHub owner and add verified project URLs; add a private security contact; run Windows NI simulated-device tests; record exact driver/device results in the compatibility matrix; run all CI gates; inspect wheel/sdist; update changelog/date; build in a clean environment; and verify PyPI metadata with `twine check`.

The current release workflow is manual and build-only. A trusted-publishing upload job must be added only after repository/PyPI ownership and approval are established.
