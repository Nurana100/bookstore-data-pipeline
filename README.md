# Bookstore Data Pipeline

A small data engineering project that cleans messy CSV files from an online bookstore, loads the cleaned data into a SQLite database, and answers business questions using SQL.

## Idea

The goal of this project is to transform inconsistent raw bookstore data into structured, reliable data that can be used for analysis.

I used Python to clean the CSV files, handle duplicates and inconsistencies, validate the data, and load it into SQLite. After that, I wrote SQL queries to analyze sales, revenue, customers, books, and categories.

I chose SQLite because it is built into Python, requires no separate installation, and supports window functions. The project can be run locally with a few commands.

## How to Run

Python 3.9 or newer is required. The only external Python library used is `pandas`.

```bash
git clone https://github.com/Nurana100/bookstore-data-pipeline.git
cd bookstore-data-pipeline

python -m venv .venv

# Activate the environment
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt

# 1. Clean the data and load it into the database
python pipeline.py

# 2. Run the five SQL queries
python run_queries.py

# 3. (Bonus) Load the November 1 data incrementally
python pipeline.py --incremental

# 4. (Optional) Run the automated tests
python -m unittest discover tests
```

Run `python pipeline.py` first. After that, every command can be repeated any number of times without duplicating data or losing updates (the incremental load refuses to run on an empty database). To start from scratch, delete `bookstore.db`. The tests use a temporary database and do not touch `bookstore.db`.

### Run with Docker (Bonus 3)

If you have Docker installed, no Python setup is needed:

```bash
# Clean + load the data, then print the five SQL query results
docker compose up --build

# Load the November 1 data on top of the existing database
docker compose run --rm pipeline python pipeline.py --incremental

# Show the updated query results
docker compose run --rm pipeline python run_queries.py

# Run the automated tests inside the container
docker compose run --rm pipeline python -m unittest discover tests

# Start from scratch (deletes the database volume)
docker compose down -v
```

The database is stored in a Docker volume, so it survives between commands.

## Project Structure

```text
bookstore-data-pipeline/
│
├── data/
│   └── raw/                 # Original CSV files (unchanged)
│
├── cleaning.py              # Data cleaning rules
├── pipeline.py              # Main pipeline
├── checks.py                # Data validation checks
├── run_queries.py           # Runs and displays SQL query results
│
├── sql/
│   ├── schema.sql           # Database schema
│   └── queries/
│       ├── q1_monthly_revenue.sql
│       ├── q2_top5_books.sql
│       ├── q3_revenue_by_city.sql
│       ├── q4_repeat_customers.sql
│       └── q5_top_book_per_category.sql
│
├── tests/
│   ├── test_cleaning.py     # Unit tests: dates, prices, city/category mapping
│   └── test_pipeline.py     # End-to-end tests: idempotency and incremental loading
│
├── Dockerfile               # Container image (Python + pandas)
├── docker-compose.yml       # `docker compose up` runs the pipeline and queries
├── requirements.txt
└── bookstore.db              # SQLite database (generated)
```

## Data Cleaning

The raw CSV files contained inconsistencies, duplicates, missing values, and formatting problems. I applied the following cleaning rules.

| Dataset | Problem | Solution | Reason |
|---|---|---|---|
| Customers | 6 duplicate customers with the same `customer_id`, but names differed only in capitalization | Normalized names and removed duplicates. 326 rows became 320 | The records had the same ID and no other differences |
| Customers | 15 different city spellings (`Baki`, `BAKU`, ` Bakı`, `Gence`, `GANJA`, `Sheki`, etc.) | Standardized into 5 cities: Bakı, Sumqayıt, Gəncə, Şəki, Lənkəran | Prevents the same city from appearing as multiple categories |
| Customers | Signup dates in 3 different formats | Converted all dates to `YYYY-MM-DD` | Makes date handling consistent |
| Customers | 21 missing emails | Kept as `NULL` | Missing information should not be invented; emails were not needed for the queries |
| Products | 11 different category spellings | Standardized into 5 categories: Biznes, Tarix, Uşaq kitabları, Texnologiya, Bədii ədəbiyyat | Makes category analysis consistent |
| Products | `IT` and `Texnologiya` used separately | Merged into `Texnologiya` | Both represent the same category |
| Products | Prices in formats such as `22 AZN`, `25,00`, `12.5 AZN` | Removed `AZN`, replaced commas with dots, converted to numeric values | Required for calculations |
| Products | 2 missing book prices (`P001`, `P045`) | Filled with 12.50 and 18.00 using order data | Order prices matched the catalog prices for all other books |
| Orders | 25 exact duplicate rows | Removed duplicates. 2,425 rows became 2,400 | Prevents revenue from being counted twice |
| Orders | Status values such as `completed`, `Completed`, `COMPLETED` | Converted all statuses to lowercase | Consistent status filtering |
| Orders | Dates in 3 different formats | Converted to `YYYY-MM-DD HH:MM:SS` | Makes monthly analysis possible |
| Orders | 18 rows with negative quantities | Removed the negative sign | Assumed these were data-entry errors because prices were positive and refund cases had a separate `refunded` status |
| Orders | 44 orders with missing `customer_id` | Kept orders and left `customer_id` as `NULL` | Preserves sales revenue even when the customer is unknown |
| Orders | 27 rows referenced a nonexistent book `P999` (26 after duplicate removal) | Excluded from main tables and saved in `rejected_orders` with the rejection reason | The book and its category could not be identified |

