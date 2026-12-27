//! Generated Catbird private AT Protocol overlay types for Petrel.
//!
//! Everything under [`generated`] is written by the Python lexicon generator
//! (`Petrel/generator`, Rust backend) from `manifests/petrel-catbird.json`.
//! Never edit it by hand: change the lexicon or the generator and regenerate.
//!
//! The generated code is emitted in its final form and is not passed through
//! rustfmt, hence the `#[rustfmt::skip]` on the module.

#[rustfmt::skip]
pub mod generated;

#[cfg(test)]
mod tests {
    use crate::generated::blue::catbird::partridge::purge_mailbox::Output;
    use petrel_core::XrpcOutput as _;

    #[test]
    fn device_approval_and_enrollment_share_the_device_limit_error() {
        use crate::generated::blue::catbird::chat::{approve_device, enroll_device};
        use petrel_core::DeclaredXrpcError as _;

        let name = enroll_device::Error::DeviceLimitReached.wire_name();
        let error = approve_device::Error::from_wire_name(name);
        assert!(matches!(error, approve_device::Error::DeviceLimitReached));
        assert_eq!(error.wire_name(), "DeviceLimitReached");
    }

    #[test]
    fn purge_mailbox_output_decodes_restart_epoch_and_legacy_empty() {
        let with_restart = Output::from_body(br#"{"restartEpochNumber":5}"#).unwrap();
        assert_eq!(with_restart.restart_epoch_number, Some(5));

        let zero_restart = Output::from_body(br#"{"restartEpochNumber":0}"#).unwrap();
        assert_eq!(zero_restart.restart_epoch_number, Some(0));

        let legacy = Output::from_body(br#"{}"#).unwrap();
        assert_eq!(legacy.restart_epoch_number, None);
    }
}
