# PetrelCatbird

Catbird private-overlay AT Protocol Lexicons and generated multi-language client bindings built on Petrel.

## Covered Namespaces

- **Chat (`51` Lexicons):** Clean-slate MLS (`0x0010` `MLS_128_MLKEM768X25519_AES128GCM_SHA256_Ed25519`) 1:1 and group messaging, `I13` sequencer receipts, device enrollment/revocation, zero-trust encrypted group invite links (`createInviteLink`, `revokeInviteLink`, `getInviteLinkPreview`, `listInviteLinks`, `redeemInviteLink`, `resolveJoinRequest`, `withdrawJoinRequest`, `listJoinRequests`, `listOwnJoinRequests`), and `SealedWake` v2 blind push wakes.
- **Labyrinth:** End-to-end encrypted multi-device message history archive (`Hawk HPKE`, `DNDK-GCM`, `PADMÉ`, recovery codes, Passkey PRF, and 6-digit `CPace + ML-KEM-768` pairing) stored in AT Protocol Spaces.
- **Circles & Spaces overlays:** Private audience Circles and AT Protocol Spaces permissioned-data schemas.

## Projections & Provenance

- **Swift (`Sources/PetrelCatbird`):** Consumed by `Catbird` (iOS/macOS) and `CatbirdMLSCore`.
- **Kotlin (`kotlin/`):** Consumed by Catbird for Android, including typed closed/open union bridges.
- **Rust (`rust/` & `catbird-atproto`):** Consumed by `catbird-mls`, `mls-ds`, `nest`, `catmos`, `catmos-cli`, and `BIRDaemon`.

Exact generator revisions and file-tree hashes are recorded in [CODEGEN_PROVENANCE.md](CODEGEN_PROVENANCE.md).

## Documentation

API reference: https://joshlacal.github.io/PetrelCatbird/
