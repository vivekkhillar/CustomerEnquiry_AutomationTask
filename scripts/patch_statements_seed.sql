-- Add Jane Smith statement if missing (existing Docker volumes):
--   Get-Content scripts\patch_statements_seed.sql | docker exec -i banking_postgres psql -U banking_user -d banking_db

INSERT INTO statements (account_id, period, reference, download_url)
SELECT a.id, 'April 2026', 'STMT-APR-2026-9876543210',
       'https://bank.example/statements/STMT-APR-2026-9876543210.pdf'
FROM accounts a
WHERE a.account_number = '9876543210'
ON CONFLICT (account_id, period) DO NOTHING;
