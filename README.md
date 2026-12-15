# Nebulah Link Pro

Nebulah Link Pro is the free, public source edition of Nebulah Link. It combines Neighborhood-class console tools with Game and Title editors, RTE/RTM hubs, recipes, and identity editing. The former Basic repository is archived.

This source is a beta. The host test suite passes, but a new Windows build and real-console acceptance are required before a downloadable executable is published. No checkout, license issuance, or entitlement enforcement is implemented. Console writes remain subject to consent, exact-build checks, recovery holds, read-back verification, rollback, and hardware acceptance.

The app runs locally on a Windows PC with a separately installed, licensed Xbox 360 Neighborhood environment. Phone sessions are limited to status and recovery reads; console data and writes require the bridge PC. See the [user guide](docs/USER_GUIDE.md) for setup and the [repository policy](docs/REPOSITORY_POLICY.md) for release requirements.

The standalone build script targets `Nebulah-Link-Pro.exe`. Bundling does not conceal source. This repository contains source and tests, but excludes console binaries, proprietary SDK files, credentials, and local data. Any future binary release will be reviewed, signed when a signing identity is available, and accompanied by its SHA-256.

This public snapshot was derived from the private Pro repository at `431d5f2`. It starts a new Git history to exclude a previously tracked console binary. The private history is retained in an archived repository.

Source license: GPL-3.0. The bundled Detours files retain their separate MIT notice and license.
