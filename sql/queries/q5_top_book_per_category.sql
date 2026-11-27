-- Sual 5: Hər kateqoriyada gəlirə görə 1-ci yerdə olan kitab (window function).
WITH book_revenue AS (               -- 1-ci addım: hər kitabın gəliri
    SELECT
        p.category,
        p.title,
        SUM(f.line_total) AS revenue
    FROM fact_orders f
    JOIN dim_product p ON p.product_id = f.product_id
    WHERE f.status = 'completed'
    GROUP BY p.category, p.product_id, p.title
),
ranked AS (                          -- 2-ci addım: kateqoriya daxilində sıralama
    SELECT
        category, title, revenue,
        RANK() OVER (PARTITION BY category ORDER BY revenue DESC) AS rnk
    FROM book_revenue
)
SELECT category, title, ROUND(revenue, 2) AS revenue
FROM ranked
WHERE rnk = 1                        -- 3-cü addım: yalnız 1-ci yerlər
ORDER BY category;