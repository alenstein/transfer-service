-- Reporting queries. Business days and months are Harare calendar time.
SET TIME ZONE 'Africa/Harare';

-- (a) Transfers stuck in PENDING for more than an hour, oldest first.
SELECT t.id,
       c.name                       AS customer,
       r.name                       AS recipient,
       t.amount,
       t.created_at,
       date_trunc('second', now() - t.created_at) AS age
FROM transfers t
JOIN customers c  ON c.id = t.customer_id
JOIN recipients r ON r.id = t.recipient_id
WHERE t.status = 'PENDING'
  AND t.created_at < now() - interval '1 hour'
ORDER BY t.created_at;

-- (b) Amount sent and fees earned per customer this calendar month (PENDING and PAID only).
-- A half-open range keeps the index on created_at usable and avoids end-of-month edge cases.
SELECT c.id,
       c.name,
       count(*)      AS transfers,
       sum(t.amount) AS total_amount,
       sum(t.fee)    AS total_fees
FROM transfers t
JOIN customers c ON c.id = t.customer_id
WHERE t.status IN ('PENDING', 'PAID')
  AND t.created_at >= date_trunc('month', now())
  AND t.created_at <  date_trunc('month', now()) + interval '1 month'
GROUP BY c.id, c.name
ORDER BY total_amount DESC;

-- (c) Customers who have never sent a transfer.
SELECT c.id, c.name, c.email
FROM customers c
WHERE NOT EXISTS (SELECT 1 FROM transfers t WHERE t.customer_id = c.id)
ORDER BY c.id;
