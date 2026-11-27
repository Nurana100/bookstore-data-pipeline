"""Təmizləmə funksiyaları.

Burada heç bir verilənlər bazası yoxdur: hər funksiya pandas cədvəli alır və
təmiz cədvəl qaytarır. Beləliklə hər qaydanı ayrıca başa düşmək və test etmək asandır.

Bütün CSV-lər mətn (str) kimi oxunur ki, pandas özbaşına çevirmə etməsin.
"""
from datetime import datetime

import pandas as pd

# ---------------------------------------------------------------------------
# Kiçik köməkçi funksiyalar
# ---------------------------------------------------------------------------

def normalize_key(text: str) -> str:
    """Müqayisə üçün açar: kiçik hərf, artıq boşluqsuz, İ/I problemi həll olunmuş.

    Python-da "İ".lower() = "i" + gizli nöqtə işarəsi verir. Ona görə əvvəlcə
    "İ" -> "i" edirik, sonra kiçildirik.
    """
    text = text.strip().replace("İ", "i")
    return text.lower().replace("\u0307", "")


def parse_date(text: str):
    """Mənbədə 3-4 fərqli tarix formatı var. Hamısını 'YYYY-MM-DD HH:MM:SS' edir.

    Gün.Ay.İl (DD.MM.YYYY) qəbul etdik: məlumatda ilk rəqəm 12-dən böyük olan
    çox sətir var (məs. 31.12.2024), ikinci rəqəm isə heç vaxt 12-dən böyük deyil.
    """
    formats = [
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%d %H:%M:%S",
        "%d.%m.%Y %H:%M",
        "%Y-%m-%d",
        "%d.%m.%Y",
        "%d/%m/%Y",
    ]
    text = text.strip()
    for fmt in formats:
        try:
            return datetime.strptime(text, fmt).strftime("%Y-%m-%d %H:%M:%S")
        except ValueError:
            continue
    return None  # heç bir formata uymadı


def parse_price(text: str):
    """'22 AZN', '25,00', '12.5 AZN', '' -> float və ya None."""
    text = text.replace("AZN", "").replace(",", ".").strip()
    return float(text) if text else None


# ---------------------------------------------------------------------------
# Şəhər və kateqoriya xəritələri (açar = normalize_key nəticəsi)
# ---------------------------------------------------------------------------

CITY_MAP = {
    "bakı": "Bakı", "baki": "Bakı", "baku": "Bakı",
    "sumqayıt": "Sumqayıt", "sumqayit": "Sumqayıt", "sumgait": "Sumqayıt",
    "gəncə": "Gəncə", "gence": "Gəncə", "ganja": "Gəncə",
    "şəki": "Şəki", "seki": "Şəki", "sheki": "Şəki",
    "lənkəran": "Lənkəran", "lenkeran": "Lənkəran",
}

CATEGORY_MAP = {
    "biznes": "Biznes",
    "tarix": "Tarix",
    "uşaq kitabları": "Uşaq kitabları", "usaq kitablari": "Uşaq kitabları",
    "texnologiya": "Texnologiya", "it": "Texnologiya",  # IT = Texnologiya (qərar)
    "bədii ədəbiyyat": "Bədii ədəbiyyat", "bədii": "Bədii ədəbiyyat",
}


def map_value(value: str, mapping: dict, what: str, warnings: list):
    """Xəritədə tapılmasa, orijinalı saxla və xəbərdarlıq yaz (səssiz səhv olmasın)."""
    key = normalize_key(value)
    if key in mapping:
        return mapping[key]
    warnings.append(f"Naməlum {what}: {value!r}")
    return value.strip()


# ---------------------------------------------------------------------------
# 1) Müştərilər
# ---------------------------------------------------------------------------

def clean_customers(df: pd.DataFrame, log: list) -> pd.DataFrame:
    df = df.copy()
    n_start = len(df)
    warnings = []

    # Ad: boşluqları təmizlə, "ELNUR HƏSƏNLI" -> "Elnur Həsənli"
    df["full_name"] = df["full_name"].str.strip().str.title()

    # Şəhər: yazılış variantlarını bir standart ada gətir
    df["city"] = df["city"].apply(lambda v: map_value(v, CITY_MAP, "şəhər", warnings))

    # Qeydiyyat tarixi: 3 formatdan -> YYYY-MM-DD
    df["signup_date"] = df["signup_date"].apply(parse_date).str[:10]

    # E-poçt: boşdursa NULL (uydurmuruq), kiçik hərflə
    df["email"] = df["email"].str.strip().str.lower().replace("", None)

    # Təkrar müştəri_id: ad yalnız hərf registrinə görə fərqlənirdi.
    # Adı standartlaşdırandan sonra tam eyni olurlar, birini saxlayırıq.
    df = df.drop_duplicates(subset="customer_id", keep="first")

    log.append(f"customers: {n_start} sətir -> {len(df)} "
               f"({n_start - len(df)} təkrar müştəri silindi)")
    log.extend(sorted(set(warnings)))
    return df.reset_index(drop=True)


