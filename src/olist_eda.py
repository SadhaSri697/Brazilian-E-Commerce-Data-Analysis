"""Command-line Exploratory Data Analysis pipeline for the Olist Brazilian E-Commerce dataset.

Mirrors the cleaning, feature engineering, statistical summaries, and visualizations
from ``notebooks/olist_eda.ipynb`` so the repository can also be executed headlessly.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Optional

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


DATASET_FILES = {
    "orders": "olist_orders_dataset.csv",
    "items": "olist_order_items_dataset.csv",
    "payments": "olist_order_payments_dataset.csv",
    "reviews": "olist_order_reviews_dataset.csv",
    "products": "olist_products_dataset.csv",
    "customers": "olist_customers_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "geolocation": "olist_geolocation_dataset.csv",
    "translation": "product_category_name_translation.csv",
}


def default_data_dir() -> Path:
    """Return the repository ``data/`` directory."""
    return Path(__file__).resolve().parent.parent / "data"


def load_tables(data_dir: Path) -> dict[str, pd.DataFrame]:
    """Load all nine Olist CSV files from ``data_dir``."""
    if not data_dir.exists():
        raise FileNotFoundError(f"Data directory not found: {data_dir}")

    tables: dict[str, pd.DataFrame] = {}
    for name, filename in DATASET_FILES.items():
        csv_path = data_dir / filename
        if not csv_path.exists():
            raise FileNotFoundError(f"Missing required dataset file: {csv_path}")
        tables[name] = pd.read_csv(csv_path)
    return tables


def summarize_quality(tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Return row count, column count, duplicate rows, and missing cells per table."""
    return pd.DataFrame(
        {
            name: {
                "rows": len(frame),
                "columns": frame.shape[1],
                "duplicate_rows": int(frame.duplicated().sum()),
                "missing_cells": int(frame.isna().sum().sum()),
            }
            for name, frame in tables.items()
        }
    ).T


