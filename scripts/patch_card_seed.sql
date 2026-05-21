-- Run on an existing Postgres volume (seed only runs on first docker init):
--   docker exec -i banking_postgres psql -U banking_user -d banking_db < scripts/patch_card_seed.sql

DELETE FROM card_transactions
WHERE card_id = (SELECT id FROM cards WHERE card_number = '4567XXXX8901');

INSERT INTO card_transactions (card_id, txn_date, merchant, amount)
SELECT c.id, v.txn_date, v.merchant, v.amount
FROM cards c
CROSS JOIN (VALUES
  ('2026-04-28'::date, 'Amazon', 2499.00),
  ('2026-04-27', 'Flipkart', 1899.00),
  ('2026-04-25', 'Swiggy', 650.00),
  ('2026-04-22', 'Uber', 450.00),
  ('2026-04-18', 'DMart', 3100.00)
) AS v(txn_date, merchant, amount)
WHERE c.card_number = '4567XXXX8901';
