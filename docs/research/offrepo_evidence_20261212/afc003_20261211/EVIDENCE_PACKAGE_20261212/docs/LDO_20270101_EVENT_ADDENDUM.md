# LDO addendum: the 2027-01-01 vesting event, transferability vs selling pressure (2026-12-12)

## What is established (SHOWN, `ldo_governance/ldo_revoke_receipt.json`, `ldo_reassigned_vestings.json`, `small_checks2.json`)
- **2025-12-25 13:15:59 UTC:** 48,934,690.0011 LDO at 0xa8107de4… re-locked by the revesting contract (cliff 2026-12-25, end 2027-12-25, revocable).
- **2026-01-01 14:10:47 UTC:** a DAO vote (`executeVote` on the Aragon Voting contract, block 24,140,293) **revoked** that entry, returning the full amount to the TokenManager, and in the same transaction **assigned ten new vestings**: 10,000,000; seven × 5,000,000; 2,000,000; 1,934,690.0011.
- **Each new vesting:** start 2026-01-01 00:00 UTC, **cliff = end = 2027-01-01 00:00 UTC**. All ten balances are intact at block 26,531,541 (2026-11-30).

## What it means: scheduled transferability, not selling
- **Transferability:** on 2027-01-01 00:00 UTC, 48,934,690 LDO (≈4.9% of the 1,000,000,000 supply) becomes transferable at once (scheduled; not cumulative over time).
- **Selling pressure: unknown.** Nothing in the evidence shows the holders will sell. Recipients are unidentified. Holders may keep the tokens, delegate, stake, or move them to custody. **All ten new vestings are revocable** (SHOWN: `revokable = 1` in each holder's single entry), so the DAO can still revoke them before 2027-01-01, as it did with the 2025-12-25 entry, and the event may not occur as scheduled.
- **Measuring it afterwards** would need the ten holders' transfers after 2027-01-01 and their destinations, separating exchange deposits, market-maker transfers and internal moves. Branch V's universe doesn't include LDO, so the collector **will not record this event automatically**. Adding it would be a scope change and isn't authorized.
- **The forum text conflicts with the chain:** the forum describes 2 years with a 1-year cliff; the effective on-chain schedule after the 2026-01-01 vote is a single cliff on 2027-01-01. Both are preserved; the chain governs what is transferable.