def clean_tables(
    tables: dict[str, pd.DataFrame],
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Clean timestamps, product categories/dimensions, duplicate reviews, and geolocation."""
    orders = tables["orders"].copy()
    reviews = tables["reviews"].copy()
    products = tables["products"].copy()
    geo = tables["geolocation"].copy()
    translation = tables["translation"]

    date_cols = [
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ]
    orders[date_cols] = orders[date_cols].apply(pd.to_datetime)
    reviews["review_answer_timestamp"] = pd.to_datetime(reviews["review_answer_timestamp"])

    products = products.rename(
        columns={
            "product_name_lenght": "product_name_length",
            "product_description_lenght": "product_description_length",
        }
    )
    products = products.merge(translation, on="product_category_name", how="left")
    products["category"] = (
        products["product_category_name_english"]
        .fillna(products["product_category_name"])
        .fillna("unknown")
    )
    dims = ["product_weight_g", "product_length_cm", "product_height_cm", "product_width_cm"]
    products[dims] = products[dims].fillna(products[dims].median())

    reviews_clean = reviews.sort_values("review_answer_timestamp").drop_duplicates(
        "order_id", keep="last"
    )

    geo_clean = geo.drop_duplicates()
    geo_clean = geo_clean[
        geo_clean["geolocation_lat"].between(-34, 6)
        & geo_clean["geolocation_lng"].between(-74, -34)
    ]
    zip_geo = geo_clean.groupby("geolocation_zip_code_prefix")[
        ["geolocation_lat", "geolocation_lng"]
    ].median()

    return orders, products, reviews_clean, zip_geo


def build_order_table(
    orders: pd.DataFrame,
    customers: pd.DataFrame,
    items: pd.DataFrame,
    reviews_clean: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Aggregate line items to order level and engineer delivery/time features."""
    order_value = items.groupby("order_id").agg(
        n_items=("order_item_id", "count"),
        price=("price", "sum"),
        freight=("freight_value", "sum"),
    )

    df = (
        orders.merge(customers, on="customer_id", how="left")
        .merge(order_value, on="order_id", how="left")
        .merge(reviews_clean[["order_id", "review_score"]], on="order_id", how="left")
    )

    day = pd.Timedelta(days=1)
    df["month"] = df["order_purchase_timestamp"].dt.to_period("M").dt.to_timestamp()
    df["weekday"] = df["order_purchase_timestamp"].dt.day_name()
    df["hour"] = df["order_purchase_timestamp"].dt.hour
    df["delivery_days"] = (
        df["order_delivered_customer_date"] - df["order_purchase_timestamp"]
    ) / day
    # Compare calendar dates because estimated delivery dates have no time-of-day component.
    df["delay_days"] = (
        df["order_delivered_customer_date"].dt.normalize()
        - df["order_estimated_delivery_date"]
    ) / day
    df["is_late"] = np.where(df["delay_days"].isna(), np.nan, df["delay_days"] > 0)

    if not df["order_id"].is_unique:
        raise AssertionError("Expected order_id to remain unique after merges.")

    delivered = df[df["order_status"] == "delivered"].copy()
    return df, delivered


def save_eda_plots(
    df: pd.DataFrame,
    delivered: pd.DataFrame,
    items: pd.DataFrame,
    orders: pd.DataFrame,
    products: pd.DataFrame,
    customers: pd.DataFrame,
    payments: pd.DataFrame,
    zip_geo: pd.DataFrame,
    output_dir: Path,
) -> list[Path]:
    """Generate and save all seven EDA charts into ``output_dir``."""
    output_dir.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid")
    saved: list[Path] = []

    # 1. Univariate distributions
    fig, axes = plt.subplots(1, 3, figsize=(17, 4))
    sns.histplot(delivered["price"], bins=50, log_scale=True, ax=axes[0])
    axes[0].set(title="Order value (log scale)", xlabel="BRL")
    sns.histplot(delivered["delivery_days"].clip(upper=60), bins=60, ax=axes[1])
    axes[1].set(title="Delivery time (capped at 60)", xlabel="Days")
    sns.countplot(data=delivered, x="review_score", ax=axes[2])
    axes[2].set(title="Review scores", xlabel="Score")
    plt.tight_layout()
    p1 = output_dir / "01_univariate_distributions.png"
    fig.savefig(p1, dpi=150)
    plt.close(fig)
    saved.append(p1)

    # 2. Monthly orders & revenue
    period = delivered[delivered["month"].between("2017-01-01", "2018-08-01")]
    monthly = period.groupby("month").agg(
        orders=("order_id", "count"), revenue=("price", "sum")
    )
    fig, axes = plt.subplots(2, 1, figsize=(14, 8), sharex=True)
    axes[0].plot(monthly.index, monthly["orders"], marker="o")
    axes[0].set_title("Delivered orders per month")
    axes[1].plot(monthly.index, monthly["revenue"] / 1e6, marker="o", color="darkorange")
    axes[1].set_title("Product revenue per month (BRL millions)")
    plt.tight_layout()
    p2 = output_dir / "02_monthly_orders_revenue.png"
    fig.savefig(p2, dpi=150)
    plt.close(fig)
    saved.append(p2)

    # 3. Weekday x hour heatmap
    order_days = [
        "Monday",
        "Tuesday",
        "Wednesday",
        "Thursday",
        "Friday",
        "Saturday",
        "Sunday",
    ]
    heat = pd.crosstab(df["weekday"], df["hour"]).reindex(order_days)
    fig = plt.figure(figsize=(15, 4))
    sns.heatmap(heat, cmap="YlGnBu")
    plt.title("Orders by weekday and hour")
    plt.tight_layout()
    p3 = output_dir / "03_orders_weekday_hour.png"
    fig.savefig(p3, dpi=150)
    plt.close(fig)
    saved.append(p3)

    # 4. Top categories & top states
    sales = (
        items.merge(orders[["order_id", "order_status"]], on="order_id")
        .query("order_status == 'delivered'")
        .merge(products[["product_id", "category"]], on="product_id", how="left")
    )
    cat = sales.groupby("category").agg(
        revenue=("price", "sum"), items_sold=("order_id", "count")
    )
    top_cats = cat.nlargest(10, "revenue")
    state = delivered.groupby("customer_state").agg(
        orders=("order_id", "count"),
        revenue=("price", "sum"),
        avg_freight=("freight", "mean"),
        avg_delivery_days=("delivery_days", "mean"),
    )
    top_states = state.nlargest(10, "orders")

    fig, axes = plt.subplots(1, 2, figsize=(16, 5))
    sns.barplot(x=top_cats["revenue"] / 1e6, y=top_cats.index, ax=axes[0])
    axes[0].set(title="Top 10 categories", xlabel="Revenue (BRL millions)", ylabel="")
    sns.barplot(x=top_states.index, y=top_states["orders"], ax=axes[1])
    axes[1].set(title="Top 10 states by orders", xlabel="State")
    plt.tight_layout()
    p4 = output_dir / "04_top_categories_and_states.png"
    fig.savefig(p4, dpi=150)
    plt.close(fig)
    saved.append(p4)

    # 5. Customer geolocation scatter
    points = customers.join(zip_geo, on="customer_zip_code_prefix").dropna()
    fig = plt.figure(figsize=(8, 8))
    plt.scatter(points["geolocation_lng"], points["geolocation_lat"], s=0.3, alpha=0.2)
    plt.title("Customer locations")
    plt.xlabel("Longitude")
    plt.ylabel("Latitude")
    plt.gca().set_aspect("equal")
    plt.tight_layout()
    p5 = output_dir / "05_customer_locations.png"
    fig.savefig(p5, dpi=150)
    plt.close(fig)
    saved.append(p5)

    # 6. Payment shares & installments
    pay = payments[payments["payment_type"] != "not_defined"]
    pay_summary = pay.groupby("payment_type")["payment_value"].agg(
        ["count", "sum", "mean"]
    )
    pay_summary["share_of_value_%"] = (
        pay_summary["sum"] / pay_summary["sum"].sum() * 100
    )
    card = pay[
        (pay["payment_type"] == "credit_card")
        & pay["payment_installments"].between(1, 10)
    ]

    fig, axes = plt.subplots(1, 2, figsize=(14, 4))
    sns.barplot(x=pay_summary.index, y=pay_summary["share_of_value_%"], ax=axes[0])
    axes[0].set(title="Share of payment value (%)", xlabel="")
    sns.barplot(
        data=card, x="payment_installments", y="payment_value", errorbar=None, ax=axes[1]
    )
    axes[1].set(
        title="Average card payment by installments",
        xlabel="Installments",
        ylabel="BRL",
    )
    plt.tight_layout()
    p6 = output_dir / "06_payments_and_installments.png"
    fig.savefig(p6, dpi=150)
    plt.close(fig)
    saved.append(p6)

    # 7. Delivery timing vs reviews & correlation heatmap
    timed = delivered.dropna(subset=["delay_days", "review_score"]).copy()
    timed["delay_group"] = pd.cut(
        timed["delay_days"],
        [-np.inf, -7, 0, 3, 7, np.inf],
        labels=[
            "7+ days early",
            "0-6 days early",
            "1-3 days late",
            "4-7 days late",
            "8+ days late",
        ],
    )
    by_delay = timed.groupby("delay_group", observed=True)["review_score"].agg(
        ["count", "mean"]
    )
    fig = plt.figure(figsize=(10, 4))
    sns.barplot(x=by_delay.index, y=by_delay["mean"])
    plt.title("Average review score by delivery timing")
    plt.xlabel("")
    plt.ylabel("Review score")
    plt.tight_layout()
    p7 = output_dir / "07_review_score_by_delivery_timing.png"
    fig.savefig(p7, dpi=150)
    plt.close(fig)
    saved.append(p7)

    num = delivered[
        ["price", "freight", "n_items", "delivery_days", "delay_days", "review_score"]
    ]
    corr = num.corr(method="spearman")
    fig = plt.figure(figsize=(8, 6))
    sns.heatmap(corr, annot=True, fmt=".2f", cmap="coolwarm", center=0)
    plt.title("Spearman correlation")
    plt.tight_layout()
    p8 = output_dir / "08_spearman_correlation.png"
    fig.savefig(p8, dpi=150)
    plt.close(fig)
    saved.append(p8)

    return saved


def run_eda(
    data_dir: Path,
    save_plots: bool = False,
    output_dir: Optional[Path] = None,
) -> dict[str, object]:
    """Run the full Olist EDA pipeline and return structured metrics."""
    tables = load_tables(data_dir)
    quality = summarize_quality(tables)
    orders, products, reviews_clean, zip_geo = clean_tables(tables)
    df, delivered = build_order_table(
        orders, tables["customers"], tables["items"], reviews_clean
    )

    timed = delivered.dropna(subset=["delay_days", "review_score"])
    per_customer = delivered.groupby("customer_unique_id")["order_id"].count()
    pay = tables["payments"][tables["payments"]["payment_type"] != "not_defined"]
    pay_summary = pay.groupby("payment_type")["payment_value"].agg(
        ["count", "sum", "mean"]
    )
    pay_summary["share_of_value_%"] = (
        pay_summary["sum"] / pay_summary["sum"].sum() * 100
    )

    sales = (
        tables["items"]
        .merge(orders[["order_id", "order_status"]], on="order_id")
        .query("order_status == 'delivered'")
        .merge(products[["product_id", "category"]], on="product_id", how="left")
    )
    top_categories = (
        sales.groupby("category")
        .agg(revenue=("price", "sum"), items_sold=("order_id", "count"))
        .nlargest(10, "revenue")
    )

    saved_plots: list[Path] = []
    if save_plots:
        target_dir = (
            output_dir
            if output_dir is not None
            else Path(__file__).resolve().parent.parent / "outputs" / "figures"
        )
        saved_plots = save_eda_plots(
            df=df,
            delivered=delivered,
            items=tables["items"],
            orders=orders,
            products=products,
            customers=tables["customers"],
            payments=tables["payments"],
            zip_geo=zip_geo,
            output_dir=target_dir,
        )

    return {
        "quality": quality,
        "reviews_removed": len(tables["reviews"]) - len(reviews_clean),
        "zip_prefixes": len(zip_geo),
        "total_orders": len(df),
        "delivered_orders": len(delivered),
        "unique_delivered_customers": len(per_customer),
        "repeat_customer_rate": float((per_customer > 1).mean()),
        "late_order_rate": float(timed["is_late"].mean()),
        "on_time_review_mean": float(
            timed.loc[timed["is_late"] == 0.0, "review_score"].mean()
        ),
        "late_review_mean": float(
            timed.loc[timed["is_late"] == 1.0, "review_score"].mean()
        ),
        "delivered_product_revenue_brl": float(delivered["price"].sum()),
        "delivered_freight_brl": float(delivered["freight"].sum()),
        "top_categories": top_categories,
        "payment_summary": pay_summary,
        "saved_plots": saved_plots,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run the Olist Brazilian E-Commerce EDA pipeline."
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=default_data_dir(),
        help="Path to the directory containing the 9 Olist CSV files.",
    )
    parser.add_argument(
        "--save-plots",
        action="store_true",
        help="Save generated figures as PNGs under outputs/figures/.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Optional directory for saved PNG figures.",
    )
    args = parser.parse_args()

    results = run_eda(
        data_dir=args.data_dir,
        save_plots=args.save_plots,
        output_dir=args.output_dir,
    )

    print("=== Data Quality Summary ===")
    print(results["quality"])
    print(
        f"\nReviews deduplicated: {results['reviews_removed']} | "
        f"Valid Brazilian zip prefixes: {results['zip_prefixes']:,}"
    )
    print(
        f"Orders: {results['total_orders']:,} total | "
        f"{results['delivered_orders']:,} delivered"
    )
    print(
        f"Delivered product revenue: BRL {results['delivered_product_revenue_brl']:,.2f} | "
        f"Freight: BRL {results['delivered_freight_brl']:,.2f}"
    )
    print(
        f"Unique delivered customers: {results['unique_delivered_customers']:,} | "
        f"Repeat customer rate: {results['repeat_customer_rate']:.2%}"
    )
    print(
        f"Late orders: {results['late_order_rate']:.1%} | "
        f"Mean review (on-time vs late): {results['on_time_review_mean']:.2f} vs "
        f"{results['late_review_mean']:.2f}"
    )
    print("\n=== Top 10 Categories by Delivered Revenue ===")
    print(results["top_categories"].round(2))
    print("\n=== Payment Summary ===")
    print(results["payment_summary"].round(1))
    if results["saved_plots"]:
        print(f"\nSaved {len(results['saved_plots'])} plots:")
        for path in results["saved_plots"]:
            print(f"  - {path}")


if __name__ == "__main__":
    main()
