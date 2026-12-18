-- seed.sql — realistic sample data for trying the API and the queries.
-- To use: psql -U username -d shop -f seed.sql
-- (The ids are fixed so the example queries work; the sequences are
--  adjusted at the end so later inserts do not collide.)

INSERT INTO customers (id, name, email, phone) VALUES
(1, 'Emily Carter',  'emily.carter@email.com',  '07123 456789'),
(2, 'James Brown',   'james.brown@email.com',   '07234 567890'),
(3, 'Sarah Wilson',  'sarah.wilson@email.com',  '07345 678901'),
(4, 'Daniel Taylor', 'daniel.taylor@email.com', '07456 789012'),
(5, 'Olivia Davies', 'olivia.davies@email.com', '07567 890123'),
(6, 'Ryan Evans',    'ryan.evans@email.com',    '07678 901234'),
(7, 'Sophie Thomas', 'sophie.thomas@email.com', '07789 012345'),
(8, 'Jack Roberts',  'jack.roberts@email.com',  '07890 123456')
ON CONFLICT (id) DO NOTHING;

INSERT INTO products (id, name, description, price, stock) VALUES
(1,  'Cheese and ham toastie', 'On sourdough bread',       8.50,  120),
(2,  'Chicken pasty',          'Single, 120g',             4.50,  200),
(3,  'Chocolate truffles',     'Box of 6',                12.00,   80),
(4,  'Carrot cake',            'Slice with icing',         6.00,   60),
(5,  'Orange juice',           '500ml bottle, fresh',      5.00,  150),
(6,  'Filter coffee',          '300ml cup',                3.50,  300),
(7,  'Chicken salad sandwich', 'Chicken with salad',       9.00,   70),
(8,  'Cheese flatbread',       'Single',                   7.00,   90),
(9,  'Berry smoothie bowl',    'With granola and banana', 14.00,   50),
(10, 'Beef pie',               'Individual pie',          11.00,   40)
ON CONFLICT (id) DO NOTHING;

-- Orders: each total is the sum of its items (quantity * price).
INSERT INTO orders (id, customer_id, order_date, total, status) VALUES
(1, 1, '2026-11-03 10:15:00', 25.00, 'delivered'),
(2, 2, '2026-11-05 12:40:00', 28.00, 'delivered'),
(3, 1, '2026-11-12 09:05:00', 32.00, 'delivered'),
(4, 3, '2026-11-18 18:20:00', 17.50, 'delivered'),
(5, 4, '2026-12-01 11:30:00', 39.00, 'delivered'),
(6, 2, '2026-12-04 13:10:00', 26.00, 'pending'),
(7, 5, '2026-12-06 08:45:00', 13.00, 'delivered'),
(8, 1, '2026-12-08 19:00:00', 47.50, 'pending')
ON CONFLICT (id) DO NOTHING;

INSERT INTO order_items (order_id, product_id, quantity, unit_price) VALUES
-- Order 1 (Emily): 2x toastie + 1x chicken pasty + 1x coffee
(1, 1, 2, 8.50),   -- 17.00
(1, 2, 1, 4.50),   --  4.50
(1, 6, 1, 3.50),   --  3.50  => order 1 total = 25.00
-- Order 2 (James): 2x chicken pasty + 2x orange juice + 1x sandwich
(2, 2, 2, 4.50),   --  9.00
(2, 5, 2, 5.00),   -- 10.00
(2, 7, 1, 9.00),   --  9.00  => order 2 total = 28.00
-- Order 3 (Emily): 1x truffles + 1x smoothie bowl + 1x carrot cake
(3, 3, 1, 12.00),  -- 12.00
(3, 9, 1, 14.00),  -- 14.00
(3, 4, 1, 6.00),   --  6.00  => order 3 total = 32.00
-- Order 4 (Sarah): 1x cheese flatbread + 3x coffee
(4, 8, 1, 7.00),   --  7.00
(4, 6, 3, 3.50),   -- 10.50  => order 4 total = 17.50
-- Order 5 (Daniel): 2x beef pie + 1x truffles + 1x orange juice
(5, 10, 2, 11.00), -- 22.00
(5, 3, 1, 12.00),  -- 12.00
(5, 5, 1, 5.00),   --  5.00  => order 5 total = 39.00
-- Order 6 (James): 2x toastie + 1x sandwich
(6, 1, 2, 8.50),   -- 17.00
(6, 7, 1, 9.00),   --  9.00  => order 6 total = 26.00
-- Order 7 (Olivia): 1x carrot cake + 2x coffee
(7, 4, 1, 6.00),   --  6.00
(7, 6, 2, 3.50),   --  7.00  => order 7 total = 13.00
-- Order 8 (Emily): 2x smoothie bowl + 1x beef pie + 1x toastie
(8, 9, 2, 14.00),  -- 28.00
(8, 10, 1, 11.00), -- 11.00
(8, 1, 1, 8.50);   --  8.50  => order 8 total = 47.50

-- Adjust the sequences so later automatic inserts do not collide.
SELECT setval('customers_id_seq',   (SELECT MAX(id) FROM customers));
SELECT setval('products_id_seq',    (SELECT MAX(id) FROM products));
SELECT setval('orders_id_seq',      (SELECT MAX(id) FROM orders));
SELECT setval('order_items_id_seq', (SELECT MAX(id) FROM order_items));
