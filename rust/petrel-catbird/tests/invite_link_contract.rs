use petrel_catbird::generated::blue::catbird::chat::{
    create_invite_link, defs, get_conversation_state, get_invite_link_preview, list_invite_links,
    list_join_requests, list_own_join_requests, redeem_invite_link, resolve_join_request,
    revoke_invite_link, withdraw_join_request,
};
use petrel_catbird::generated::blue::catbird::labyrinth::invite_link_secret;
use petrel_catbird::generated::blue::catbird::push::deliver::WakePayloadWakeKind;
use petrel_core::{FromValue, Value};

#[test]
fn invite_link_enums_and_push_wakes_round_trip_strictly() {
    assert_eq!(
        defs::LeafRecoveryKind::from_value_strict(Value::String("joinAdd".into())).unwrap(),
        defs::LeafRecoveryKind::JoinAdd
    );
    assert_eq!(defs::LeafRecoveryKind::JoinAdd.as_str(), "joinAdd");

    assert_eq!(
        defs::InviteLinkMode::from_value_strict(Value::String("open".into())).unwrap(),
        defs::InviteLinkMode::Open
    );
    assert_eq!(
        defs::InviteLinkMode::from_value_strict(Value::String("approvalRequired".into())).unwrap(),
        defs::InviteLinkMode::ApprovalRequired
    );

    assert_eq!(
        WakePayloadWakeKind::from_value_strict(Value::String(
            "group_join_fulfillment_needed".into()
        ))
        .unwrap(),
        WakePayloadWakeKind::GroupJoinFulfillmentNeeded
    );
    assert_eq!(
        WakePayloadWakeKind::from_value_strict(Value::String(
            "group_join_request_pending".into()
        ))
        .unwrap(),
        WakePayloadWakeKind::GroupJoinRequestPending
    );
}

#[test]
fn all_nine_invite_link_endpoints_and_new_entries_export_serde_types() {
    fn assert_serde<T: serde::Serialize + serde::de::DeserializeOwned>() {}
    fn assert_params<T: std::fmt::Debug + Clone + PartialEq>() {}

    assert_serde::<create_invite_link::Input>();
    assert_serde::<create_invite_link::Output>();
    assert_serde::<revoke_invite_link::Input>();
    assert_serde::<revoke_invite_link::Output>();
    assert_params::<get_invite_link_preview::Parameters>();
    assert_serde::<get_invite_link_preview::Output>();
    assert_params::<list_invite_links::Parameters>();
    assert_serde::<list_invite_links::Output>();
    assert_serde::<redeem_invite_link::Input>();
    assert_serde::<redeem_invite_link::Output>();
    assert_serde::<resolve_join_request::Input>();
    assert_serde::<resolve_join_request::Output>();
    assert_serde::<withdraw_join_request::Input>();
    assert_serde::<withdraw_join_request::Output>();
    assert_params::<list_join_requests::Parameters>();
    assert_serde::<list_join_requests::Output>();
    assert_params::<list_own_join_requests::Parameters>();
    assert_serde::<list_own_join_requests::Output>();

    assert_serde::<defs::InviteLinkCreatedEntry>();
    assert_serde::<defs::InviteLinkRevokedEntry>();
    assert_serde::<defs::InviteLinkRedemptionEntry>();
    assert_serde::<defs::JoinRequestApprovedEntry>();
    assert_serde::<defs::JoinRequestEvent>();
    assert_serde::<defs::ConversationEntry>();
    assert_serde::<defs::ProtocolEventPayload>();
    assert_serde::<defs::SignedJoinRequestResolution>();
    assert_serde::<get_conversation_state::Output>();
    assert_serde::<invite_link_secret::InviteLinkSecret>();
}
