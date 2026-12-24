# Working on this native Horizon mod (SDK format)

> **Build/test is hosted only:** use `ports/tools/gh-slice.sh` (`test/github-actions-<mod>`);
> the workflow runs fmt/clippy/test, package x2 + check/fits + e2e and uploads `hmod-package-<runid>`;
> `mirror` deploys the `.hmod`. Do not run local cargo/build/test/e2e; see `../_shared/github-actions-pipeline.md`.

This port is one flat `.hmod` in the 2026-11-18 SDK layout: `horizon-mod.toml` +
`Cargo.toml` + `src/` + `assets/` + `data/`. `cargo horizon-mod` is the tool
(`new`, `hooks`, `build`, `check`, `fits`), and `.horizon/sdk/` is fetched by the
first such command — never edit or commit it.

Read `README.md`, `horizon-mod.toml` and `notes.md` before editing. Keep this
repository separate from Horizon and horizon-mixins; never modify the pin
checkout or player resources. Do not commit binaries, fetched SDKs or Minecraft
assets beyond the mod's own carried files.

## Commands (run directly in this folder; there is no staged tree any more)

Rules that cost runs (the full list is in `notes.md`, `## Migration to the SDK
format`): the package root may hold only package paths, so no `.rs`/`.toml` may
sit anywhere but `src/`; `side` is the installation side; and a `Cargo.lock` in
the root is packed into the archive.

The port keeps the campaign's rule: gameplay rules live in `src/runtime.rs`
(pure, unit-tested, no `mod_api` types) and everything here is glue.
