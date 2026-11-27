-- Sual 1: Hər ay üzrə ümumi gəlir və sifariş sayı.
-- Qərar: gəlirə yalnız 'completed' sifarişlər daxildir (ləğv və geri qaytarılanlar yox).
-- Müqayisə üçün bütün statuslar üzrə sifariş sayı da göstərilir.
SELECT
    strftime('%Y-%m', order_ts)                        AS month,
    ROUND(SUM(CASE WHEN status = 'completed' THEN line_total ELSE 0 END), 2) AS revenue,
    SUM(status = 'completed')                          AS completed_orders,
    COUNT(*)                                           AS all_orders
FROM fact_orders
GROUP BY month
ORDER BY month;