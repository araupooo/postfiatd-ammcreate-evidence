# Postfiatd AMMCreate evidence pack

Pinned postfiatd `0085a1ff885d6a446369cf73a4430f75af22be55`. [FAKTA] Every source claim below
was read at that commit in a local checkout and cited by
file and line. [ANALISIS] The harness is a synthetic branch
model of those citations; it does not execute postfiatd.
[ESTIMASI] No live-network quantities are estimated.

Paths: transactors `src/xrpld/app/tx/detail/`, protocol
`include/xrpl/protocol/`, ledger `src/libxrpl/ledger/`,
misc `src/xrpld/app/misc/`. AMMCreate.cpp/.h and
Transactor.cpp/.h are transactor-detail files unless pathed.

## A1. Transactor, format, flags, feature gate

[FAKTA] `ttAMM_CREATE` is transaction type 35, delegatable,
gated on `featureAMM`, marked `createPseudoAcct`, with
`sfAmount`, `sfAmount2`, and `sfTradingFee` all required
(`include/xrpl/protocol/detail/transactions.macro:436-445`).
The class derives from `Transactor`, uses a `Normal`
consequences factory, and declares `checkExtraFeatures`,
`preflight`, `calculateBaseFee`, `preclaim`, and `doApply`
(`AMMCreate.h:57-81`).
[FAKTA] The gate runs before the transactor's own
preflight: `invokePreflight` returns `temDISABLED` when the
transaction type's feature is not enabled, then when
`checkExtraFeatures` fails, then flag-mask preflight, then
`T::preflight` (`Transactor.h:412-431`).
`AMMCreate::checkExtraFeatures` requires `ammEnabled`
(`AMMCreate.cpp:34-38`), which is `featureAMM` AND
`fixUniversalNumber` (`src/libxrpl/protocol/AMMCore.cpp:128-132`).
[ANALISIS] AMMCreate therefore needs both amendments; the
macro gate alone is not sufficient. `featureAMM` and
`fixUniversalNumber` are declared supported, default-yes
(`include/xrpl/protocol/detail/features.macro:85,90`); that
declaration alone does not establish enablement on any
live network.
[FAKTA] There are no AMMCreate-specific flags: the class
declares no `getFlagsMask` override (`AMMCreate.h:57-81`),
so the base `Transactor::getFlagsMask` returning
`tfUniversalMask` applies (`Transactor.cpp:303-306`).
[FAKTA] The base fee is one owner reserve:
`calculateBaseFee` delegates to `calculateOwnerReserveFee`
(`AMMCreate.cpp:74-79`), which returns the fee schedule's
`increment` (`Transactor.cpp:350-366`).
[FAKTA] Field numbers: `sfTradingFee` is UINT16 field 5,
`sfAmount2` AMOUNT field 11, `sfLPTokenBalance` AMOUNT
field 31, `sfAsset` ISSUE field 3, `sfAsset2` ISSUE field 4,
`sfAMMID` UINT256 field 14
(`include/xrpl/protocol/detail/sfields.macro:54,198,262,286,368-369`).

## A2. AMM ledger object

[FAKTA] The pool object is `ltAMM` (0x0079) with required
`sfAccount`, `sfLPTokenBalance`, `sfAsset`, `sfAsset2`,
`sfOwnerNode`; default `sfTradingFee`; optional
`sfVoteSlots`, `sfAuctionSlot`, `sfPreviousTxnID`,
`sfPreviousTxnLgrSeq`
(`include/xrpl/protocol/detail/ledger_entries.macro:391-402`).
[FAKTA] Its keylet hashes the AMM namespace with the two
issues in sorted (min, max) order, account then currency
for each (`src/libxrpl/protocol/Indexes.cpp:454-464`), so
the pair (A, B) and (B, A) name the same object.
[ANALISIS] One pool per unordered asset pair follows from
that key plus the preclaim duplicate check (A4).
[FAKTA] The header documents the design: the creator
receives LP tokens `sqrt(A * B)`, a pseudo-account holds
the pool assets, and the ltAMM object maps the pair hash
to that account (`AMMCreate.h:27-56`).

## A3. Preflight: asset pair, amounts, trading fee

