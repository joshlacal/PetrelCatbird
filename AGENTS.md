# AGENTS.md

Agent instructions for `PetrelCatbird`.

## Overview

`PetrelCatbird` holds Catbird's private AT Protocol Lexicon overlay corpus (`lexicons/`, 192 JSON schemas) and the deterministic generated projections for **Swift** (`Sources/PetrelCatbird/Generated/`), **Kotlin** (`kotlin/src/main/kotlin/blue/catbird/petrel/generated/`), and **Rust** (`rust/petrel-catbird/src/generated/`).

- **Never hand-edit generated files** under `Sources/PetrelCatbird/Generated/`, `kotlin/.../generated/`, or `rust/petrel-catbird/src/generated/`. Edit `lexicons/**` (or `Petrel/generator/**`) and regenerate.
- **Hand-written support files** live in `Sources/PetrelCatbird/Support/` (`PlaceStreamTypeAliases.swift`, `SpaceBlobLocator.swift`), `Tests/PetrelCatbirdTests/`, `rust/petrel-catbird/src/lib.rs`, `rust/petrel-catbird/tests/`, and `rust/parity/`.

## Canonical `Petrel` Pin

All CI workflows (`ci-gate.yml` covering Swift, Kotlin, Rust, and Codegen freshness, plus `docs-pages.yml`) resolve a single canonical `Petrel` revision from `Package.resolved` via `.github/actions/resolve-petrel-pin` (`Scripts/resolve-petrel-pin.py`), verified against `Package.swift`:

- [Package.swift](Package.swift) sets the allowed minor release. A local checkout uses the sibling `../Petrel` when available. Set `PETREL_LOCAL_INTEGRATION=0` to resolve the published dependency.
- [Package.resolved](Package.resolved) records the exact version and commit. Run `python3 Scripts/resolve-petrel-pin.py` to check both before regenerating. Follow [the pin update and generation instructions](CODEGEN_PROVENANCE.md) when changing the requirement.
- **`rust/petrel-catbird/Cargo.toml`**: `edition = "2024"`, `rust-version = "1.88"`, `unsafe_code = "forbid"`, optional `wasm` feature, path dependencies on `../../../Petrel/rust/{petrel-core,petrel-api}`.
- **`kotlin/settings.gradle.kts`**: JVM 17 Gradle build substituting `blue.catbird:petrel-kotlin` with `includeBuild("../../Petrel/kotlin")` (or `:petrel-kotlin` subproject inside Android).

## Active Lexicon Surface (192 Schemas)

- **`blue.catbird.chat.*` (51 files)**: 44 authenticated HTTP methods, the public `getInviteLinkPreview` query, one subscription, three records, one shared definitions file and the `authFull` permission set. (Legacy `blue.catbird.mlsChat.*` is retired — 0 files.)
- **`blue.catbird.partridge.*` (31 files)**: Partridge E2EE history & mailbox recovery over ATProto Spaces (`#42` cutover replacing retired `blue.catbird.labyrinth.*` — 0 `labyrinth` files remain — plus `#45` Workstream D-1 epoch compaction cut fields and `ownerMessage` v6).
- **`blue.catbird` (2) + `blue.catbird.circle.*` (14) = 16 files**: Public and encrypted Circle Space declarations and endpoints.
- **`blue.catbird.mlsDS.*` (14 files)**: Delivery-service sequencing and federation endpoints (including `#44` P2-5a optional `newSequencerDid` / `newSequencerTerm` reset fields).
- **`blue.catbird.onboarding.*` (5 files)**, **`blue.catbird.intel.*` (3 files)**, **`blue.catbird.push.*` (2 files)**, **`blue.catbird.bskychat.*` (2 files)**.
- **`place.stream.*` (68 files)**: Streamplace livestreaming, chat, broadcast, ingest, metadata, moderation, multistream, muxl, playback, branding, and server schemas.

## Regeneration & Verification

Checkpoint with `jj new` first (`jj` is the sole VCS writer; never run mutating `git` commands). With sibling `../Petrel` checked out at the `Package.resolved` revision and its generator Python 3.12 dependencies installed:

```bash
# 1. Regenerate Swift, Kotlin, and Rust from ../Petrel
(
  cd ../Petrel
  python3 run.py --manifest ../PetrelCatbird/manifests/petrel-catbird.json --language swift
  python3 run.py --manifest ../PetrelCatbird/manifests/petrel-catbird.json --language kotlin
  python3 run.py --manifest ../PetrelCatbird/manifests/petrel-catbird.json --language rust
)

# 2. Format Swift with SwiftFormat 0.64.0 from PetrelCatbird/ root (picks up PetrelCatbird/.swiftformat)
# Note: Petrel core pins SwiftFormat 0.61.1, whereas PetrelCatbird CI pins SwiftFormat 0.64.0!
swiftformat Sources/PetrelCatbird/Generated
```

Do **not** run `rustfmt` or `ktlint` on generated Rust or Kotlin (`rust/petrel-catbird/src/lib.rs` marks `pub mod generated` with `#[rustfmt::skip]`).

### Build & Test Commands

```bash
# Swift (local sibling Petrel or remote URL resolution)
swift test
PETREL_LOCAL_INTEGRATION=0 swift package dump-package

# Kotlin (requires JDK 17 and sibling ../Petrel)
(cd kotlin && ./gradlew test --no-daemon)

# Rust overlay + Jacquard 0.13 parity harness
(cd rust/petrel-catbird && cargo fmt --check && cargo clippy --locked --all-targets -- -D warnings && cargo test --locked)
(cd rust/parity && cargo fmt --check && cargo test --locked)

# Local git hooks (SwiftLint, SwiftFormat 0.64.0, cargo fmt on pre-commit; cargo clippy on pre-push)
brew install lefthook swiftlint
lefthook install

# Manual hook checks (required for jj users since jj does not invoke native git hooks automatically)
lefthook run pre-commit
lefthook run pre-push
```

### Downstream Synchronization

Whenever `lexicons/**` changes, also regenerate the Jacquard 0.13 compatibility types in sibling `catbird-atproto` (`./scripts/regenerate-atproto-types.sh generate` from the workspace root) so `catbird-atproto/src/generated/` stays aligned.
