"""Yükləmədən sonra işləyən avtomatik keyfiyyət yoxlamaları.

Hər yoxlama bir SQL sorğusudur: pozulmuş sətirlərin sayını qaytarır.
  - ERROR: sayı 0 olmalıdır, yoxsa pipeline xəta ilə dayanır.
  - WARN : sayı göstərilir, amma pipeline dayanmır (bilinən, qəbul etdiyimiz problem).
"""

CHECKS = [
    ("ERROR", "Mənfi və ya sıfır miqdar",
     "SELECT COUNT(*) FROM fact_orders WHERE quantity <= 0"),

    ("ERROR", "Naməlum məhsul (dim_product-da yoxdur)",
     """SELECT COUNT(*) FROM fact_orders f
        LEFT JOIN dim_product p ON p.product_id = f.product_id
        WHERE p.product_id IS NULL"""),

    ("ERROR", "Naməlum müştəri (NULL deyil, amma dim_customer-də yoxdur)",
     """SELECT COUNT(*) FROM fact_orders f
        LEFT JOIN dim_customer c ON c.customer_id = f.customer_id
        WHERE f.customer_id IS NOT NULL AND c.customer_id IS NULL"""),

    ("ERROR", "Təkrar order_id",
     """SELECT COUNT(*) FROM (SELECT order_id FROM fact_orders
        GROUP BY order_id HAVING COUNT(*) > 1)"""),

    ("ERROR", "line_total != quantity * unit_price",
     "SELECT COUNT(*) FROM fact_orders WHERE ABS(line_total - quantity * unit_price) > 0.005"),

    ("ERROR", "Qiyməti boş kitab",
     "SELECT COUNT(*) FROM dim_product WHERE price IS NULL"),

    ("ERROR", "Sifariş qiyməti kitab qiymətindən fərqlidir",
     """SELECT COUNT(*) FROM fact_orders f
        JOIN dim_product p ON p.product_id = f.product_id
        WHERE ABS(f.unit_price - p.price) > 0.005"""),

    ("WARN", "Müştərisi boş olan sifarişlər (NULL customer_id)",
     "SELECT COUNT(*) FROM fact_orders WHERE customer_id IS NULL"),

    ("WARN", "Karantində olan sifarişlər (rejected_orders)",
     "SELECT COUNT(*) FROM rejected_orders"),
]


def run_checks(conn) -> bool:
    """Bütün yoxlamaları işlədir. Hər ERROR keçsə True qaytarır."""
    ok = True
    print("\nKeyfiyyət yoxlamaları:")
    for level, name, sql in CHECKS:
        count = conn.execute(sql).fetchone()[0]
        if count == 0:
            print(f"  [OK]    {name}")
        elif level == "WARN":
            print(f"  [WARN]  {name}: {count}")
        else:
            print(f"  [ERROR] {name}: {count}")
            ok = False
    return ok