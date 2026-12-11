# PetrelCatbird

PetrelCatbird defines the Catbird-specific AT Protocol schemas and generates client bindings for Swift, Kotlin and Rust. Use these bindings for Catbird chat, push notifications, encrypted circles and Labyrinth message history. The overlay also includes `place.stream.*` schemas. Public AT Protocol and Bluesky schemas come from Petrel. [Lexicon sources](lexicons/) · [Generator manifest](manifests/petrel-catbird.json)

## Choose a binding

| Language | How to use it |
| --- | --- |
| Swift | Link the `PetrelCatbird` library on iOS 18 or macOS 15 and later. Import the module and call `PetrelCatbirdLexicons.register()` at startup to decode overlay records in generic Petrel responses. [Swift API reference](https://joshlacal.github.io/PetrelCatbird/documentation/petrelcatbird/) |
| Kotlin | The Gradle project in `kotlin/` uses the sibling `Petrel/kotlin` build for its core client. Run `./gradlew test` from `kotlin/` with JDK 17 available. [Gradle settings](kotlin/settings.gradle.kts) |
| Rust | Depend on the `petrel-catbird` crate under `rust/petrel-catbird/`, with `Petrel/` checked out beside `PetrelCatbird/`. The crate uses `petrel-core` and `petrel-api` from that checkout. [Cargo manifest](rust/petrel-catbird/Cargo.toml) |

SwiftPM uses the neighboring `Petrel/` checkout during local integration. Set `PETREL_LOCAL_INTEGRATION=0` to exercise the remote Petrel dependency declared by this revision. [Swift package manifest](Package.swift)

## Change a schema

Edit the JSON schema under `lexicons/`, checkpoint affected checkouts, and regenerate the bindings from the Petrel checkout. The generator manifest lists the output directory for each language. Check the generated diff and each affected consumer before changing the contract. [Generation history and commands](CODEGEN_PROVENANCE.md)

The Jacquard-based `catbird-atproto` crate has a separate generator. Use its reproduction instructions when updating that compatibility surface. The parity tests in this repository compare the Petrel bindings against recorded Jacquard results. [Jacquard generation guide](https://github.com/joshlacal/catbird-atproto/blob/main/CODEGEN_PROVENANCE.md) · [Parity fixtures](rust/parity/README.md)