[FAKTA] Identical issues (same currency AND issuer) return
`temBAD_AMM_TOKENS` (`AMMCreate.cpp:46-51`); the same
currency from different issuers is a different issue and
passes this check.
[FAKTA] Each amount is validated by `invalidAMMAmount`
with no pair constraint and zero invalid
(`AMMCreate.cpp:53-63`): a bad-currency sentinel returns
`temBAD_CURRENCY`, an XRP issue with a non-zero issuer
returns `temBAD_ISSUER`, and a negative or zero amount
returns `temBAD_AMOUNT`
(`src/libxrpl/protocol/AMMCore.cpp:65-105`).
[FAKTA] `sfTradingFee` above `TRADING_FEE_THRESHOLD`
returns `temBAD_FEE` (`AMMCreate.cpp:65-69`); the threshold
is 1000, commented 1%, with 1 = 0.001%
(`include/xrpl/protocol/AMMCore.h:31,96-104`). Fee 0 and
fee 1000 pass; 1001 fails. Otherwise preflight returns
`tesSUCCESS` (`AMMCreate.cpp:71`).

## A4. Preclaim: existing AMM, account and issuer checks

[FAKTA] Checks run in source order. An existing ltAMM for
the pair returns `tecDUPLICATE` (`AMMCreate.cpp:88-94`).
`requireAuth` is then checked for each issue and its
result returned unchanged on failure
(`AMMCreate.cpp:96-110`). A globally or individually
frozen asset returns `tecFROZEN` (`AMMCreate.cpp:112-118`).
[FAKTA] An IOU issuer without `lsfDefaultRipple` returns
`terNO_RIPPLE`; XRP skips this check, and a missing issuer
account also passes it (`AMMCreate.cpp:120-136`).
[FAKTA] Reserve for the LP-token trust line: liquid XRP
computed with one reserve increment must be positive,
else `tecINSUF_RESERVE_LINE` (`AMMCreate.cpp:138-145`;
code 122 at `include/xrpl/protocol/TER.h:288`).
[FAKTA] Funding: for XRP the liquid balance must cover the
amount; for an IOU the account's holdings (frozen read as
zero) must cover it, unless the account is the issuer
itself; failure is `tecUNFUNDED_AMM`
(`AMMCreate.cpp:147-164`; code 162 at `TER.h:328`).
[FAKTA] Creating a pool from LP tokens is rejected: if
either asset's issuer account carries `sfAMMID` (an AMM
pseudo-account), the result is `tecAMM_INVALID_TOKENS`
(`AMMCreate.cpp:166-178`; code 165 at `TER.h:331`).
[FAKTA] Under `featureSingleAssetVault` (declared
supported, default-no, `features.macro:52`), a zero
pseudo-account address for the pair returns retryable
`terADDRESS_COLLISION` (`AMMCreate.cpp:180-186`); without
that feature the check is not made here.
[FAKTA] Clawback: with `featureAMMClawback` enabled
(supported, default-yes, `features.macro:62`) preclaim
returns `tesSUCCESS` immediately (`AMMCreate.cpp:188-191`).
Without it, an issuer with `lsfAllowTrustLineClawback`
returns `tecNO_PERMISSION` (code 139, `TER.h:305`), a
missing issuer account returns `tecINTERNAL` (code 144,
`TER.h:310`), and XRP is exempt
(`AMMCreate.cpp:193-208`).

## A5. Apply: LP issuance, trust lines, AMM object, reserve

