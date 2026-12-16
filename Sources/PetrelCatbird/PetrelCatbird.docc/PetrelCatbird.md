# ``PetrelCatbird``

Catbird-specific AT Protocol Lexicon types and client extensions for Petrel. The package manifest sets the supported Petrel versions. The repository’s `Package.resolved` records the revision used to generate the bindings.

## Overview

Import `PetrelCatbird` on iOS 18 or macOS 15 and later to access generated `ATProtoClient` namespaces and record models for Catbird's 192-schema overlay corpus:

- **E2EE MLS Chat & Sequencing (`blue.catbird.chat.*`, `blue.catbird.mlsDS.*`)**: 51 client chat schemas (including the 44 authenticated HTTP methods, the public invite preview, device enrollment/revocation records, and `authFull` permission set) plus 14 delivery-service sequencing and federation endpoints.
- **Partridge E2EE History & Mailbox Recovery (`blue.catbird.partridge.*`)**: 31 schemas for backward-chained personal mailbox Spaces and shared conversation archives (replacing retired `blue.catbird.labyrinth.*` schemas, including Workstream D epoch compaction cut fields and `ownerMessage` v6).
- **Circles, Onboarding, Community Intelligence, Push & Streamplace**: `blue.catbird` + `blue.catbird.circle.*` (16 schemas), `blue.catbird.onboarding.*` (5), `blue.catbird.intel.*` (3), `blue.catbird.push.*` (2), `blue.catbird.bskychat.*` (2), and `place.stream.*` (68).

Call ``PetrelCatbirdLexicons/register()`` once at startup before decoding generic `ATProtocolUnknown` containers (such as `com.atproto.repo.getRecord` or Space records) that embed overlay record types. The repository also generates matching Kotlin (`kotlin/`) and Rust (`rust/petrel-catbird/`, `#![forbid(unsafe_code)]`, native + `wasm32`) bindings from `manifests/petrel-catbird.json`. [Package and integration guide](https://github.com/joshlacal/PetrelCatbird)
