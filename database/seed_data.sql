-- Customers
CREATE TABLE IF NOT EXISTS customers (
    id SERIAL PRIMARY KEY,
    full_name VARCHAR(100) NOT NULL,
    email VARCHAR(150)
);

CREATE TABLE IF NOT EXISTS accounts (
    id SERIAL PRIMARY KEY,
    customer_id INT REFERENCES customers(id),
    account_number VARCHAR(20) UNIQUE NOT NULL,
    available_balance NUMERIC(15, 2) NOT NULL,
    currency VARCHAR(10) DEFAULT 'INR'
);

CREATE TABLE IF NOT EXISTS cards (
    id SERIAL PRIMARY KEY,
    customer_id INT REFERENCES customers(id),
    card_number VARCHAR(20) UNIQUE NOT NULL
);

CREATE TABLE IF NOT EXISTS card_transactions (
    id SERIAL PRIMARY KEY,
    card_id INT REFERENCES cards(id),
    txn_date DATE NOT NULL,
    merchant VARCHAR(100),
    amount NUMERIC(15, 2) NOT NULL
);

CREATE TABLE IF NOT EXISTS statements (
    id SERIAL PRIMARY KEY,
    account_id INT REFERENCES accounts(id),
    period VARCHAR(50) NOT NULL,
    reference VARCHAR(100),
    download_url TEXT,
    UNIQUE(account_id, period)
);

-- Seed data (Scenarios 1–5)
INSERT INTO customers (full_name, email) VALUES
  ('John Doe', 'john@example.com'),
  ('Jane Smith', 'jane@example.com');

INSERT INTO accounts (customer_id, account_number, available_balance) VALUES
  (1, '1234567890', 125000.00),
  (2, '9876543210', 45230.50);

INSERT INTO cards (customer_id, card_number) VALUES
  (1, '4567890123456789'),
  (1, '4567XXXX8901'),
  (2, '987654321');

INSERT INTO card_transactions (card_id, txn_date, merchant, amount) VALUES
  (1, '2026-04-28', 'Amazon', 2499.00),
  (1, '2026-04-25', 'Swiggy', 650.00),
  (1, '2026-04-20', 'Shell Petrol', 3200.00),
  (2, '2026-04-28', 'Amazon', 2499.00),
  (2, '2026-04-27', 'Flipkart', 1899.00),
  (2, '2026-04-25', 'Swiggy', 650.00),
  (2, '2026-04-22', 'Uber', 450.00),
  (2, '2026-04-18', 'DMart', 3100.00),
  (3, '2026-04-27', 'Flipkart', 5200.00);

-- statements.account_id -> accounts.id -> customers.id
-- (1) John Doe / 1234567890  (2) Jane Smith / 9876543210
INSERT INTO statements (account_id, period, reference, download_url) VALUES
  (1, 'April 2026', 'STMT-APR-2026-1234567890',
   'https://bank.example/statements/STMT-APR-2026-1234567890.pdf'),
  (2, 'April 2026', 'STMT-APR-2026-9876543210',
   'https://bank.example/statements/STMT-APR-2026-9876543210.pdf');