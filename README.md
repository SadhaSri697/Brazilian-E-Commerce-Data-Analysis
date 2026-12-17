# Brazilian E-Commerce Data Analysis (Olist)

[![Python](https://img.shields.io/badge/Python-3.8%2B-blue?logo=python&logoColor=white)](https://www.python.org/)
[![Jupyter Notebook](https://img.shields.io/badge/Jupyter-Notebook-orange?logo=jupyter&logoColor=white)](https://jupyter.org/)
[![Code License: MIT](https://img.shields.io/badge/Code%20License-MIT-green.svg)](LICENSE)
[![Data License: CC BY--NC--SA 4.0](https://img.shields.io/badge/Data%20License-CC%20BY--NC--SA%204.0-lightgrey.svg)](https://creativecommons.org/licenses/by-nc-sa/4.0/)

Exploratory Data Analysis (EDA) of the **Brazilian E-Commerce Public Dataset by Olist**, analyzing **99,441** marketplace orders across **9 relational CSV tables** (Sep 2016 – Oct 2018) to uncover trends in revenue growth, product categories, regional logistics, payment behavior, delivery performance, customer satisfaction, and retention.

---

## Table of Contents

- [What This Project Is](#what-this-project-is)
- [Repository Structure](#repository-structure)
- [Dataset Overview & Source](#dataset-overview--source)
- [Analysis Workflow](#analysis-workflow)
- [Key Findings & Recommendations](#key-findings--recommendations)
- [Prerequisites & How to Run](#prerequisites--how-to-run)
- [License & Data Attribution](#license--data-attribution)

---

## What This Project Is

This project provides both an interactive **Jupyter Notebook EDA** (`notebooks/olist_eda.ipynb`) and a reproducible **command-line Python pipeline** (`src/olist_eda.py`) with automated data-integrity tests (`tests/test_data_integrity.py`) built on real Brazilian e-commerce order data provided by **Olist**. It cleans and joins all 9 Olist tables into an order-level analytical dataset and answers five core business questions:

1. **Sales & Growth:** How did order volume and product revenue change over time, and when do customers shop?
2. **Categories & Geography:** Which product categories and Brazilian states drive the most revenue and orders, and how does shipping vary by region?
3. **Payments:** How do customers pay, and how do installment plans relate to order value?
4. **Delivery & Satisfaction:** How long does delivery take, and how strongly do delivery delays impact customer review scores?
5. **Customer Retention:** How often do customers return for a second purchase?

---

## Repository Structure

```text
Brazilian-E-Commerce-Data-Analysis/
├── data/                                      # Olist dataset (9 CSV files, ~121.7 MB total)
│   ├── olist_customers_dataset.csv
│   ├── olist_geolocation_dataset.csv
│   ├── olist_order_items_dataset.csv
│   ├── olist_order_payments_dataset.csv
│   ├── olist_order_reviews_dataset.csv
│   ├── olist_orders_dataset.csv
│   ├── olist_products_dataset.csv
│   ├── olist_sellers_dataset.csv
│   └── product_category_name_translation.csv
├── notebooks/
│   └── olist_eda.ipynb                        # Main EDA notebook (data cleaning, visuals, insights)
├── src/
│   └── olist_eda.py                           # Headless Python CLI script mirroring the notebook EDA
├── tests/
│   └── test_data_integrity.py                 # Unit tests verifying CSV schemas and EDA invariants
├── .gitignore
├── LICENSE                                    # MIT (code) + CC BY-NC-SA 4.0 notice (Olist data)
├── README.md
└── requirements.txt                           # Python dependencies
```

---

## Dataset Overview & Source

- **Data Provider:** **Olist** (Brazilian department store / marketplace platform)
- **Where to Find It:** [Brazilian E-Commerce Public Dataset by Olist on Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)

> All 9 CSV files (`121.73 MB` / `127,638,629 bytes` total) are already included in the `data/` directory of this repository, so you do not need to download them separately to run the notebook or CLI pipeline.

| File | Rows | Columns | Description |
|---|---:|---:|---|
| `olist_orders_dataset.csv` | 99,441 | 8 | Core order lifecycle timestamps and status |
| `olist_order_items_dataset.csv` | 112,650 | 7 | Line items, sellers, product prices, and freight values |
| `olist_order_payments_dataset.csv` | 103,886 | 5 | Payment methods, installment counts, and payment values |
| `olist_order_reviews_dataset.csv` | 99,224 | 7 | Customer review scores (1–5) and optional comments |
| `olist_products_dataset.csv` | 32,951 | 9 | Product categories and physical dimensions/weights |
| `olist_customers_dataset.csv` | 99,441 | 5 | Order-level `customer_id`, `customer_unique_id`, and location |
| `olist_sellers_dataset.csv` | 3,095 | 4 | Seller IDs, zip prefixes, cities, and states |
| `olist_geolocation_dataset.csv` | 1,000,163 | 5 | Brazilian zip code prefixes and lat/lng coordinates |
| `product_category_name_translation.csv` | 71 | 2 | Portuguese-to-English product category mapping |

---

## Analysis Workflow

Inside `notebooks/olist_eda.ipynb` (and `src/olist_eda.py`), the analysis follows a structured pipeline:

1. **Setup & Data Loading:** Loads all 9 CSVs from `../data` (with an automatic `/content` fallback in the notebook for Google Colab).
2. **Data Quality Audit:** Summarizes row/column counts, duplicate rows (`261,831` exact duplicates in geolocation), and missing values across tables (`orders`: 4,908; `reviews`: 145,903; `products`: 2,448).
3. **Data Cleaning:**
   - Parses order and review timestamps into `datetime`.
   - Renames misspelled product columns (`product_name_lenght` → `product_name_length`, `product_description_lenght` → `product_description_length`).
   - Translates Portuguese product categories to English and labels missing categories (`610` products) as `unknown`.
   - Imputes missing product dimensions (`2` rows) with column medians.
   - Deduplicates orders with multiple reviews by keeping the latest `review_answer_timestamp` (`551` older duplicates removed).
   - Filters geolocation coordinates to Brazilian bounds (`lat` in `[-34, 6]`, `lng` in `[-74, -34]`) and aggregates median coordinates across `19,010` zip prefixes.
4. **Order-Level Feature Engineering:** Aggregates item prices and freight per `order_id` before merging so joins never double-count revenue (`99,441` total orders; `96,478` delivered), and computes `month`, `weekday`, `hour`, `delivery_days`, `delay_days`, and `is_late`.
5. **Exploratory Visualizations & Statistical Analysis:**
   - Order status breakdown and distributions for order value (log scale), delivery time, and review scores.
   - Monthly delivered orders and revenue (`Jan 2017` – `Aug 2018`) plus a weekday × hour purchase heatmap.
   - Top 10 revenue categories, top 10 customer states, state-level delivery/freight summary, customer scatter map, and seller concentration.
   - Payment type value shares and credit card average spend by installment count (`1`–`10`).
   - Review score breakdown across delivery-timing buckets (`7+ days early` to `8+ days late`).
   - Spearman rank correlation heatmap across price, freight, item count, delivery days, delay days, and review score.
   - Repeat-customer rate using `customer_unique_id`.

---

## Key Findings & Recommendations

### Summary Metrics (Delivered Orders)

- **Orders & Date Span:** `99,441` total orders (`Sep 4, 2016 – Oct 17, 2018`), of which `96,478` (**97.02%**) were delivered (`Sep 15, 2016 – Aug 29, 2018`) across `93,358` unique delivered customers.
- **Total Delivered Value:** **BRL 13,221,498.11** in product revenue and **BRL 2,198,275.64** in freight charges.
- **Order Economics:** Mean product value is **BRL 137.04** (median **BRL 86.57**), mean freight is **BRL 22.79** (median **BRL 17.17**), and mean items per order is **1.14**.
- **Delivery & Ratings:** Mean delivery time is **12.56 days** (median **10.22 days**), and the overall mean review score is **4.16 / 5.00**.

### Key Observations

1. **Growth:** Monthly delivered orders grew from **750** (Jan 2017) to a peak of **7,289** (Nov 2017, coinciding with Black Friday), then stabilized between **6,099 and 7,069** orders per month from Jan to Aug 2018.
2. **Shopping Timing:** Order volume is higher on weekdays than weekends (highest on Monday, lowest on Saturday) and peaks between **10:00 and 22:00**.
3. **Top Categories:** `health_beauty` (**BRL 1,233,131.72**, 9,465 items), `watches_gifts` (**BRL 1,166,176.98**, 5,859 items), and `bed_bath_table` (**BRL 1,023,434.76**, 10,953 items) lead total product revenue (`bed_bath_table` sells more units than `watches_gifts` at a lower average price).
4. **Geographic Concentration:** São Paulo (`SP`) accounts for **42.0%** of delivered orders and **59.7%** of sellers, enjoying the shortest average delivery time (**8.8 days**). Remote northern states such as `AP` (**27.2 days**) and `RR` (**29.4 days**) take nearly a month.
5. **Payment Behavior:** Credit cards represent **78.3%** of total payment value (mean **BRL 163.3**), followed by *boleto* at **17.9%** (mean **BRL 145.0**), vouchers (**2.4%**), and debit cards (**1.4%**). Larger card purchases tend to use more installments.
6. **Lateness Hurts Reviews:** Only **6.7%** of delivered orders arrived after the estimated date, yet their average review score drops from **4.29** (on-time) to **2.27** (late), falling to **1.70** when **8+ days late**.
7. **Correlations:** Review score has a weak negative Spearman correlation with `delivery_days` (**-0.23**) and `delay_days` (**-0.18**), while `freight` correlates moderately with `price` (**0.47**), `n_items` (**0.38**), and `delivery_days` (**0.38**).
8. **Low Retention:** Only **3.00%** of delivered customers placed more than one order.

### Recommendations & Limitations

- **Recommendations:** Expand seller recruitment or fulfillment hubs closer to distant northern/northeastern states, notify customers proactively when delays are expected, and test targeted post-purchase incentives to drive repeat orders.
- **Limitations:** Findings reflect observational associations rather than causal effects. Boundary months outside Jan 2017 – Aug 2018 are incomplete, and revenue figures represent delivered product price excluding freight.

---

## Prerequisites & How to Run

### What You Need

- **Python:** 3.8 or newer
- **Git:** To clone the repository
- **Python Packages** (defined in [`requirements.txt`](requirements.txt)):
  - `pandas`
  - `numpy`
  - `matplotlib`
  - `seaborn`
  - `jupyter`
  - `ipykernel`

### Option 1: Run Locally

1. **Clone the repository**

   ```bash
   git clone https://github.com/SadhaSri697/Brazilian-E-Commerce-Data-Analysis.git
   cd Brazilian-E-Commerce-Data-Analysis
   ```

2. **Create and activate a virtual environment**

   On **Windows (PowerShell)**:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

   On **macOS / Linux**:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. **Install dependencies**

   ```bash
   pip install -r requirements.txt
   ```

4. **Run the Jupyter Notebook**

   > **Important:** The notebook loads CSVs using the relative path `DATA = Path("../data")`. Make sure your Jupyter kernel working directory is `notebooks/` (this happens automatically if you open `notebooks/olist_eda.ipynb` in VS Code or launch Jupyter from inside `notebooks/`).

   ```bash
   cd notebooks
   python -m notebook olist_eda.ipynb
   ```

   Or execute the notebook headlessly from inside `notebooks/`:
   ```bash
   cd notebooks
   python -m nbconvert --to notebook --execute olist_eda.ipynb --inplace
   ```

   *Note:* The last two cells in the notebook clean up duplicate CSV uploads under `/content` for Google Colab and are harmless no-ops when running locally.

5. **Run the CLI script & verification tests (from repo root)**

   Run the full analysis and print summary metrics:
   ```bash
   python src/olist_eda.py
   ```

   Save all 8 EDA figures to `outputs/figures/`:
   ```bash
   python src/olist_eda.py --save-plots
   ```

   Run the data-integrity test suite:
   ```bash
   python -m unittest discover -s tests -v
   ```

### Option 2: Run in Google Colab

1. Upload `notebooks/olist_eda.ipynb` to [Google Colab](https://colab.research.google.com/).
2. Upload the `data/` folder (containing all 9 CSV files) to `/content/` in your Colab session.
3. Run all cells — the setup cell automatically detects `/content/**/olist_orders_dataset.csv` if `../data` is not found.

---

## License & Data Attribution

This repository uses separate licenses for the **analysis code** and the **underlying dataset**:

- **Code, Scripts, Tests & Notebook (`notebooks/olist_eda.ipynb`, `src/`, `tests/`):** Licensed under the **MIT License** — see [`LICENSE`](LICENSE) for full terms.
- **Dataset (`data/*.csv`):** Provided by **Olist** via [Kaggle (`olistbr/brazilian-ecommerce`)](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) and governed by the **Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International ([CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/))** license.
  - **Attribution:** Credit Olist and link to the dataset and license.
  - **NonCommercial:** Do not use the dataset for commercial purposes.
  - **ShareAlike:** Any adaptations or derivative distributions of the dataset must also be shared under CC BY-NC-SA 4.0.
