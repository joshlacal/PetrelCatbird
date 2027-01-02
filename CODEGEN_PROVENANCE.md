# Private contract generation

## Current bindings

The Swift, Kotlin and Rust overlays share the [Petrel revision recorded by SwiftPM](Package.resolved).
[Package.swift](Package.swift) accepts Petrel `4.0.0..<4.1.0`. The [pin resolver](.github/actions/resolve-petrel-pin/action.yml)
checks that range and gives [Swift](.github/workflows/swift.yml), [Kotlin](.github/workflows/kotlin.yml),
[Rust](.github/workflows/rust.yml), [code generation](.github/workflows/codegen.yml)
and [API documentation](.github/workflows/docs-pages.yml) the same version and revision.

After updating the requirement, run `PETREL_LOCAL_INTEGRATION=0 swift package resolve`
from this directory so SwiftPM reads the published Git tags even when a sibling checkout exists.
Verify the version and commit with `python3 Scripts/resolve-petrel-pin.py`.

To regenerate from sibling checkouts (`../Petrel` checked out at the revision in `Package.resolved`), checkpoint affected files and run the following from `Petrel/` using `petrel-gen-swift` (Swift + validated lexicon model export) and Petrel's Python generator environment (Kotlin and Rust):

```sh
swift build --package-path SwiftGenerator -c release
./SwiftGenerator/.build/release/petrel-gen-swift \
  --manifest ../PetrelCatbird/manifests/petrel-catbird.json \
  --swift-output ../PetrelCatbird/Sources/PetrelCatbird/Generated \
  --model-out /tmp/petrel-catbird-model.json
PETREL_LEXICON_MODEL=/tmp/petrel-catbird-model.json \
  python3 run.py --manifest ../PetrelCatbird/manifests/petrel-catbird.json --language kotlin
PETREL_LEXICON_MODEL=/tmp/petrel-catbird-model.json \
  python3 run.py --manifest ../PetrelCatbird/manifests/petrel-catbird.json --language rust
```

Format the Swift output with SwiftFormat **0.64.0** from the `PetrelCatbird/` root so it picks up this package's bounded formatter configuration ([.swiftformat](.swiftformat)). CI enforces zero uncommitted diffs and zero untracked files across `Sources/PetrelCatbird/Generated`, `kotlin/src/main/kotlin/blue/catbird/petrel/generated`, and `rust/petrel-catbird/src/generated` on every pull request, `main` push, and `*.*.*` tag.

## Semver tag release gate

Before cutting a semver tag (so downstream consumers such as `Catbird` and `CatbirdMLSCore` can reference a semver tag instead of a raw commit SHA), ensure all five CI workflows are green on `main` for the candidate commit:

1. **Swift (`swift.yml`)**: macOS `swift build` + `swift test`, iOS Simulator `xcodebuild build`, `PETREL_LOCAL_INTEGRATION=0 swift package dump-package` remote manifest check, and `release-manifest` + `resolve-petrel-pin` validation.
2. **Kotlin (`kotlin.yml`)**: `./gradlew test --no-daemon` on JDK 17 against the sibling `Petrel` checkout at the canonical `Package.resolved` revision.
3. **Rust (`rust.yml`)**: `cargo fmt --check`, `cargo clippy --locked --all-targets -- -D warnings`, `cargo test --locked`, and Jacquard 0.13 parity tests against the same canonical `Petrel` revision.
4. **Codegen freshness (`codegen.yml`)**: `Petrel` `petrel-gen-swift` for Swift and `PETREL_LEXICON_MODEL` + `Petrel/run.py` for `kotlin` and `rust` plus SwiftFormat `0.64.0` producing zero diffs or untracked files.
5. **Docs (`docs-pages.yml`)**: Swift DocC (`PETREL_LOCAL_INTEGRATION=0`) and `petrel-catbird` rustdoc built against the same canonical `Petrel` revision.

