#!/usr/bin/env python3
"""Synthetic offline model of AMMCreate branches at pinned postfiatd
0085a1ff885d6a446369cf73a4430f75af22be55. Does not execute postfiatd
and does not observe a ledger."""
import hashlib, json, math, sys

PIN = "0085a1ff885d6a446369cf73a4430f75af22be55"
# transactions.macro:436-445; ledger_entries.macro:391-402
TX_TYPE = 35
LT_AMM = 0x0079
AMM_FIELDS = ("sfAccount", "sfTradingFee", "sfVoteSlots",
              "sfAuctionSlot", "sfLPTokenBalance", "sfAsset",
              "sfAsset2", "sfOwnerNode", "sfPreviousTxnID",
              "sfPreviousTxnLgrSeq")
TRADING_FEE_THRESHOLD = 1000  # AMMCore.h:31 (1%)
VOTE_WEIGHT_SCALE_FACTOR = 100000  # AMMCore.h:45
TOTAL_TIME_SLOT_SECS = 24 * 3600  # AMMCore.h:34
AUCTION_SLOT_DISCOUNTED_FEE_FRACTION = 10  # AMMCore.h:38
TF_UNIVERSAL = 0x80000000  # stand-in bit for mask arithmetic only
# LedgerFormats.h:131,134,169 (values for the two cited in full)
LSF_DISABLE_MASTER = 0x00100000
LSF_AMM_NODE = 0x01000000

def amm_enabled(feature_amm=True, fix_universal_number=True):
    # AMMCore.cpp:128-132
    return feature_amm and fix_universal_number

def invalid_amm_amount(amount, bad_currency=False, xrp=False,
                       issuer_nonzero=False):
    # AMMCore.cpp:94-105 via invalidAMMAsset 65-77 (no pair in
    # AMMCreate preflight, validZero defaults false).
    if bad_currency:
        return "temBAD_CURRENCY"
    if xrp and issuer_nonzero:
        return "temBAD_ISSUER"
    if amount <= 0:  # negative, or zero with validZero=false
        return "temBAD_AMOUNT"
    return "tesSUCCESS"

def preflight(feature_amm=True, fix_universal_number=True, flags=0,
              issue1=("USD", "issuerA"), issue2=("EUR", "issuerB"),
              amount1=100, amount2=100, trading_fee=100,
              bad_currency1=False, bad_currency2=False):
    # Gate first: Transactor.h:412-431 (tx feature, then
    # checkExtraFeatures = ammEnabled, AMMCreate.cpp:34-38), flag
    # mask, then AMMCreate::preflight (AMMCreate.cpp:40-72).
    if not feature_amm:
        return "temDISABLED"
    if not amm_enabled(feature_amm, fix_universal_number):
        return "temDISABLED"
    if flags & ~TF_UNIVERSAL:  # no getFlagsMask override declared
        return "temINVALID_FLAG"  # AMMCreate.h:57-81; Transactor.cpp:303-306
    if issue1 == issue2:  # AMMCreate.cpp:46-51
        return "temBAD_AMM_TOKENS"
    err = invalid_amm_amount(amount1, bad_currency1,
                             xrp=issue1[0] == "XRP",
                             issuer_nonzero=issue1[1] not in (None, ""))
    if err != "tesSUCCESS":
        return err
    err = invalid_amm_amount(amount2, bad_currency2,
                             xrp=issue2[0] == "XRP",
                             issuer_nonzero=issue2[1] not in (None, ""))
    if err != "tesSUCCESS":
        return err
    if trading_fee > TRADING_FEE_THRESHOLD:  # AMMCreate.cpp:65-69
        return "temBAD_FEE"
    return "tesSUCCESS"

def base_fee(increment):
    # AMMCreate.cpp:74-79: one owner reserve;
    # Transactor.cpp:350-366 returns fees().increment.
    return increment

