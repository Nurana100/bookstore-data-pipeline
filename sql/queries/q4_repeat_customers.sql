-- Sual 4: Müştərilərin neçə faizi 1-dən çox sifariş verib?
-- Qərar: yalnız 'completed' sifarişlər sayılır; məxrəc = ən azı 1 completed sifarişi olan müştərilər.
WITH orders_per_customer AS (
    SELECT customer_id, COUNT(*) AS n_orders
    FROM fact_orders
    WHERE status = 'completed' AND customer_id IS NOT NULL
    GROUP BY customer_id
)
SELECT
    COUNT(*)                                 AS buyers,
    SUM(n_orders > 1)                        AS repeat_buyers,
    ROUND(100.0 * SUM(n_orders > 1) / COUNT(*), 1) AS repeat_percent
FROM orders_per_customer;