[FAKTA] `doApply` works in a `Sandbox` and applies it to
the raw view only when `applyCreate` reports success, so
a failed creation discards its partial writes
(`AMMCreate.cpp:338-350`).
[FAKTA] `applyCreate` first creates the pseudo-account
keyed by the AMM keylet with owner field `sfAMMID`;
failure returns that error unchanged
(`AMMCreate.cpp:221-232`). `createPseudoAccount` gives it
zero balance, sequence 0 under SingleAssetVault or
LendingProtocol else the ledger sequence, flags
`lsfDisableMaster | lsfDefaultRipple | lsfDepositAuth`,
and the `sfAMMID` link to the AMM key; a zero derived
address there is `tecDUPLICATE`
(`src/libxrpl/ledger/View.cpp:1221-1265`).
[ANALISIS] The pseudo-account cannot sign (master key
disabled, deposit authorization on), so pool assets move
only through transactor logic.
[FAKTA] The LP-token issue is derived from the two
currencies and the pseudo-account
(`AMMCreate.cpp:234-236`;
`src/libxrpl/protocol/AMMCore.cpp:42-63`: currency byte
0x03 plus 19 bytes of the hash of the sorted currencies).
An existing LP trust line on the pseudo-account returns
`tecDUPLICATE` (`AMMCreate.cpp:237-241`).
[FAKTA] Initial LP tokens are `sqrt(amount * amount2)`
(`AMMCreate.cpp:249-250`;
`src/xrpld/app/misc/detail/AMMHelpers.cpp:24-36`, rounding
downward under `fixAMMv1_3`).
[FAKTA] The ltAMM object is created with `sfAccount` =
pseudo-account, `sfLPTokenBalance` = the LP tokens, and
`sfAsset`/`sfAsset2` = the issues in sorted order
(`AMMCreate.cpp:252-258`). Fee/vote initialization gives
the creator the sole vote slot (weight 100000, trading
fee recorded only when non-zero) and the auction slot
(price zero LP tokens, expiration parent close + 24h,
discounted fee = fee/10 when that is non-zero); the
object's `sfTradingFee` is set only for a non-zero fee
(`AMMCreate.cpp:259-261`;
`src/xrpld/app/misc/detail/AMMUtils.cpp:339-384`;
constants at `AMMCore.h:34,38,45`).
[FAKTA] The object is linked into the pseudo-account's
owner directory (`dirLink`, failure returned unchanged)
and inserted (`AMMCreate.cpp:263-269`); `sfOwnerNode` is
the required owner-directory field (A2).
[FAKTA] LP tokens are then sent from the pseudo-account
to the creator, creating the creator's LP trust line
through `accountSend`; failure returns that result
(`AMMCreate.cpp:271-277`). The comment notes AMM-created
trust lines have zero credit limit (`AMMCreate.cpp:243-247`).
[FAKTA] Each pool asset is sent from creator to
pseudo-account with transfer fee waived; for an IOU the
resulting trust line is flagged `lsfAMMNode`
(0x01000000, `include/xrpl/protocol/LedgerFormats.h:169`),
and a missing line after the send is `tecINTERNAL`
(`AMMCreate.cpp:279-319`). Asset1 is sent before asset2,
so an asset2 failure still discards the whole sandbox.
[FAKTA] On success both order books (A->B and B->A at the
pool rates) are registered if absent, and
`{tesSUCCESS, true}` is returned (`AMMCreate.cpp:321-335`).
[ANALISIS] Reserve/owner-count cost to the creator is
front-loaded: one owner-reserve increment as the base fee
(A1) plus the preclaim liquid-reserve requirement for the
new LP trust line (A4); the pseudo-account itself is
created reserve-exempt by construction (zero balance,
flags above).

## A6. Result codes and negative cases

[FAKTA] Malformed-class (preflight): `temDISABLED`
(feature gate), `temINVALID_FLAG` (non-universal flag),
`temBAD_AMM_TOKENS`, `temBAD_CURRENCY`, `temBAD_ISSUER`,
`temBAD_AMOUNT`, `temBAD_FEE` (A1, A3; declarations at
`TER.h:89-93,114,129`).
[FAKTA] Claim-class (preclaim/apply): `tecDUPLICATE`
(149), `tecFROZEN` (137), `tecINSUF_RESERVE_LINE` (122),
`tecUNFUNDED_AMM` (162), `tecAMM_INVALID_TOKENS` (165),
`tecNO_PERMISSION` (139), `tecINTERNAL` (144)
(`TER.h:288,303,305,310,315,328,331`), plus passthrough
results from `requireAuth`, pseudo-account creation,
`dirLink`, and `accountSend`, and retryable
`terNO_RIPPLE` / `terADDRESS_COLLISION` (`TER.h:224,228`).
[ANALISIS] Negative-case summary: same-issue pair, zero
or negative amount, fee above 1%, duplicate pair,
unauthorized or frozen asset, non-rippling issuer,
insufficient reserve or funds, LP token as pool asset,
clawback issuer without the clawback amendment, and
apply-time collisions all fail before any sandbox write
is committed (A3-A5).

## What this does not prove

- The harness is a synthetic branch model of the cited
  lines; it does not execute postfiatd, `accountSend`
  trust-line creation, `requireAuth`/`isFrozen` internals,
  reserve arithmetic in drops, or ledger insertion, and
  does not observe a ledger.
- LP-token amounts are modelled with exact square roots;
  Number rounding under `fixAMMv1_3` and STAmount
  exponent/mantissa limits are not computed.
- Amendment enablement (`featureAMM`, `fixUniversalNumber`,
  `featureAMMClawback`, `featureSingleAssetVault`) on any
  live network is not established; both gate branches are
  documented from source.
- Delegation permission semantics for a delegatable
  AMMCreate are cited at format level only, not modelled.
- AMMDeposit/Withdraw/Vote/Bid/Delete, offer crossing
  against the pool, and invariant checkers over AMM state
  are out of scope.