The dated entries below record the inputs and results at each revision.

## Chat account deletion procedure (2027-01-02)

Copied `blue.catbird.chat.deleteAccountData.json` from `mls-ds` (`lexicon/blue/catbird/chat/blue.catbird.chat.deleteAccountData.json`, SHA-256 `4fb2af32dd4638583f02536cd332c335a23fc67f4295adc43bc953901a33bb29`) into `lexicons/blue/catbird/chat/`. Regenerated Swift, Kotlin, and Rust bindings with `petrel-gen-swift` and Petrel's Python generator at Petrel `4.0.0` (`c89d4f2fd1b9c880f2b1768ef2125a92d349d0d2`, formatted with SwiftFormat `0.64.0`), adding `BlueCatbirdChatDeleteAccountData` across Swift, Kotlin, and Rust with zero diffs on existing generated files.

## Petrel 4.0.0 (2026-12-29)

The overlay requires Petrel `4.0.0..<4.1.0`. The [4.0.0 tag](https://github.com/joshlacal/Petrel/releases/tag/4.0.0)
points to `c89d4f2fd1b9c880f2b1768ef2125a92d349d0d2`.
Regenerating with `petrel-gen-swift` and the Python Kotlin/Rust backends from Petrel 4.0.0
(formatted with SwiftFormat 0.64.0) reproduced the committed Swift, Kotlin and Rust trees
byte for byte.

## Device approval limit (2026-12-27)

Starting from PetrelCatbird `7e3484178bbb252d5d94dc07d30d68e6804f2e0d`, copy
[`blue.catbird.chat.approveDevice.json`](https://github.com/joshlacal/mls-ds/blob/a887176175c45f2a55a27521bb87296fa857e48c/lexicon/blue/catbird/chat/blue.catbird.chat.approveDevice.json)
into `lexicons/blue/catbird/chat/`. The schema from
[delivery service PR #128](https://github.com/joshlacal/mls-ds/pull/128) has
SHA-256 `42d2c5d03a0aa8baaf472518fe8d3798695c3a8754520427781886d2817fd1a5`.

Use the [current bindings procedure](#current-bindings) with Petrel 3.5.0
at `e3c7df15838a70c047e57b8998be92f7414e4a7b` and SwiftFormat 0.64.0.
Only the approval error type changes in each language. It now declares
`DeviceLimitReached`, the same response as device enrollment when an account
reaches its active device limit.

## Petrel 3.5.0 (2026-12-26)

The overlay requires Petrel `3.5.0..<3.6.0`. The [3.5.0 tag](https://github.com/joshlacal/Petrel/releases/tag/3.5.0)
points to `e3c7df15838a70c047e57b8998be92f7414e4a7b`.
Regenerating with the generator of Petrel 3.5.0 reproduced the committed Swift, Kotlin
and Rust trees byte for byte.

## Petrel 3.4.0 (2026-12-16)

The overlay requires Petrel `3.4.0..<3.5.0`. The [3.4.0 tag](https://github.com/joshlacal/Petrel/releases/tag/3.4.0)
points to `bda23aaafbfed16454bc1f70c389302b42d8d1ae`.
This version adds post and draft topics and supports explicit replacement grants
when upgrading gateway permissions. The private Lexicons and their generated
Swift, Kotlin and Rust bindings are unchanged.

## Petrel 3.3.0 (2026-12-13)

The package requires Petrel `3.3.0..<3.4.0` (`5e67a9da6379853b96a81febe3348ad337c07e5b`).
Petrel 3.3.0 adds opt-in pinned-account selection mode on `ATProtoClient`, upgrades the
gateway coordinator to a reader-writer gate with `pendingGatewayUpgrade` caching, and adds
a bounded DNS resolution cache; overlay lexicon code generation templates are unchanged from
Petrel 3.2.0.

## Petrel 3.2.0 (2026-12-12)

The package requires Petrel `3.2.0..<3.3.0` (`0917105ec47cc4cea96dd53bc6425eb767fd9434`).
Petrel 3.2.0 moves to `swift-serialization-simd` 0.3 and keeps first-occurrence
handling of repeated JSON keys. Regenerating with the generator of Petrel 3.2.0
reproduced the committed Swift tree byte for byte (SwiftFormat 0.64.0 and 0.61.1
alike) and the committed Rust tree byte for byte. The Kotlin projection was
subsequently regenerated against Petrel 3.2.0 (`0917105ec47cc4cea96dd53bc6425eb767fd9434`),
updating 66 Kotlin files with the 3.2.0 parity changes (`extraFields` for undeclared
fields, explicit-null inputs, pagination conformances), and verified with
`./gradlew test --no-daemon` on JDK 17 alongside unified multi-language CI.

## Petrel 3.1.0 (2026-12-10)

The Swift overlay is the projection generated for the Petrel 3.1 line: generated
records read and write canonical DAG-CBOR directly, and the serializer module is
`SIMDSerialization` (`swift-serialization-simd` 0.2.1). The package now requires
Petrel `3.1.0..<3.2.0` by version instead of a `main` revision. Regenerating the
Swift projection with the generator of Petrel tag `3.1.0` (`56cbb312`) and
SwiftFormat 0.64.0 under the `.swiftformat` file of this repository reproduced the
committed tree byte for byte. The Kotlin and Rust projections were not
regenerated.

## `deviceAdded` push wake (2026-12-05)

`blue.catbird.push.deliver#wakePayload.wakeKind` gains `deviceAdded` (no schema
description, which would push rustfmt past its line limit in the generated Rust),
which the
chat DS sends to an account's other devices when a new device enrolls and waits
for approval, so the owner can deny it within the one-hour window. It is
additive. `blue.catbird.push.deliver.json` is now SHA-256
`036a76c7768bebe4a215411d930d48d6b3f83058966180348607bd65b0d97c4c`.
Regeneration with Petrel `main` (`5ad521cc`) changed only
`BlueCatbirdPushDeliver.kt` and `rust/petrel-catbird/src/generated/blue/catbird/push/deliver.rs`;
regenerating with the lexicon unchanged reproduced the committed Rust and Kotlin
byte for byte. The Swift projection was not regenerated, because SwiftFormat was
not available where this ran. Its `WakePayloadWakeKind` already decodes an
unlisted value as `.unknown`, and no Swift consumer reads this type, so the next
Swift regeneration picks the case up.

## getConversations `lastSeq` hint (2026-12-05)

`blue.catbird.chat.defs#conversationInventoryState` gains optional integers
`lastSeq` and `pendingLeafRecoveryCount` (decision D-perf-3 in the chat-latency v1 plan,
`docs/plans/2026-12-05-chat-latency-v1.md`, lane F3): the latest entry seq the
sequencing DS had allocated when a `getConversations` page was served. It is
additive; absent means "fetch entries as before". `blue.catbird.chat.defs.json`
is now SHA-256
`d9d8e34bb94854b495c81360c982d0dc1735a4b71c3d6a32314d72b3186b632b`.
Regeneration with Petrel `main` and SwiftFormat 0.64.0 (0.61.1 was not
installed locally; the formatted output differs from the committed tree only in
the three files below) changed only `BlueCatbirdChatDefs.swift`,
`BlueCatbirdChatDefs.kt` and `rust/petrel-catbird/src/generated/blue/catbird/chat/defs.rs`.

## Rust projection pin (2026-11-27)

The Rust projection's Petrel pin (`PETREL_REF` in `.github/workflows/rust.yml`)
moved to `cd6dda0d25c1d2ab2365eb8f6ba2f4568960dd07`, `main` after the review
fixes `#104–#108`. Petrel#108 made strings declared with a lexicon `enum`
forward-compatible, so regeneration changed 62 Rust files: 54 enums gain an
`Unknown(String)` variant, lose `Copy`, and their `as_str` is no longer `const`.
No lexicon changed. The Swift and Kotlin projections are untouched and
`Package.swift` stays on `ca1846a7`, because those fixes changed no Swift source
and no generated Kotlin.

## Petrel pin (2026-11-26)

The Petrel pin moved to `ca1846a7762a3e3cb12b50a2a8bceb888773dfb9` (`main` after
the Petrel Rust parity train `#89–#103`) and regenerated the Rust and Kotlin
projections cleanly against the locked `Petrel/generator` backend.

## Petrel pin (2026-11-25)

The Petrel pin then moved to `d3d352a96c2f6111bd3cbd3166e54ac0105b5dca`, the merge of
Petrel#90, which reads and writes Space URIs in the `at:space/` form. It includes
`a390b43b` below. No contract or generated surface changed.

The Petrel pin moved to `a390b43bf50ed0a48d7c2d9ad46e0588bbcd622d` so the
gateway scope upgrade accepts the Labyrinth space scopes (Petrel `0c9238b5d`
raised the per-scope limit from 256 to 1024 characters). No contract or
generated surface changed.

## Deletion inventory and retry contracts (2026-11-17)

The qualified core and standalone Swift package revision is Petrel
`74b89dfb58fca288ee2003177fe1b287dbaf7ee8`. The canonical chat definitions
have SHA-256 `331dfccd668b27487571cb9453564f237fccc312d3c365852b5594daad1bcc2b`
and the conversation-state schema has SHA-256
`473a913f135de6fd3c858d6ec0222a930cc2dbbb128d57200e013da752dbb413`.
Revision `322a3302ec5835e45109391c691c114c69bc858b` contains the generated Swift
and Kotlin surfaces for this contract.

## October reconciliation

This package extends Petrel with Catbird's private API contracts. The October 23
reconciliation preserves the newer chat security and recovery definitions while
adding immutable conversation Space placement, authenticated history references,
current membership lookup, and permanent generation deletion. Schemas are the
source of truth; generated Swift and Kotlin are never patched by hand.

The corresponding Petrel core uses the exact October 29 upstream Spaces alpha
`5d88b414a98de1ada22c94c78fa0667a7028163c` (published as
`0.0.0-spaces-alpha-20261029171913`). Petrel verifies all 39
`com.atproto.space`, `memberspace`, `managedspace` and `personalspace` schema
bytes against its recorded upstream archive. No overlay schema references a
core definition that release changed, so regenerating this overlay against it
reproduced the generated Swift and Kotlin byte for byte. This overlay's
203 JSON files have aggregate SHA-256
`838a01b33cc249e42a19ecc028fe5a5d34abab56789d497bf95df7a4c73905bd`.
The aggregate hashes path-sorted lines of each file's SHA-256, two spaces, its
path relative to `lexicons`, and LF. `Package.swift` pins a published Petrel
revision so package resolution does not depend on the neighboring checkout.

## Wave 1b + B4/D3/D4 remediation (2026-11-15)

This projection repins `Package.swift` to `Petrel` `87acd38094470f0629134dc98d602334d3e0f01f`
(`471`-file core lexicon corpus, aggregate SHA-256
`8bf4f0e4ada9249cfbdcd2175d334af8da3b0f047b90d5f3073c7e2b086246d7`;
`generator/kotlin_type_converter.py` SHA-256
`d9924c955df1d096cc3c33bc2d3b7a3eb6f11b67c3a2319ceb7e37d7e0a665ea`, completing
64-bit Kotlin `Long` coverage across `maximum > 2147483647`, `minimum < -2147483648`,
and protocol counters/timestamps/cursors/revisions/byte-sizes), adds the create-only
signed `blue.catbird.chat.deviceRevocation` record lexicon
(`7c6eaa28cf56826d4d858ae8faee63862d4481a9f801ac0a48cc6d18bcd5641e`), updates
`blue.catbird.chat.authFull` (`4082c305fd4be83e6f9fce184274f84d2cc7be15f7ee5f5e89955cc0f032ff71`)
to grant create-only repository permission on `blue.catbird.chat.deviceRevocation`,
and aligns `SpaceRef(hedgedURIString:)` / `SpaceRef.hedgedURIString` with
`atproto_spaces::SpaceUri`.

The canonical `blue.catbird.chat.defs.json` remains SHA-256
`b0fe4af17f657647a8e1ceedb7a34765a0c72d514420ce3b153d6ecd11d240ff`.
The 212-file overlay aggregate is
`e872a1ed969399c1fb18e9cc7b4c95be06b143276eb628c33e81eea493c5b6b8`.
The generated projections (formatted with SwiftFormat **0.61.1**) contain
214 Swift files (aggregate `7c049d1f710a52b3cfa5fcfb526849c4e3ff595f953050d796939a9b6367bf60`),
213 Kotlin files (aggregate `878e39ffa23e015010b6eff8e3dba17fb341dfb0881c37f8445f08e9f95b7132`),
and 711 Rust files in `catbird-atproto` (aggregate
`9f8d49754929a0dd4e177731b9dfca9cf72b4122e9cf6e29215b84a078dc4c46`).

## Wave 1 Spaces Nov-12 + Petrel 2.0 + Encrypted Circles convergence (2026-11-13)

This projection pins `Package.swift` to published `Petrel` `2912970ccda2579da71c3f7673a8da733b1ac83b`
(Petrel 2.0 + November 12, 2026 ATProto Spaces `d4def6e9` / `471`-file core lexicon corpus,
aggregate SHA-256 `8bf4f0e4ada9249cfbdcd2175d334af8da3b0f047b90d5f3073c7e2b086246d7`),
merges the encrypted-Circle schemas (`blue.catbird.circle.encrypted`, `blue.catbird.circle.key`,
`blue.catbird.circle.post`, `blue.catbird.circle.getKeys`, and encrypted feed/capability fields),
renames `name` to `title` on all four Space declarations (`blue.catbird.circle`,
`blue.catbird.circle.encrypted`, `blue.catbird.labyrinth.mailbox`, and
`blue.catbird.labyrinth.conversation`), adds `blue.catbird.labyrinth.authorRedaction` and
`blue.catbird.labyrinth.defs#originalSenderArchiveAttestation`, reconciles
`blue.catbird.chat.authFull` (`81e4bb8fbe28c3325488a376a4642253156493f94a086a5e832ba84c43a641e3`)
to the exact 35 live `blue.catbird.chat.*` RPC endpoints plus create-only repository permissions on
`blue.catbird.chat.device` and `blue.catbird.labyrinth.mailboxKeys`, declares `SignedOperationExpired`
on `blue.catbird.chat.createConversation` (`57b9564be2fc2039481a9cf68d4e680c3ad6f7ca014e289be2f58e4de16b085a`),
and adds optional November 12
`authorizeSpaceSync` / `listWriters` / RFC 9421 `acceptSignature` parameters to
`blue.catbird.chat.relaySpaceCredential` and `blue.catbird.chat.relaySpaceRead`.

The canonical `blue.catbird.chat.defs.json` remains SHA-256
`b0fe4af17f657647a8e1ceedb7a34765a0c72d514420ce3b153d6ecd11d240ff`.
The 208-file overlay aggregate is
`9a92f47aad03ec507338619f3bfcef2ccf827fbd3cf76facd66b0fab2be88a60`.
The Kotlin generator applies `887b522a18949dda322ef9c3f0119ab52b95c2eb`
(`generator/kotlin_type_converter.py` SHA-256
`574296a73ede89d3fc3dc35db015101649f730361aeeb13da05386181119ec4c`) so all
64-bit (`maximum > 2147483647`), `*Ms`, and `authGeneration` fields emit Kotlin `Long`.
The generated projections (formatted with SwiftFormat **0.61.1**) contain
210 Swift files (aggregate `1a684ad826739ed061c2fc889e9b14293d02648ecbb279b15a65a0e584364222`),
209 Kotlin files (aggregate `787f97b6897bc238478f4fa70ff2f8916f00c870dbadd7a54fe2666602fa9c15`),
and 707 Rust files in `catbird-atproto` (aggregate
`783f72db31c17a9883c68b9f334aa8aa4392f098abe5a790f7113dccfb3d4392`).

## Task 5 receipt projection (2026-11-11)

This projection removes the unsupported optional `sequencerReceipt` from
`blue.catbird.chat.defs#accountDeletedEntry`, whose authenticated evidence remains
the required `sequencerAuthority`, and adds the separately stored receipt bytes to
`blue.catbird.mlsDS.getConvoEvents#convoEventEntry` for lossless reconciliation.
The checked-in Kotlin output remains reproducible by applying Petrel generator change
`887b522a18949dda322ef9c3f0119ab52b95c2eb` ("map 64-bit and millisecond
timestamp integers to Kotlin Long") as file changes to the canonical Petrel
working copy based on `f381cb844d33d76ad7ca948698480d381712304b`. The resulting
`generator/kotlin_type_converter.py` is SHA-256
`574296a73ede89d3fc3dc35db015101649f730361aeeb13da05386181119ec4c`;
no other Petrel generator file changed.

The canonical `blue.catbird.chat.defs.json` is SHA-256
`b0fe4af17f657647a8e1ceedb7a34765a0c72d514420ce3b153d6ecd11d240ff`.
The 203-file overlay aggregate is
`57a924bfa5384e5a6d1440b87a8d61d5ebf501de5f01d7f195db5f1b6bd68e58`.
The generated projections contain 205 Swift files (aggregate
`df5a77cfc45e102b8a0a20f5e1c22dafc8641d9660a5bd28b3a9217dbfcbec9d`),
204 Kotlin files (aggregate
`a619737463e32a67323d7dcccce8374363612d733ea5f5a26d3b2d4b34f7ab03`),
and 671 Rust files (aggregate
`7951c1e02876f4f0ddb4e5309ef1262812d1fc2547be411e416299b0e08b5fca`).
The Kotlin projection retains `Long` for every integer wider than 32 bits,
millisecond field, and `authGeneration`.

The R4 leaf-recovery projection (optional `leafRecoveryView.signedRequest`, the
requester device's exact signed `requestLeafRecovery`) was regenerated with
Petrel `f381cb844d33d76ad7ca948698480d381712304b` (tree
`6768ba98ed5076fe23141983a1f9b8011dbc7e85`). Petrel's 441-file lexicon
corpus remains aggregate SHA-256
`a5c5fbc0a9c38ceb74192fa0aea31d93f73e381b3ddb02e55d73fef7f94e975d`;
`blue.catbird.chat.defs.json` is SHA-256
`cf931d0fda7b68082f7f0ac9105dd62122692ee35afbf0ddf7eb2d134340f848`.
The pinned generator and SwiftFormat 0.61.1 changed only
`BlueCatbirdChatDefs.swift` and `BlueCatbirdChatDefs.kt` (the `signedRequest`
field); every other generated Swift and Kotlin file is byte for byte unchanged.
The previous seed 2323 projection (signed `applicationSendBody.sendCounter`)
had `blue.catbird.chat.defs.json` SHA-256
`1c21d1b04555c800a0491e997b74e3185520b0634362e68a2a27e6b8babdb075`.

## November receipt projection reproduction

Checkpoint the affected repositories with jj before generation. Use Petrel's
hash-locked Python 3.12 generator environment and SwiftFormat **0.61.1**:

```sh
cd ../Petrel
.build/release-generator-venv/bin/python run.py --manifest ../PetrelCatbird/manifests/petrel-catbird.json
cd ../PetrelCatbird
MINT_PATH=../Petrel/.build/release-tools/mint-packages \
MINT_LINK_PATH=../Petrel/.build/release-tools/mint-links \
  ../Petrel/.build/release-tools/mint run --executable swiftformat \
  nicklockwood/SwiftFormat@0.61.1 Sources/PetrelCatbird/Generated
swift test --build-system native --scratch-path .build/native-spaces --no-parallel
cd kotlin
./gradlew test --no-daemon -Pkotlin.incremental=false -Pkotlin.compiler.execution.strategy=in-process '-Dorg.gradle.jvmargs=-Xmx3g -XX:MaxMetaspaceSize=1g'
cd ../../mls-ds
cargo build --locked --manifest-path Cargo.toml -p mls-codegen --bin gen-lexicons
cd ../catbird-atproto
python3 Scripts/regenerate.py generate --generator ../mls-ds/target/debug/gen-lexicons
python3 Scripts/regenerate.py check --generator ../mls-ds/target/debug/gen-lexicons
```

The checked-in `.swiftformat` selects indentation, linebreak, blank-line and
trailing-space hygiene for generated code. It preserves explicit generated
implementations. Broader simplification/argument-rewriting rules in this pinned
formatter take minutes on the complete private chat definition; the bounded
pass finishes in seconds and is part of the reproducible projection.

The full generation and formatter projection now contains all **409** generated
files (205 Swift and 204 Kotlin). The shared Rust projection lives in
`catbird-atproto`; its maintained generation wrapper handles named-byte codecs
and raw relay output without editing generated declarations. Wire contract tests
and builds establish local serialization and compilation only. They do not
establish membership enforcement, migration, app rendering, or live deployment.

The terminal-deletion contract also declares `SpaceDeleted` for `findMeks` and
`getAttachmentBlob`. A deleted conversation storage generation returns no data;
callers must not rebind or fall back to another placement. The overlay merges
current main `3dc8b613abbab900f650f7e1a4e42884cc42b0e1` while retaining all 48
main-only source changes plus the newer chat security definitions.

## Account-deletion fields, recovery-share methods, deviceCapability text (Nov 16 2026)

One lexicon pass added three private `blue.catbird.*` surfaces, each in its own
lexicon commit followed by its own generated-output commit:

- `blue.catbird.chat.defs#accountDeletedEntry` gains optional `actorWrite`
  (new def `#accountDeletionActorWrite`) and `keyProof`.
- Five new methods: `blue.catbird.labyrinth.putRecoveryShare`,
  `getRecoveryShare`, `deleteRecoveryShare`, `listRecoveryShares`,
  `listRecoveryShareEvents`.
- `#deviceCapability` description only.

After the pass, `blue.catbird.chat.defs.json` is SHA-256
`81b7cc0835421b583d2449e7f0a8dfe5f647393a353b649a08fe6c1dba9b3cf5`.
Output was generated with Petrel `28db948e` (the Kotlin generator now widens a
bare 64-bit suffix name such as `sequencerTerm` and integer `...At` timestamps
to `Long`, which also changed `BlueCatbirdMlsDSGetConvoDigest.kt`) and
SwiftFormat 0.61.1. Before the pass, regenerating the unchanged tree produced
an empty diff. The Rust projection in `catbird-atproto`, the catbird-mls chat
schema artifact and the mls-ds lexicon mirror were not regenerated in this pass.

## Circle stories

Added `blue.catbird.circle.story`, `putStoryHalf`, `getStoryHalf`, `endStory` and
`listStories`, an optional `supportsStories` in `getCapabilities`, and the story
collection in the `blue.catbird.circle.encrypted` Space type. Swift, Kotlin and
Rust were generated with the Petrel revision in [Package.resolved](Package.resolved)
and SwiftFormat 0.64.0. Regenerating the unchanged tree first gave an empty diff.
