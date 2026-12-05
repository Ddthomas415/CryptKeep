# Smoke-run verification queries for milestone rows 5-6 (Claude, 2026-11-16T08:3xZ). Run on the read-only copies.
Schema read from `storage/paper_trading_sqlite.py` 22-70 and `storage/intent_queue_sqlite.py` 18-60. All queries are
`sqlite3 -readonly`; `ATTACH` the two copies as `p` (paper_trading) and `q` (intent_queue). Expected values are what
PASS means; any other value is recorded with the row ids.

```sql
-- 0. Integrity
PRAGMA p.integrity_check; PRAGMA q.integrity_check;                      -- expect: ok, ok

-- 1. Intent → order → fill linkage (every filled intent has exactly one order and ≥ 1 fill; every order has an intent)
SELECT i.intent_id, i.status, o.order_id, COUNT(f.fill_id) AS fills
FROM q.trade_intents i LEFT JOIN p.paper_orders o ON o.client_order_id = i.client_order_id
LEFT JOIN p.paper_fills f ON f.order_id = o.order_id
GROUP BY i.intent_id HAVING (i.status='filled' AND (o.order_id IS NULL OR fills=0))
                         OR (i.status<>'filled' AND fills>0);                 -- expect: no rows
SELECT o.order_id FROM p.paper_orders o LEFT JOIN q.trade_intents i ON i.client_order_id=o.client_order_id
WHERE i.intent_id IS NULL;                                                    -- expect: no rows (no order without an intent)

-- 2. No duplicate fills per order for market orders (R8)
SELECT order_id, COUNT(*) c FROM p.paper_fills GROUP BY order_id HAVING c>1;  -- expect: no rows (unless partial fills are modelled; then list)

-- 3. Cash reconciliation to the cent (fee-inclusive; quote currency USD)
WITH s AS (SELECT CAST(v AS REAL) AS cash FROM p.paper_state WHERE k='cash_quote'),
     start AS (SELECT 1000.0 AS cash0),   -- profile starting_cash_quote; replace if the account was seeded differently
     flows AS (SELECT SUM(CASE WHEN o.side='buy'  THEN -(f.price*f.qty) - f.fee
                               WHEN o.side='sell' THEN  (f.price*f.qty) - f.fee END) AS net
               FROM p.paper_fills f JOIN p.paper_orders o ON o.order_id=f.order_id)
SELECT ROUND(s.cash,2) AS ledger_cash, ROUND(start.cash0 + COALESCE(flows.net,0),2) AS recomputed,
       ROUND(s.cash - (start.cash0 + COALESCE(flows.net,0)),2) AS diff FROM s, start, flows;   -- expect: diff = 0.00

-- 4. Holdings reconcile to fills
SELECT o.symbol, ROUND(SUM(CASE o.side WHEN 'buy' THEN f.qty ELSE -f.qty END),10) AS from_fills,
       ROUND(COALESCE(pp.qty,0),10) AS position
FROM p.paper_fills f JOIN p.paper_orders o ON o.order_id=f.order_id
LEFT JOIN p.paper_positions pp ON pp.symbol=o.symbol GROUP BY o.symbol
HAVING ABS(from_fills-position) > 1e-9;                                         -- expect: no rows

-- 5. Fee rate on every fill equals the profile (50 bps)
SELECT f.fill_id, ROUND(f.fee/(f.price*f.qty)*10000,3) AS bps FROM p.paper_fills f
WHERE ABS(f.fee/(f.price*f.qty)*10000 - 50) > 0.01;                              -- expect: no rows

-- 6. Quote identity and sizing evidence on BUY intents
SELECT intent_id FROM q.trade_intents WHERE side='buy' AND status='filled'
  AND (json_extract(meta,'$.paper_entry_sizing') IS NULL OR json_extract(meta,'$.sizing_evidence.market_rules.sha256') IS NULL);  -- expect: no rows (field names per paper_cash_entry evidence: policy/basis/market_rules)
SELECT order_id FROM p.paper_orders WHERE status='filled'
  AND json_extract(meta_json,'$.snapshot_quote.ts_ms') IS NULL;                   -- expect: no rows (quote identity on fills; key per engine meta)

-- 7. Refusals by reason (information, not pass/fail)
SELECT last_error, COUNT(*) FROM q.trade_intents WHERE status IN ('rejected','expired') GROUP BY last_error ORDER BY 2 DESC;
SELECT reason, COUNT(*) FROM q.paper_buy_events GROUP BY reason ORDER BY 2 DESC;

-- 8. Pending exits never dropped (R12): every paper_exit_events root ends filled or superseded
SELECT * FROM q.paper_exit_events WHERE status NOT IN ('filled','superseded') ;   -- expect: no rows at the end of a stopped run (pending allowed only if the run was stopped mid-retry; list them)
```
Field names in queries 6 and 8 must be confirmed against `paper_cash_entry.size_paper_entry` evidence keys
(`policy`, `basis`, `market_rules.sha256`) and the engine's fill meta before use; they are written from the code read
on 2026-11-15/16 and are the first thing Claude re-checks on the real copy.