Some cleaning decisions involved assumptions, particularly negative quantities. In a real project, I would confirm these with the data owner before changing them.

## Revenue Definition

**Revenue includes only orders with `completed` status.**

- `completed`: included in revenue
- `cancelled`: excluded
- `refunded`: excluded because the payment was returned

For repeat customer analysis, I also count only completed orders.

This filter is explicitly used in the SQL queries:

```sql
WHERE status = 'completed'
```

## Database Schema

The database contains two dimension tables, one fact table, and one additional table for rejected orders.

```text
dim_customer
(customer_id, full_name, city, signup_date, email)
       │
       │
       ▼
fact_orders
(order_id, order_ts, customer_id, product_id,
 quantity, unit_price, line_total, status, source_file)
       │
       │
       ▼
dim_product
(product_id, title, category, price)

rejected_orders
(order_id, reason, raw_row)
```

### Tables

- **`fact_orders`** — Contains order data, including quantity, price, status, timestamp, line total, and the source file each row came from. Each order contains only one book, so a separate order-items table was unnecessary for this dataset.
- **`dim_customer`** — Contains customer information such as name, city, signup date, and email.
- **`dim_product`** — Contains book information such as title, category, and price.
- **`rejected_orders`** — Stores records that could not be loaded into the main database, together with the reason and raw row data.

The `line_total` column is calculated as:

```text
line_total = quantity × unit_price
```

### Database Constraints

I added database-level constraints to prevent invalid data from being loaded:

- `order_id`, `customer_id`, and `product_id` must be unique in their respective tables.
- Quantity must be greater than zero.
- Status must be one of `completed`, `cancelled`, or `refunded`.
- Every order's `product_id` must exist in `dim_product`.

I did not create a separate date dimension because monthly analysis only required SQLite's `strftime('%Y-%m', order_ts)`.

## Idempotency

The pipeline is designed to be idempotent, meaning it can be executed multiple times without creating duplicate records.

I used SQLite's upsert functionality:

```sql
INSERT INTO fact_orders (...)
VALUES (...)
ON CONFLICT(order_id) DO UPDATE SET ...
WHERE excluded.source_file >= fact_orders.source_file
```

If an order does not exist, it is inserted. If it already exists, its values are updated instead of inserting a duplicate.

Each row in `fact_orders` also stores `source_file`, the CSV it came from. The `WHERE` clause means an existing order is only overwritten when the incoming file is the same or newer.

File names sort by date (`orders_2026_08_10.csv` < `orders_2026_11_01.csv`), so re-running the original load after the incremental load cannot bring back old statuses.

This is covered by automated tests (`tests/test_pipeline.py`): running each load twice leaves all tables identical, and running initial -> incremental -> initial again keeps the refunded statuses.

All database writes are performed within a transaction, so if an error occurs during loading, incomplete changes are not left in the database.

## SQL Analysis

I wrote five SQL queries to answer business questions about the bookstore.

The tables below show the results after the initial load (`python pipeline.py`). After the incremental load, the revenue figures change because new November orders are added and eight orders become refunded (see Bonus 1); question 4 stays the same.

### 1. Monthly Revenue and Order Count

**Question:** How much revenue and how many orders were generated each month?

[View SQL query](sql/queries/q1_monthly_revenue.sql)

| Month | Revenue (AZN) | Completed Orders | All Orders |
|---|---:|---:|---:|
| 2026-08 | 15,418.60 | 650 | 803 |
| 2026-09 | 14,857.90 | 612 | 754 |
| 2026-10 | 15,267.00 | 674 | 817 |

`all_orders` is included for comparison and contains all order statuses. Revenue and `completed_orders` include only completed orders.

### 2. Top 5 Best-Selling Books by Revenue

**Question:** Which five books generated the highest revenue?

[View SQL query](sql/queries/q2_top5_books.sql)

| Product ID | Title | Category | Revenue (AZN) |
|---|---|---|---:|
| P038 | Kitab 38 | Tarix | 2,135.00 |
| P022 | Kitab 22 | Texnologiya | 1,680.00 |
| P007 | Kitab 7 | Biznes | 1,505.00 |
| P006 | Kitab 6 | Biznes | 1,495.00 |
| P053 | Kitab 53 | Tarix | 1,435.20 |

### 3. Revenue and Customer Count by City

**Question:** Which cities generate the most revenue?

[View SQL query](sql/queries/q3_revenue_by_city.sql)

