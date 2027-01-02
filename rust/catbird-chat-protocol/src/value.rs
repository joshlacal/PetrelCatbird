//! The canonical value model that signing transcripts are built from.

use serde::{
    Serialize, Serializer,
    ser::{SerializeMap, SerializeSeq},
};
use std::collections::BTreeMap;

/// A value in a canonical signed body.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum CanonicalValue {
    /// Free text, and the fallback for any string-shaped field that is not one
    /// of the more specific kinds below.
    Text(String),
    /// A canonical UUIDv4. Reaches the transcript as **sixteen raw bytes**.
    Uuid([u8; 16]),
    /// A bare DID. Stays text.
    Did(String),
    /// An Ed25519 key thumbprint. Stays text.
    Thumbprint(String),
    /// A canonical RFC 3339 timestamp. Stays text.
    Timestamp(String),
    /// A byte string. On the wire it arrives as bare STANDARD base64; in the
    /// transcript it is a CBOR byte string.
    Bytes(Vec<u8>),
    /// A non-negative integer within the safe-integer range.
    Integer(u64),
    /// A boolean.
    Bool(bool),
    /// An ordered array.
    Array(Vec<CanonicalValue>),
    /// A map serialized in DAG-CBOR canonical key order.
    Map(CanonicalBody),
}

/// The field map of a canonical signed body.
pub type CanonicalBody = BTreeMap<String, CanonicalValue>;

impl Serialize for CanonicalValue {
    fn serialize<S>(&self, serializer: S) -> Result<S::Ok, S::Error>
    where
        S: Serializer,
    {
        match self {
            Self::Text(value) => serializer.serialize_str(value),
            Self::Did(value) => serializer.serialize_str(value),
            Self::Thumbprint(value) => serializer.serialize_str(value),
            Self::Timestamp(value) => serializer.serialize_str(value),
            Self::Uuid(value) => serializer.serialize_bytes(value),
            Self::Bytes(value) => serializer.serialize_bytes(value),
            Self::Integer(value) => serializer.serialize_u64(*value),
            Self::Bool(value) => serializer.serialize_bool(*value),
            Self::Array(values) => {
                let mut sequence = serializer.serialize_seq(Some(values.len()))?;
                for value in values {
                    sequence.serialize_element(value)?;
                }
                sequence.end()
            }
            Self::Map(values) => serialize_body(values, serializer),
        }
    }
}

/// Serializes a body map without cloning it.
pub fn serialize_body<S>(body: &CanonicalBody, serializer: S) -> Result<S::Ok, S::Error>
where
    S: Serializer,
{
    let mut map = serializer.serialize_map(Some(body.len()))?;
    for (key, value) in body {
        map.serialize_entry(key, value)?;
    }
    map.end()
}

/// A borrowed body, serializable without a clone.
pub struct BodyRef<'a>(pub &'a CanonicalBody);

impl Serialize for BodyRef<'_> {
    fn serialize<S>(&self, serializer: S) -> Result<S::Ok, S::Error>
    where
        S: Serializer,
    {
        serialize_body(self.0, serializer)
    }
}
