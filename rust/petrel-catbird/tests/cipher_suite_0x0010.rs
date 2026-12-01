use petrel_catbird::generated::blue::catbird::chat::defs::CipherSuite;
use petrel_core::{FromValue, Value};

#[test]
fn cipher_suite_enum_matches_ietf_draft08_0x0010_and_rejects_retired_0x004d_in_strict_mode() {
    let suite = CipherSuite::MLS128MLKEM768X25519AES128GCMSHA256Ed25519;
    assert_eq!(
        suite.as_str(),
        "MLS_128_MLKEM768X25519_AES128GCM_SHA256_Ed25519"
    );
    assert_eq!(
        CipherSuite::from_value_strict(Value::String(
            "MLS_128_MLKEM768X25519_AES128GCM_SHA256_Ed25519".into()
        ))
        .expect("0x0010 suite must decode strictly"),
        suite
    );

    let retired = "MLS_256_XWING_CHACHA20POLY1305_SHA256_Ed25519";
    assert_eq!(
        CipherSuite::from_value(Value::String(retired.into())).expect("open decode"),
        CipherSuite::Unknown(retired.into())
    );
    assert!(
        CipherSuite::from_value_strict(Value::String(retired.into())).is_err(),
        "retired 0x004D suite must be rejected by strict lexicon decoding"
    );
}