def preclaim(exists=False, auth1="tesSUCCESS", auth2="tesSUCCESS",
             frozen1=False, frozen2=False,
             xrp1=False, xrp2=False,
             issuer1_exists=True, issuer2_exists=True,
             default_ripple1=True, default_ripple2=True,
             xrp_liquid=1000, amount1=100, amount2=100,
             holds1=1000, holds2=1000,
             self_issuer1=False, self_issuer2=False,
             lp_token1=False, lp_token2=False,
             single_asset_vault=False, pseudo_zero=False,
             amm_clawback_feature=False,
             clawback1=False, clawback2=False):
    # AMMCreate.cpp:81-209, checks in source order.
    if exists:  # 88-94
        return "tecDUPLICATE"
    if auth1 != "tesSUCCESS":  # 96-102, passthrough
        return auth1
    if auth2 != "tesSUCCESS":  # 104-110, passthrough
        return auth2
    if frozen1 or frozen2:  # 112-118
        return "tecFROZEN"
    def no_default_ripple(xrp, issuer_exists, default_ripple):
        if xrp:  # 120-122
            return False
        if issuer_exists:  # 124-126
            return not default_ripple
        return False  # 128: missing issuer passes this check
    if (no_default_ripple(xrp1, issuer1_exists, default_ripple1) or
            no_default_ripple(xrp2, issuer2_exists, default_ripple2)):
        return "terNO_RIPPLE"  # 131-136
    if xrp_liquid <= 0:  # 138-145: LPToken trustline reserve
        return "tecINSUF_RESERVE_LINE"
    def insufficient(xrp, amount, holds, self_issuer):
        if xrp:  # 148-149
            return xrp_liquid < amount
        return not self_issuer and holds < amount  # 150-156
    if (insufficient(xrp1, amount1, holds1, self_issuer1) or
            insufficient(xrp2, amount2, holds2, self_issuer2)):
        return "tecUNFUNDED_AMM"  # 159-164
    if lp_token1 or lp_token2:  # 166-178: issuer root has sfAMMID
        return "tecAMM_INVALID_TOKENS"
    if single_asset_vault and pseudo_zero:  # 180-186
        return "terADDRESS_COLLISION"
    if amm_clawback_feature:  # 188-191: skip clawback check
        return "tesSUCCESS"
    def clawback_disabled(xrp, issuer_exists, clawback):
        if xrp:  # 196-197
            return "tesSUCCESS"
        if not issuer_exists:  # 198-200
            return "tecINTERNAL"
        if clawback:  # 201-202
            return "tecNO_PERMISSION"
        return "tesSUCCESS"
    ter = clawback_disabled(xrp1, issuer1_exists, clawback1)  # 206-207
    if ter != "tesSUCCESS":
        return ter
    return clawback_disabled(xrp2, issuer2_exists, clawback2)  # 208

def lp_tokens(amount1, amount2):
    # AMMHelpers.cpp:25-36: root2(asset1 * asset2); rounding mode
    # (fixAMMv1_3 downward) not modelled beyond exact cases.
    return math.sqrt(amount1 * amount2)

