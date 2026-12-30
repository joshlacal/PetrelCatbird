//! Canonical identifier validators used by contract projection and direct-request transcripts.

use core::fmt;

/// Maximum IEEE-754 safe integer permitted in clean-chat JSON (`2^53 - 1`).
pub const MAX_SAFE_INTEGER: u64 = 9_007_199_254_740_991;

/// Minimum bare DID length in ASCII bytes.
pub const BARE_DID_MIN_LEN: usize = 12;
/// Maximum bare DID length in ASCII bytes.
pub const BARE_DID_MAX_LEN: usize = 261;
/// Maximum hostname length for a `did:web` authority.
pub const HOSTNAME_MAX_LEN: usize = 253;
/// Maximum length of a single dot-separated hostname label.
pub const LABEL_MAX_LEN: usize = 63;

const DID_PLC_PREFIX: &str = "did:plc:";
const DID_WEB_PREFIX: &str = "did:web:";
const PLC_IDENT_LEN: usize = 24;

/// TLDs rejected in production bare DIDs.
pub const RESERVED_TLDS: [&str; 9] = [
    "alt",
    "arpa",
    "example",
    "internal",
    "invalid",
    "local",
    "localhost",
    "onion",
    "test",
];

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum IdError {
    Did(&'static str),
    Uuid(&'static str),
    KeyId(&'static str),
    Timestamp(&'static str),
}

impl fmt::Display for IdError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::Did(msg) | Self::Uuid(msg) | Self::KeyId(msg) | Self::Timestamp(msg) => {
                f.write_str(msg)
            }
        }
    }
}

impl core::error::Error for IdError {}

/// A production canonical bare ATProto DID (`did:plc:` or hostname-only `did:web:`).
#[derive(Debug, Clone, PartialEq, Eq, Hash, PartialOrd, Ord)]
pub struct BareDid {
    text: String,
}

impl BareDid {
    pub fn parse(input: &str) -> Result<Self, IdError> {
        let bytes = input.as_bytes();
        if bytes.len() < BARE_DID_MIN_LEN || bytes.len() > BARE_DID_MAX_LEN {
            return Err(IdError::Did("bare DID length out of bounds"));
        }
        for &byte in bytes {
            if !byte.is_ascii() {
                return Err(IdError::Did("bare DID contains non-ASCII byte"));
            }
            if matches!(byte, b'?' | b'#' | b'%') {
                return Err(IdError::Did("bare DID contains forbidden URL component"));
            }
        }

        if let Some(identifier) = input.strip_prefix(DID_PLC_PREFIX) {
            if identifier.len() != PLC_IDENT_LEN
                || !identifier
                    .bytes()
                    .all(|b| matches!(b, b'a'..=b'z' | b'2'..=b'7'))
            {
                return Err(IdError::Did("malformed did:plc identifier"));
            }
            return Ok(Self {
                text: input.to_owned(),
            });
        }

        if let Some(hostname) = input.strip_prefix(DID_WEB_PREFIX) {
            if hostname.contains(':') {
                return Err(IdError::Did("did:web authority must be hostname-only"));
            }
            validate_handle_hostname(hostname)?;
            return Ok(Self {
                text: input.to_owned(),
            });
        }

        Err(IdError::Did("unsupported DID method"))
    }

    pub fn as_str(&self) -> &str {
        &self.text
    }
}

impl fmt::Display for BareDid {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(&self.text)
    }
}

fn validate_handle_hostname(hostname: &str) -> Result<(), IdError> {
    let len = hostname.len();
    if len == 0 || len > HOSTNAME_MAX_LEN {
        return Err(IdError::Did("hostname length out of bounds"));
    }
    if hostname.ends_with('.') {
        return Err(IdError::Did("hostname must not end in a dot"));
    }
    let labels: Vec<&str> = hostname.split('.').collect();
    if labels.len() < 2 {
        return Err(IdError::Did("hostname needs at least two labels"));
    }
    for label in &labels {
        let label_len = label.len();
        if label_len == 0 || label_len > LABEL_MAX_LEN {
            return Err(IdError::Did("hostname label length out of bounds"));
        }
        if !label
            .bytes()
            .all(|b| matches!(b, b'a'..=b'z' | b'0'..=b'9' | b'-'))
        {
            return Err(IdError::Did("hostname label charset invalid"));
        }
        if label.starts_with('-') || label.ends_with('-') {
            return Err(IdError::Did(
                "hostname label must start and end alphanumeric",
            ));
        }
    }
    let tld = labels[labels.len() - 1];
    if !tld.starts_with(|c: char| c.is_ascii_lowercase()) {
        return Err(IdError::Did("TLD must start with an ASCII letter"));
    }
    if RESERVED_TLDS.contains(&tld) {
        return Err(IdError::Did("TLD is reserved in production"));
    }
    Ok(())
}

/// Canonical lowercase hyphenated RFC 4122 UUIDv4 stored as 16 raw bytes.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, PartialOrd, Ord)]
pub struct CanonicalUuid([u8; 16]);

const UUID_SEPARATORS: [usize; 4] = [8, 13, 18, 23];

