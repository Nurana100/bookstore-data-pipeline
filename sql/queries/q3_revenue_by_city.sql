-- Sual 3: Hər şəhər üzrə gəlir və müştəri sayı.
-- customers = şəhərdə qeydiyyatlı bütün müştərilər
-- buyers    = ən azı 1 'completed' sifariş vermiş müştərilər
-- Müştərisi boş olan sifarişlər (customer_id NULL) şəhərə aid edilə bilmir, buraya düşmür.
-- Status şərti ON-un içindədir ki, sifarişi olmayan müştərilər də sayılsın (LEFT JOIN).
SELECT
    c.city,
    COUNT(DISTINCT c.customer_id)                  AS customers,
    COUNT(DISTINCT f.customer_id)                  AS buyers,
    ROUND(COALESCE(SUM(f.line_total), 0), 2)       AS revenue
FROM dim_customer c
LEFT JOIN fact_orders f
       ON f.customer_id = c.customer_id AND f.status = 'completed'
GROUP BY c.city
ORDER BY revenue DESC;