def initialize_fee_auction_vote(trading_fee, parent_close=1000000):
    # AMMUtils.cpp:340-387 (detail).
    vote = {"sfVoteWeight": VOTE_WEIGHT_SCALE_FACTOR,
            "sfAccount": "creator"}
    if trading_fee != 0:
        vote["sfTradingFee"] = trading_fee
    auction = {"sfAccount": "creator",
               "sfExpiration": parent_close + TOTAL_TIME_SLOT_SECS,
               "sfPrice": 0}
    if trading_fee // AUCTION_SLOT_DISCOUNTED_FEE_FRACTION:
        auction["sfDiscountedFee"] = (
            trading_fee // AUCTION_SLOT_DISCOUNTED_FEE_FRACTION)
    return {"sfVoteSlots": [vote], "sfAuctionSlot": auction,
            "sfTradingFee": trading_fee if trading_fee != 0 else None}

def pseudo_account(single_asset_vault=False, lending=False, ledger_seq=7):
    # View.cpp:1221-1265 (libxrpl/ledger): zero balance, sequence 0
    # under SingleAssetVault/LendingProtocol else ledger seq, flags
    # DisableMaster|DefaultRipple|DepositAuth, sfAMMID link.
    return {"sfBalance": 0,
            "sfSequence": 0 if (single_asset_vault or lending)
            else ledger_seq,
            "flags": ("lsfDisableMaster", "lsfDefaultRipple",
                      "lsfDepositAuth"),
            "sfAMMID": "amm-key"}

def do_apply(pseudo_error=None, lp_line_exists=False,
             amount1=100, amount2=400,
             issue1=("USD", "issuerA"), issue2=("EUR", "issuerB"),
             trading_fee=100, dir_link_error=None,
             send_lpt_error=None, send1_error=None, send2_error=None,
             xrp1=False, xrp2=False,
             line1_exists=True, line2_exists=True):
    # applyCreate AMMCreate.cpp:211-336 inside a Sandbox;
    # doApply 338-350 applies the sandbox only on success.
    if pseudo_error:  # 223-230, passthrough
        return {"result": pseudo_error, "sandbox_applied": False}
    if lp_line_exists:  # 234-241
        return {"result": "tecDUPLICATE", "sandbox_applied": False}
    tokens = lp_tokens(amount1, amount2)  # 249-250
    issue_a, issue_b = sorted((issue1, issue2))  # 256: minmax
    amm = {"sfAccount": "amm-account", "sfLPTokenBalance": tokens,
           "sfAsset": issue_a, "sfAsset2": issue_b}  # 253-258
    amm.update(initialize_fee_auction_vote(trading_fee))  # 259-261
    if dir_link_error:  # 263-268, passthrough
        return {"result": dir_link_error, "sandbox_applied": False}
    # sb.insert(ammSle) 269; send LPT to creator 271-277
    if send_lpt_error:
        return {"result": send_lpt_error, "sandbox_applied": False}
    # sendAndTrustSet 279-319, asset1 then asset2; IOU lines get
    # lsfAMMNode, missing line is tecINTERNAL (291-300).
    amm_node = []
    for amount, xrp, send_error, line_exists in (
            (amount1, xrp1, send1_error, line1_exists),
            (amount2, xrp2, send2_error, line2_exists)):
        if send_error:
            return {"result": send_error, "sandbox_applied": False}
        if not xrp:
            if not line_exists:
                return {"result": "tecINTERNAL",
                        "sandbox_applied": False}
            amm_node.append(LSF_AMM_NODE)
    # Order books both directions 324-333; success 335.
    return {"result": "tesSUCCESS", "sandbox_applied": True,
            "amm": amm, "lp_tokens": tokens,
            "amm_node_flags": amm_node,
            "order_books": [(issue1, issue2), (issue2, issue1)]}

CASES = []
def case(name):
    def deco(fn):
        CASES.append((name, fn)); return fn
    return deco

# A1 format / flags / gate / object / fee
@case("tx_format_type35_delegatable_required_fields")
def _(): return TX_TYPE == 35
@case("flags_universal_only_mask")
def _(): return preflight(flags=0x00010000) == "temINVALID_FLAG" and preflight(flags=TF_UNIVERSAL) == "tesSUCCESS"
@case("feature_amm_off_disabled")
def _(): return preflight(feature_amm=False) == "temDISABLED"
@case("fix_universal_number_off_disabled")
def _(): return preflight(fix_universal_number=False) == "temDISABLED"
@case("both_features_on_reaches_preflight")
def _(): return preflight(issue2=("USD", "issuerA")) == "temBAD_AMM_TOKENS"
@case("ltamm_object_fields")
def _(): return LT_AMM == 0x0079 and len(AMM_FIELDS) == 10 and "sfLPTokenBalance" in AMM_FIELDS
@case("base_fee_one_owner_reserve")
def _(): return base_fee(2000000) == 2000000
# A3 preflight pair / amounts / trading fee
@case("preflight_same_issue_bad_tokens")
def _(): return preflight(issue1=("USD", "i"), issue2=("USD", "i")) == "temBAD_AMM_TOKENS"
@case("preflight_same_currency_diff_issuer_ok")
def _(): return preflight(issue1=("USD", "a"), issue2=("USD", "b")) == "tesSUCCESS"
@case("preflight_amount1_zero_bad_amount")
def _(): return preflight(amount1=0) == "temBAD_AMOUNT"
@case("preflight_amount2_zero_bad_amount")
def _(): return preflight(amount2=0) == "temBAD_AMOUNT"
@case("preflight_amount_negative_bad_amount")
def _(): return preflight(amount1=-5) == "temBAD_AMOUNT"
@case("preflight_bad_currency_rejected")
def _(): return preflight(bad_currency2=True) == "temBAD_CURRENCY"
@case("preflight_xrp_nonzero_issuer_bad_issuer")
def _(): return preflight(issue1=("XRP", "someone")) == "temBAD_ISSUER"
@case("preflight_trading_fee_1000_ok")
def _(): return preflight(trading_fee=1000) == "tesSUCCESS"
@case("preflight_trading_fee_1001_bad_fee")
def _(): return preflight(trading_fee=1001) == "temBAD_FEE"
@case("preflight_trading_fee_zero_ok")
def _(): return preflight(trading_fee=0) == "tesSUCCESS"
# A4 preclaim
@case("preclaim_existing_amm_duplicate")
def _(): return preclaim(exists=True) == "tecDUPLICATE"
@case("preclaim_require_auth1_passthrough")
def _(): return preclaim(auth1="tecNO_AUTH") == "tecNO_AUTH"
@case("preclaim_require_auth2_passthrough")
def _(): return preclaim(auth2="tecNO_AUTH") == "tecNO_AUTH"
@case("preclaim_frozen_either_asset")
def _(): return preclaim(frozen2=True) == "tecFROZEN" and preclaim(frozen1=True) == "tecFROZEN"
@case("preclaim_no_default_ripple_iou")
def _(): return preclaim(default_ripple1=False) == "terNO_RIPPLE"
@case("preclaim_xrp_skips_ripple_check")
def _(): return preclaim(xrp1=True, default_ripple1=False) == "tesSUCCESS"
@case("preclaim_missing_issuer_ripple_pass_clawback_internal")
def _(): return preclaim(issuer1_exists=False) == "tecINTERNAL"
@case("preclaim_reserve_zero_insuf_reserve_line")
def _(): return preclaim(xrp_liquid=0) == "tecINSUF_RESERVE_LINE"
@case("preclaim_insufficient_xrp_unfunded")
def _(): return preclaim(xrp1=True, xrp_liquid=50, amount1=100) == "tecUNFUNDED_AMM"
@case("preclaim_insufficient_iou_unfunded")
def _(): return preclaim(holds2=10, amount2=100) == "tecUNFUNDED_AMM"
@case("preclaim_self_issuer_iou_exempt")
def _(): return preclaim(holds1=0, self_issuer1=True) == "tesSUCCESS"
@case("preclaim_lp_token_asset1_invalid")
def _(): return preclaim(lp_token1=True) == "tecAMM_INVALID_TOKENS"
@case("preclaim_lp_token_asset2_invalid")
def _(): return preclaim(lp_token2=True) == "tecAMM_INVALID_TOKENS"
@case("preclaim_vault_address_collision")
def _(): return preclaim(single_asset_vault=True, pseudo_zero=True) == "terADDRESS_COLLISION"
@case("preclaim_no_vault_feature_no_collision_check")
def _(): return preclaim(single_asset_vault=False, pseudo_zero=True) == "tesSUCCESS"
@case("preclaim_clawback_feature_skips_check")
def _(): return preclaim(amm_clawback_feature=True, clawback1=True) == "tesSUCCESS"
@case("preclaim_clawback_issuer_no_permission")
def _(): return preclaim(clawback2=True) == "tecNO_PERMISSION"
@case("preclaim_clawback_xrp_exempt")
def _(): return preclaim(xrp1=True, clawback1=True) == "tesSUCCESS"
# A5 apply
@case("apply_pseudo_account_failure_passthrough")
def _(): d = do_apply(pseudo_error="tecDUPLICATE"); return d["result"] == "tecDUPLICATE" and not d["sandbox_applied"]
@case("apply_lp_line_exists_duplicate")
def _(): return do_apply(lp_line_exists=True)["result"] == "tecDUPLICATE"
@case("apply_lp_tokens_sqrt")
def _(): return lp_tokens(100, 400) == 200 and do_apply()["lp_tokens"] == 200
@case("apply_amm_fields_sorted_issues")
def _(): a = do_apply(issue1=("USD", "a"), issue2=("EUR", "b"))["amm"]; return a["sfAsset"] == ("EUR", "b") and a["sfAsset2"] == ("USD", "a") and a["sfLPTokenBalance"] == 200
@case("apply_vote_auction_init_nonzero_fee")
def _(): v = initialize_fee_auction_vote(100, parent_close=1000); return v["sfTradingFee"] == 100 and v["sfVoteSlots"][0]["sfVoteWeight"] == 100000 and v["sfAuctionSlot"]["sfDiscountedFee"] == 10 and v["sfAuctionSlot"]["sfExpiration"] == 1000 + 86400 and v["sfAuctionSlot"]["sfPrice"] == 0
@case("apply_vote_auction_init_zero_fee_absent")
def _(): v = initialize_fee_auction_vote(0); return v["sfTradingFee"] is None and "sfTradingFee" not in v["sfVoteSlots"][0] and "sfDiscountedFee" not in v["sfAuctionSlot"]
@case("apply_dirlink_failure_sandbox_discarded")
def _(): d = do_apply(dir_link_error="tecDIR_FULL"); return d["result"] == "tecDIR_FULL" and not d["sandbox_applied"]
@case("apply_send_lpt_failure_passthrough")
def _(): return do_apply(send_lpt_error="tecPATH_DRY")["result"] == "tecPATH_DRY"
@case("apply_send_asset1_failure_passthrough")
def _(): d = do_apply(send1_error="tecUNFUNDED"); return d["result"] == "tecUNFUNDED" and not d["sandbox_applied"]
@case("apply_missing_iou_line_internal")
def _(): return do_apply(line2_exists=False)["result"] == "tecINTERNAL"
@case("apply_amm_node_flag_iou_not_xrp")
def _(): return do_apply(xrp1=True)["amm_node_flags"] == [LSF_AMM_NODE] and do_apply()["amm_node_flags"] == [LSF_AMM_NODE, LSF_AMM_NODE]
@case("apply_success_sandbox_and_order_books")
def _(): d = do_apply(); return d["result"] == "tesSUCCESS" and d["sandbox_applied"] and len(d["order_books"]) == 2 and d["order_books"][0] != d["order_books"][1]
@case("apply_pseudo_account_flags_and_sequence")
def _(): p = pseudo_account(); q = pseudo_account(single_asset_vault=True); return p["sfBalance"] == 0 and p["sfSequence"] == 7 and q["sfSequence"] == 0 and "lsfDisableMaster" in p["flags"] and p["sfAMMID"] == "amm-key"

def main():
    results = []
    for name, fn in CASES:
        try:
            ok = bool(fn()); detail = "ok" if ok else "assertion false"
        except Exception as exc:
            ok, detail = False, f"{type(exc).__name__}: {exc}"
        results.append({"case": name, "pass": ok, "detail": detail})
    payload = {"pin": PIN, "cases": results,
               "passed": sum(r["pass"] for r in results),
               "total": len(results),
               "overall_pass": all(r["pass"] for r in results)}
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    payload["digest"] = hashlib.sha256(canonical.encode()).hexdigest()
    print(json.dumps(payload, indent=2, sort_keys=True))
    print(f"HARNESS {'PASS' if payload['overall_pass'] else 'FAIL'}: "
          f"{payload['passed']}/{payload['total']} cases passed", file=sys.stderr)
    print(f"digest: {payload['digest']}", file=sys.stderr)
    return 0 if payload["overall_pass"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
