-- Analitik model: 1 fakt cədvəli + 2 ölçü (dimension) cədvəli + rədd edilənlər cədvəli.
-- "IF NOT EXISTS" sayəsində skript neçə dəfə işləsə də cədvəllər pozulmur.

-- Ölçü cədvəli: müştərilər (hər müştəri 1 sətir)
CREATE TABLE IF NOT EXISTS dim_customer (
    customer_id TEXT PRIMARY KEY,
    full_name   TEXT NOT NULL,
    city        TEXT,              -- təmizlənmiş: Bakı, Sumqayıt, Gəncə, Şəki, Lənkəran
    signup_date TEXT,              -- YYYY-MM-DD
    email       TEXT               -- boş ola bilər (mənbədə boşdur)
);

-- Ölçü cədvəli: kitablar (hər kitab 1 sətir)
CREATE TABLE IF NOT EXISTS dim_product (
    product_id TEXT PRIMARY KEY,
    title      TEXT NOT NULL,
    category   TEXT NOT NULL,      -- təmizlənmiş: 5 kateqoriya
    price      REAL                -- ədəd (AZN)
);

-- Fakt cədvəli: hər sətir = 1 sifariş (1 sifariş = 1 kitab növü)
CREATE TABLE IF NOT EXISTS fact_orders (
    order_id    TEXT PRIMARY KEY,                       -- təkrarı qadağan edir
    order_ts    TEXT NOT NULL,                          -- YYYY-MM-DD HH:MM:SS
    customer_id TEXT REFERENCES dim_customer(customer_id),  -- NULL = müştəri məlum deyil
    product_id  TEXT NOT NULL REFERENCES dim_product(product_id),
    quantity    INTEGER NOT NULL CHECK (quantity > 0),
    unit_price  REAL NOT NULL,
    line_total  REAL NOT NULL,                          -- quantity * unit_price
    status      TEXT NOT NULL CHECK (status IN ('completed', 'cancelled', 'refunded')),
    source_file TEXT NOT NULL                           -- hansı CSV-dən gəlib; köhnə fayl yenisini əzməsin deyə
);

-- Yüklənməyən (karantinə alınan) sifarişlər: səbəbi ilə birlikdə saxlanır
CREATE TABLE IF NOT EXISTS rejected_orders (
    order_id TEXT,
    reason   TEXT,
    raw_row  TEXT,
    PRIMARY KEY (order_id, reason)
);