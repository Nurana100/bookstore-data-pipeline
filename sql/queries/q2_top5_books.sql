-- Sual 2: Gəlirə görə ən çox satan 5 kitab (yalnız 'completed' sifarişlər).
SELECT
    p.product_id,
    p.title,
    p.category,
    ROUND(SUM(f.line_total), 2) AS revenue
FROM fact_orders f
JOIN dim_product p ON p.product_id = f.product_id
WHERE f.status = 'completed'
GROUP BY p.product_id, p.title, p.category
ORDER BY revenue DESC
LIMIT 5;