impl CanonicalUuid {
    pub fn parse(input: &str) -> Result<Self, IdError> {
        let bytes = input.as_bytes();
        if bytes.len() != 36 {
            return Err(IdError::Uuid("UUID must be 36 bytes"));
        }
        for (index, byte) in bytes.iter().enumerate() {
            if UUID_SEPARATORS.contains(&index) {
                if *byte != b'-' {
                    return Err(IdError::Uuid("missing UUID hyphen"));
                }
                continue;
            }
            if !matches!(byte, b'0'..=b'9' | b'a'..=b'f') {
                return Err(IdError::Uuid("UUID must be lowercase hex"));
            }
        }
        if bytes[14] != b'4' {
            return Err(IdError::Uuid("UUID must be version 4"));
        }
        if !matches!(bytes[19], b'8' | b'9' | b'a' | b'b') {
            return Err(IdError::Uuid("UUID must be RFC 4122 variant"));
        }

        let mut raw = [0u8; 16];
        let mut out = 0usize;
        let mut cursor = 0usize;
        while cursor < 36 {
            if UUID_SEPARATORS.contains(&cursor) {
                cursor += 1;
                continue;
            }
            raw[out] = (hex_nibble(bytes[cursor]) << 4) | hex_nibble(bytes[cursor + 1]);
            out += 1;
            cursor += 2;
        }
        Ok(Self(raw))
    }

    pub fn as_bytes(&self) -> &[u8; 16] {
        &self.0
    }
}

fn hex_nibble(byte: u8) -> u8 {
    match byte {
        b'0'..=b'9' => byte - b'0',
        b'a'..=b'f' => byte - b'a' + 10,
        _ => unreachable!("charset validated before decode"),
    }
}

/// 43-character canonical base64url-without-padding SHA-256 key thumbprint.
#[derive(Debug, Clone, PartialEq, Eq, Hash, PartialOrd, Ord)]
pub struct KeyId {
    text: String,
}

impl KeyId {
    pub fn parse(input: &str) -> Result<Self, IdError> {
        let bytes = input.as_bytes();
        if bytes.len() != 43 {
            return Err(IdError::KeyId("keyId must be 43 characters"));
        }
        for &byte in bytes {
            if !matches!(byte, b'A'..=b'Z' | b'a'..=b'z' | b'0'..=b'9' | b'-' | b'_') {
                return Err(IdError::KeyId("keyId must be base64url"));
            }
        }
        let sextet = base64url_sextet(bytes[42]);
        if sextet & 0b11 != 0 {
            return Err(IdError::KeyId("keyId has non-zero trailing padding bits"));
        }
        Ok(Self {
            text: input.to_owned(),
        })
    }

    pub fn as_str(&self) -> &str {
        &self.text
    }
}

fn base64url_sextet(byte: u8) -> u8 {
    match byte {
        b'A'..=b'Z' => byte - b'A',
        b'a'..=b'z' => byte - b'a' + 26,
        b'0'..=b'9' => byte - b'0' + 52,
        b'-' => 62,
        b'_' => 63,
        _ => unreachable!("charset validated before decode"),
    }
}

/// Canonical UTC timestamp in exact `YYYY-MM-DDTHH:MM:SS.sssZ` format.
#[derive(Debug, Clone, PartialEq, Eq, Hash, PartialOrd, Ord)]
pub struct CanonicalTimestamp {
    text: String,
}

impl CanonicalTimestamp {
    pub fn parse(input: &str) -> Result<Self, IdError> {
        let bytes = input.as_bytes();
        if bytes.len() != 24 {
            return Err(IdError::Timestamp("timestamp must be 24 bytes"));
        }
        for (index, expected) in [
            (4, b'-'),
            (7, b'-'),
            (10, b'T'),
            (13, b':'),
            (16, b':'),
            (19, b'.'),
            (23, b'Z'),
        ] {
            if bytes[index] != expected {
                return Err(IdError::Timestamp("invalid timestamp delimiter"));
            }
        }
        for index in [0, 1, 2, 3, 5, 6, 8, 9, 11, 12, 14, 15, 17, 18, 20, 21, 22] {
            if !bytes[index].is_ascii_digit() {
                return Err(IdError::Timestamp("invalid timestamp digit"));
            }
        }
        let year = digits(bytes, 0, 4);
        let month = digits(bytes, 5, 2);
        let day = digits(bytes, 8, 2);
        let hour = digits(bytes, 11, 2);
        let minute = digits(bytes, 14, 2);
        let second = digits(bytes, 17, 2);
        if year == 0 || !(1..=12).contains(&month) {
            return Err(IdError::Timestamp("invalid timestamp date"));
        }
        let max_day = days_in_month(year, month);
        if day < 1 || day > max_day || hour > 23 || minute > 59 || second > 59 {
            return Err(IdError::Timestamp("invalid timestamp calendar/time"));
        }
        Ok(Self {
            text: input.to_owned(),
        })
    }

    pub fn as_str(&self) -> &str {
        &self.text
    }
}

fn digits(bytes: &[u8], offset: usize, count: usize) -> u32 {
    let mut value = 0u32;
    for byte in &bytes[offset..offset + count] {
        value = value * 10 + u32::from(byte - b'0');
    }
    value
}

fn is_leap_year(year: u32) -> bool {
    (year.is_multiple_of(4) && !year.is_multiple_of(100)) || year.is_multiple_of(400)
}

fn days_in_month(year: u32, month: u32) -> u32 {
    match month {
        1 | 3 | 5 | 7 | 8 | 10 | 12 => 31,
        4 | 6 | 9 | 11 => 30,
        2 if is_leap_year(year) => 29,
        2 => 28,
        _ => 0,
    }
}