| City | Customers | Buyers | Revenue (AZN) |
|---|---:|---:|---:|
| Bakı | 182 | 181 | 25,182.90 |
| Gəncə | 55 | 55 | 7,424.90 |
| Sumqayıt | 51 | 51 | 6,927.40 |
| Şəki | 21 | 21 | 3,395.70 |
| Lənkəran | 11 | 11 | 1,746.40 |

- `customers`: all registered customers in each city.
- `buyers`: customers with at least one completed order.

Orders without a `customer_id` are excluded from city-level analysis because their city is unknown.

### 4. Repeat Customer Percentage

**Question:** What percentage of customers placed more than one order?

[View SQL query](sql/queries/q4_repeat_customers.sql)

| Buyers | Repeat Buyers | Repeat Percentage |
|---:|---:|---:|
| 319 | 315 | 98.7% |

The percentage is calculated among customers who made at least one completed purchase.

The percentage is unusually high because the dataset is synthetic, and customers have approximately seven orders on average.

### 5. Top Book in Each Category

**Question:** Which book generated the highest revenue in each category?

[View SQL query](sql/queries/q5_top_book_per_category.sql)

This query uses the SQL window function `RANK()`:

```sql
RANK() OVER (
    PARTITION BY category
    ORDER BY revenue DESC
)
```

| Category | Top Book | Revenue (AZN) |
|---|---|---:|
| Biznes | Kitab 7 | 1,505.00 |
| Bədii ədəbiyyat | Kitab 29 | 1,232.00 |
| Tarix | Kitab 38 | 2,135.00 |
| Texnologiya | Kitab 22 | 1,680.00 |
| Uşaq kitabları | Kitab 3 | 1,144.00 |

I used `RANK()` instead of `ROW_NUMBER()` because `RANK()` allows multiple books to share first place if their revenue is tied. There were no ties in this dataset.

## Bonus 1: Incremental Loading

I added an incremental loading feature:

```bash
python pipeline.py --incremental
```

It loads `orders_2026_11_01.csv` into the existing database.

The file contains 68 rows:

- 60 new orders
- 8 existing orders whose status changed from `completed` to `refunded`

The same upsert logic handles both new and updated orders.

| Result | Value |
|---|---:|
| Orders before incremental load | 2,374 |
| New orders | +60 |
| Orders after incremental load | 2,434 |
| Duplicate orders created | 0 |

Running the incremental command a second time results in:

- 0 new orders
- 0 changed orders
- No duplicate records

### Updated Monthly Revenue

After incremental loading, the monthly revenue query returns:

| Month | Revenue (AZN) | Completed Orders | All Orders |
|---|---:|---:|---:|
| 2026-08 | 15,381.60 | 648 | 803 |
| 2026-09 | 14,809.40 | 609 | 754 |
| 2026-10 | 15,216.00 | 671 | 817 |
| 2026-11 | 941.10 | 50 | 60 |

August–October revenue decreased because eight orders were changed to `refunded`. November appears as a new month.

The loads are order-safe: if the regular pipeline is run again after the incremental load, older CSV data does not overwrite the newer statuses (see Idempotency). This is tested automatically.

## Bonus 2: Automated Data Quality Checks

`checks.py` runs automatically after each load and validates the data.

### Errors

These checks must return 0, otherwise the pipeline fails:

- Negative or zero quantities
- Orders referencing nonexistent books
- Orders referencing nonexistent customers
- Duplicate `order_id` values
- Incorrect `line_total` values
- Missing product prices
- Order prices that do not match catalog prices

### Warnings

These are known data issues that are reported but do not stop the pipeline:

| Warning | Initial Load | After Incremental Load |
|---|---:|---:|
| Orders without a customer | 44 | 45 |
| Rejected orders | 26 | 26 |

This helps distinguish actual data integrity errors from known data limitations.

## What I Would Improve

If I had more time, I would:

- Replace SQLite with PostgreSQL as a separate Docker Compose service, which would suit multiple users and larger data.
- Extend the automated tests (currently unit tests for cleaning and end-to-end idempotency tests) to cover customer deduplication and the SQL queries.
- Replace file-name ordering with a proper `loaded_at` / batch-id column so versioning does not depend on file naming.
- Store raw CSV data in the database before cleaning, so the original data remains available for auditing.
- Handle refunds as separate events that subtract from revenue, instead of simply excluding refunded orders.
- Investigate negative quantities and missing customer IDs with the data owner rather than relying on assumptions.

## Tools & Technologies

- **Python** — Data cleaning, transformation, pipeline logic
- **Pandas** — CSV processing and data cleaning
- **SQLite** — Database storage
- **SQL** — Business analysis and reporting
- **unittest** — Automated tests for cleaning rules and the pipeline
- **Docker Compose** — One-command setup
- **Git & GitHub** — Version control

## Time & AI Usage

- Spent approximately 6 hours on the project.
- Used Claude as an AI assistant for research, coding, debugging, writing tests, and explanations.
