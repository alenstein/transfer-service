-- Demo data. Dates are relative to now() so the reporting queries always have something to show.
-- Fees use the same rule as the API: 3%, minimum 2.00, rounded half-up to the cent.

INSERT INTO customers (name, email, created_at) VALUES
    ('Tendai Moyo',  'tendai.moyo@example.com',  now() - interval '120 days'),
    ('Rudo Dube',    'rudo.dube@example.com',    now() - interval '90 days'),
    ('Farai Chirwa', 'farai.chirwa@example.com', now() - interval '60 days'),
    ('Nyasha Zulu',  'nyasha.zulu@example.com',  now() - interval '30 days');

INSERT INTO recipients (customer_id, name, account_details, created_at)
SELECT c.id, v.name, v.account_details, now() - interval '30 days'
FROM (VALUES
    ('tendai.moyo@example.com',  'Chipo Moyo',      'EcoCash 0771000001'),
    ('tendai.moyo@example.com',  'Tatenda Ncube',   'CBZ 4100000002'),
    ('rudo.dube@example.com',    'Kuda Dube',       'EcoCash 0772000003'),
    ('farai.chirwa@example.com', 'Tafadzwa Chirwa', 'Stanbic 9140000004'),
    ('nyasha.zulu@example.com',  'Blessing Zulu',   'EcoCash 0773000005')
) AS v (customer_email, name, account_details)
JOIN customers c ON c.email = v.customer_email;

-- Nyasha Zulu has a recipient but never sends.
INSERT INTO transfers (customer_id, recipient_id, amount, fee, total, status, created_at, updated_at)
SELECT r.customer_id, r.id, v.amount, f.fee, v.amount + f.fee, v.status,
       now() - v.age, now() - v.age
FROM (VALUES
    ('Chipo Moyo',      150.00, 'PAID',      interval '5 days'),
    ('Tatenda Ncube',    66.66, 'PAID',      interval '2 days'),
    ('Chipo Moyo',      250.00, 'PENDING',   interval '3 hours'),
    ('Tatenda Ncube',    40.00, 'CANCELLED', interval '1 day'),
    ('Chipo Moyo',      500.00, 'PAID',      interval '45 days'),
    ('Kuda Dube',       101.50, 'PENDING',   interval '26 hours'),
    ('Kuda Dube',        66.84, 'FAILED',    interval '4 days'),
    ('Kuda Dube',      1000.00, 'PAID',      interval '6 hours'),
    ('Kuda Dube',        20.00, 'PENDING',   interval '10 minutes'),
    ('Tafadzwa Chirwa',  75.00, 'PENDING',   interval '90 minutes'),
    ('Tafadzwa Chirwa',  10.00, 'PAID',      interval '1 day'),
    ('Tafadzwa Chirwa', 300.00, 'CANCELLED', interval '2 days')
) AS v (recipient_name, amount, status, age)
JOIN recipients r ON r.name = v.recipient_name
-- PostgreSQL round() on numeric rounds half away from zero, i.e. half-up for positive amounts.
CROSS JOIN LATERAL (SELECT GREATEST(round(v.amount * 0.03, 2), 2.00) AS fee) AS f;
