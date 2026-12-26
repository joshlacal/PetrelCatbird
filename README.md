# PetrelCatbird

PetrelCatbird defines Catbird's private AT Protocol Lexicon overlay schemas (plus `place.stream.*`) and ships deterministic generated client and model bindings for Swift, Kotlin, and Rust on top of `Petrel`. All three languages use [the Petrel revision in Package.resolved](Package.resolved) in CI. Use these bindings for Catbird MLS chat, delivery-service federation, Partridge encrypted message history and mailbox recovery, encrypted Circles, onboarding, community intelligence, and push notifications. Public AT Protocol and Bluesky schemas come from `Petrel`. [Lexicon sources](lexicons/) · [Generator manifest](manifests/petrel-catbird.json) · [Agent instructions](AGENTS.md)

## Choose a binding

| Language | Package / Target | How to use it |
| --- | --- | --- |
| Swift | `PetrelCatbird` ([Package.swift](Package.swift)) | Link `PetrelCatbird` on iOS 18+ or macOS 15+. Import `PetrelCatbird` and call `PetrelCatbirdLexicons.register()` once at startup so overlay records decode inside `ATProtocolUnknown`. Swift Package Manager uses a local `../Petrel` checkout when available. Set `PETREL_LOCAL_INTEGRATION=0` to [resolve the published dependency](CODEGEN_PROVENANCE.md). [Swift API reference](https://joshlacal.github.io/PetrelCatbird/documentation/petrelcatbird/) |
| Kotlin | `blue.catbird:petrel-catbird` ([kotlin/build.gradle.kts](kotlin/build.gradle.kts)) | Targets JVM 17 / Kotlin 2.5 standalone plugin (Kotlin 2.2 API compatibility) and substitutes `blue.catbird:petrel-kotlin` from sibling `../../Petrel/kotlin` via composite build (`includeBuild`) or `:petrel-kotlin` when embedded in Android. Run `cd kotlin && ./gradlew test --no-daemon`. |
| Rust | `petrel-catbird` ([rust/petrel-catbird/Cargo.toml](rust/petrel-catbird/Cargo.toml)) | Rust 2024 edition (`rust-version = "1.88"`, `unsafe_code = "forbid"`, optional `wasm` feature) using `petrel-core` and `petrel-api` from sibling `../../../Petrel/rust/`. [Rust API reference](https://joshlacal.github.io/PetrelCatbird/rust/petrel_catbird/) |

## Active Lexicon inventory (192 schemas)

All active schemas live under [`lexicons/`](lexicons/) (124 `blue.catbird.*` schemas + 68 `place.stream.*` schemas):

| Namespace | Files | Scope & recent contract updates |
| --- | ---: | --- |
| `blue.catbird.chat.*` | 51 | Live E2EE MLS chat API: 44 authenticated HTTP methods, the public `getInviteLinkPreview` query, one subscription, three records, one definition file and the `authFull` permission set (superseding retired `blue.catbird.mlsChat.*`) |
| `blue.catbird.partridge.*` | 31 | Partridge E2EE message history & mailbox recovery over ATProto Spaces (`#42` cutover replacing retired `blue.catbird.labyrinth.*`, plus `#45` Workstream D-1 epoch compaction cut fields and `ownerMessage` v6) |
| `blue.catbird` + `blue.catbird.circle.*` | 16 | Public and encrypted Circle Space declarations (`2` in `blue.catbird`) and Circle key/post/feed/moderation endpoints (`14` in `blue.catbird.circle`) |
| `blue.catbird.mlsDS.*` | 14 | Sequencing delivery-service & federation RPCs (including `#44` P2-5a optional `newSequencerDid` / `newSequencerTerm` reset fields) |
| `blue.catbird.onboarding.*` | 5 | Onboarding catalog, calibration swipes, timeline preview, and bundle solver |
| `blue.catbird.intel.*` | 3 | Community intelligence definitions and community directory queries |
| `blue.catbird.push.*` | 2 | Encrypted push registration and `deliver` wake payloads (`deviceAdded`) |
| `blue.catbird.bskychat.*` | 2 | Bluesky DM push heartbeat and mute status helpers |
| `place.stream.*` | 68 | Livestream, broadcast, chat, ingest, metadata, moderation, multistream, muxl, playback, branding, and server schemas |

Both `blue.catbird.labyrinth.*` and `blue.catbird.mlsChat.*` are retired and have zero active files in `lexicons/`.

## Change a schema

Edit the JSON schema under `lexicons/`, checkpoint with `jj new`, and regenerate Swift, Kotlin, and Rust from the sibling `Petrel/` checkout (at the `Package.resolved` revision) followed by SwiftFormat **0.64.0** from `PetrelCatbird/`. CI (`codegen.yml`) enforces zero diff across all three generated directories. [Generation history and exact commands](CODEGEN_PROVENANCE.md)

The Jacquard 0.13 compatibility surface in `catbird-atproto` uses a separate generator (`mls-codegen` + `Scripts/regenerate.py`). Run `./scripts/regenerate-atproto-types.sh generate` from the workspace root whenever `lexicons/` changes. [Jacquard generation guide](https://github.com/joshlacal/catbird-atproto/blob/main/CODEGEN_PROVENANCE.md) · [B2 Jacquard parity harness](rust/parity/README.md)

## Local lint & hooks

Install `lefthook`, `swiftlint`, and SwiftFormat **0.64.0** once to run the Swift and Rust CI gates locally:

```sh
brew install lefthook swiftlint
lefthook install
```

Jujutsu (`jj`) does not invoke native git hooks automatically. Run the hooks manually before pushing:

```sh
lefthook run pre-commit
lefthook run pre-push
```