# ---------------------------------------------------------------------------
# 2) Kitablar
# ---------------------------------------------------------------------------

def clean_products(df: pd.DataFrame, log: list) -> pd.DataFrame:
    df = df.copy()
    warnings = []
    df["category"] = df["category"].apply(lambda v: map_value(v, CATEGORY_MAP, "kateqoriya", warnings))
    df["price"] = df["price"].apply(parse_price)
    df = df.drop_duplicates(subset="product_id", keep="first")
    log.append(f"products: {len(df)} sətir, qiyməti boş olan: {df['price'].isna().sum()}")
    log.extend(sorted(set(warnings)))
    return df.reset_index(drop=True)


def fill_missing_prices(products: pd.DataFrame, orders: pd.DataFrame, log: list) -> pd.DataFrame:
    """Qiyməti boş kitablar üçün: sifarişlərdəki ən çox işlənən unit_price.

    Yoxladıq: qiyməti məlum olan bütün kitablarda sifariş qiyməti kitab qiymətinə
    bərabərdir, deməli bu etibarlı bərpadır.
    """
    products = products.copy()
    for i, row in products[products["price"].isna()].iterrows():
        prices = orders.loc[orders["product_id"] == row["product_id"], "unit_price"]
        if len(prices):
            products.at[i, "price"] = prices.mode().iloc[0]
            log.append(f"products: {row['product_id']} qiyməti sifarişlərdən bərpa olundu: "
                       f"{products.at[i, 'price']}")
    return products


# ---------------------------------------------------------------------------
# 3) Sifarişlər
# ---------------------------------------------------------------------------

def clean_orders(df: pd.DataFrame, known_products: set, known_customers: set, log: list):
    """Qaytarır: (təmiz sifarişlər, rədd edilənlər)."""
    df = df.copy()
    n_start = len(df)

    # a) Tam eyni təkrar sətirləri at (eyni order_id, eyni məzmun)
    df = df.drop_duplicates()
    # Eyni order_id, fərqli məzmun varsa -> sonuncunu saxla (burada belə hal yoxdur)
    df = df.drop_duplicates(subset="order_id", keep="last")
    log.append(f"orders: {n_start} sətir -> {len(df)} ({n_start - len(df)} təkrar sətir silindi)")

    # b) Status: Completed / COMPLETED -> completed
    df["status"] = df["status"].str.strip().str.lower()

    # c) Tarix: 3 formatdan -> YYYY-MM-DD HH:MM:SS
    df["order_ts"] = df["order_ts"].apply(parse_date)

    # d) Say və qiymət: rəqəmə çevir
    df["quantity"] = df["quantity"].astype(int)
    df["unit_price"] = df["unit_price"].astype(float)

    # e) Mənfi miqdar: işarə səhvi hesab edib mütləq qiyməti götürürük
    n_neg = int((df["quantity"] < 0).sum())
    df["quantity"] = df["quantity"].abs()
    log.append(f"orders: {n_neg} sətirdə mənfi miqdar düzəldildi (abs)")

    # f) Müştəri: boş və ya naməlum -> NULL (sifariş qalır, gəlir itmir)
    df["customer_id"] = df["customer_id"].str.strip()
    bad_customer = ~df["customer_id"].isin(known_customers)
    log.append(f"orders: {int(bad_customer.sum())} sətirdə müştəri boş/naməlumdur -> NULL")
    df["customer_id"] = df["customer_id"].where(~bad_customer, None)

    # g) Hesablanan sütun
    df["line_total"] = (df["quantity"] * df["unit_price"]).round(2)

    # h) Naməlum məhsul: kateqoriya bilinmir -> yükləmirik, karantinə alırıq
    bad_product = ~df["product_id"].isin(known_products)
    rejected = df[bad_product].copy()
    rejected["reason"] = "unknown_product"
    df = df[~bad_product]
    log.append(f"orders: {len(rejected)} sətir naməlum məhsula görə rədd edildi")

    return df.reset_index(drop=True), rejected.reset_index(drop=True)