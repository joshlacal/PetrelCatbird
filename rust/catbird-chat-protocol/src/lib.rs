//! Shared zero-secrets Catbird clean-chat transcript codec.
//!
//! Single source of truth across `catbird-mls` (client) and `mls-ds` (server) for:
//! - [`strict_json`]: strict clean-chat JSON profile (duplicate-key, null, float,
//!   negative-integer, and trailing-data rejection) and canonical STANDARD base64.
//! - [`contract`]: projection of strict wire JSON through the canonical embedded
//!   `blue.catbird.chat.defs.json` lexicon.
//! - [`direct_request`]: protocol-2 direct-request signing, verification,
//!   authority-scoped receipt key resolution, read-presentation normalization,
//!   and version-2 `IntroductionEnvelope` encoding/decoding.

pub mod contract;
pub mod direct_request;
pub mod ids;
pub mod strict_json;
pub mod value;

pub use contract::{ProjectionError, TYPE_PREFIX, UUID_REF_NAMES, definition, project_ref};
pub use strict_json::{
    MAX_SIGNED_JSON_BYTES, StrictJson, StrictJsonError, decode_standard_base64, decode_strict_json,
    encode_standard_base64,
};
pub use value::{CanonicalBody, CanonicalValue};
