# Claim index — AMMCreate

Pinned postfiatd `0085a1ff885d6a446369cf73a4430f75af22be55`.
Paths: transactors `src/xrpld/app/tx/detail/`, protocol
`include/xrpl/protocol/`. AMMCreate.cpp/.h and
Transactor.cpp/.h are transactor-detail files unless pathed.

| Claim | Citation; harness case | Expected | Status |
|---|---|---|---|
| ttAMM_CREATE=35 delegatable, Amount/Amount2/TradingFee required (A1) | transactions.macro:436-445; tx_format_type35_delegatable_required_fields | format | verified |
| No specific flags, universal mask only (A1) | AMMCreate.h:57-81; Transactor.cpp:303-306; flags_universal_only_mask | temINVALID_FLAG | verified |
| featureAMM off (A1) | transactions.macro:438; Transactor.h:412-420; feature_amm_off_disabled | temDISABLED | verified |
| fixUniversalNumber off, checkExtraFeatures (A1) | AMMCreate.cpp:34-38; AMMCore.cpp:128-132; fix_universal_number_off_disabled | temDISABLED | verified |
| Both features on reaches pair check (A1) | Transactor.h:422-431; AMMCreate.cpp:46-51; both_features_on_reaches_preflight | temBAD_AMM_TOKENS | verified |
| ltAMM fields (A2) | ledger_entries.macro:391-402; ltamm_object_fields | object | verified |
| Base fee = one owner reserve increment (A1) | AMMCreate.cpp:74-79; Transactor.cpp:350-366; base_fee_one_owner_reserve | increment | verified |
| Same issue pair (A3) | AMMCreate.cpp:46-51; preflight_same_issue_bad_tokens | temBAD_AMM_TOKENS | verified |
| Same currency, different issuer passes (A3) | AMMCreate.cpp:46-51; preflight_same_currency_diff_issuer_ok | tesSUCCESS | verified |
| Amount zero (A3) | AMMCreate.cpp:53-57; AMMCore.cpp:102-103; preflight_amount1_zero_bad_amount | temBAD_AMOUNT | verified |
| Amount2 zero (A3) | AMMCreate.cpp:59-63; preflight_amount2_zero_bad_amount | temBAD_AMOUNT | verified |
| Amount negative (A3) | AMMCore.cpp:102-103; preflight_amount_negative_bad_amount | temBAD_AMOUNT | verified |
| Bad currency sentinel (A3) | AMMCore.cpp:70-71; preflight_bad_currency_rejected | temBAD_CURRENCY | verified |
| XRP with non-zero issuer (A3) | AMMCore.cpp:72-73; preflight_xrp_nonzero_issuer_bad_issuer | temBAD_ISSUER | verified |
| Trading fee 1000 = threshold (A3) | AMMCore.h:31; AMMCreate.cpp:65-69; preflight_trading_fee_1000_ok | tesSUCCESS | verified |
| Trading fee 1001 (A3) | AMMCreate.cpp:65-69; preflight_trading_fee_1001_bad_fee | temBAD_FEE | verified |
| Trading fee 0 (A3) | AMMCreate.cpp:65-71; preflight_trading_fee_zero_ok | tesSUCCESS | verified |
| Existing ltAMM for pair (A4) | AMMCreate.cpp:88-94; preclaim_existing_amm_duplicate | tecDUPLICATE | verified |
| requireAuth asset1 passthrough (A4) | AMMCreate.cpp:96-102; preclaim_require_auth1_passthrough | passthrough | verified |
| requireAuth asset2 passthrough (A4) | AMMCreate.cpp:104-110; preclaim_require_auth2_passthrough | passthrough | verified |
| Frozen asset either side (A4) | AMMCreate.cpp:112-118; preclaim_frozen_either_asset | tecFROZEN | verified |
| Issuer without DefaultRipple (A4) | AMMCreate.cpp:120-136; preclaim_no_default_ripple_iou | terNO_RIPPLE | verified |
| XRP skips ripple check (A4) | AMMCreate.cpp:121-122; preclaim_xrp_skips_ripple_check | tesSUCCESS | verified |
| Missing issuer: ripple passes, clawback internal (A4) | AMMCreate.cpp:128,198-200; preclaim_missing_issuer_ripple_pass_clawback_internal | tecINTERNAL | verified |
| Liquid reserve zero (A4) | AMMCreate.cpp:138-145; preclaim_reserve_zero_insuf_reserve_line | tecINSUF_RESERVE_LINE | verified |
| XRP amount above liquid balance (A4) | AMMCreate.cpp:148-164; preclaim_insufficient_xrp_unfunded | tecUNFUNDED_AMM | verified |
| IOU holdings below amount (A4) | AMMCreate.cpp:150-164; preclaim_insufficient_iou_unfunded | tecUNFUNDED_AMM | verified |
| Self-issuer IOU exempt from holdings (A4) | AMMCreate.cpp:150-151; preclaim_self_issuer_iou_exempt | tesSUCCESS | verified |
| LP token as asset1 (A4) | AMMCreate.cpp:166-178; preclaim_lp_token_asset1_invalid | tecAMM_INVALID_TOKENS | verified |
| LP token as asset2 (A4) | AMMCreate.cpp:166-178; preclaim_lp_token_asset2_invalid | tecAMM_INVALID_TOKENS | verified |
| Vault feature address collision (A4) | AMMCreate.cpp:180-186; preclaim_vault_address_collision | terADDRESS_COLLISION | verified |
| No vault feature, no collision check (A4) | AMMCreate.cpp:180-186; preclaim_no_vault_feature_no_collision_check | tesSUCCESS | verified |
| Clawback amendment skips clawback check (A4) | AMMCreate.cpp:188-191; preclaim_clawback_feature_skips_check | tesSUCCESS | verified |
| Clawback issuer without amendment (A4) | AMMCreate.cpp:201-208; preclaim_clawback_issuer_no_permission | tecNO_PERMISSION | verified |
| XRP exempt from clawback check (A4) | AMMCreate.cpp:196-197; preclaim_clawback_xrp_exempt | tesSUCCESS | verified |
| Pseudo-account creation failure (A5) | AMMCreate.cpp:223-230; apply_pseudo_account_failure_passthrough | passthrough | verified |
| LP trust line already exists (A5) | AMMCreate.cpp:234-241; apply_lp_line_exists_duplicate | tecDUPLICATE | verified |
| Initial LP tokens sqrt(A*B) (A5) | AMMCreate.cpp:249-250; AMMHelpers.cpp:24-36; apply_lp_tokens_sqrt | 200 | verified |
| ltAMM fields, sorted issues (A5) | AMMCreate.cpp:252-258; apply_amm_fields_sorted_issues | fields | verified |
| Vote/auction init, non-zero fee (A5) | AMMUtils.cpp:339-384; apply_vote_auction_init_nonzero_fee | slots | verified |
| Vote/auction init, zero fee absent fields (A5) | AMMUtils.cpp:339-384; apply_vote_auction_init_zero_fee_absent | absent | verified |
| dirLink failure discards sandbox (A5) | AMMCreate.cpp:263-268,338-350; apply_dirlink_failure_sandbox_discarded | passthrough | verified |
| Send LP tokens failure (A5) | AMMCreate.cpp:271-277; apply_send_lpt_failure_passthrough | passthrough | verified |
| Send asset1 failure discards sandbox (A5) | AMMCreate.cpp:305-311,338-350; apply_send_asset1_failure_passthrough | passthrough | verified |
| Missing IOU line after send (A5) | AMMCreate.cpp:291-294; apply_missing_iou_line_internal | tecINTERNAL | verified |
| lsfAMMNode on IOU lines, not XRP (A5) | AMMCreate.cpp:289-300; LedgerFormats.h:169; apply_amm_node_flag_iou_not_xrp | flag | verified |
| Success applies sandbox, both order books (A5) | AMMCreate.cpp:321-350; apply_success_sandbox_and_order_books | tesSUCCESS | verified |
| Pseudo-account flags/balance/sequence (A5) | View.cpp:1221-1265; apply_pseudo_account_flags_and_sequence | account | verified |
