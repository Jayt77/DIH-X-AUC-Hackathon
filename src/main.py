"""
File: main.py
Description: Entry point for running menu engineering analysis.
Dependencies: os, pandas
Author: Hackathon Team
"""

import os

from src.models.data_loader import DataLoader
from src.services.menu_engineering_service import MenuEngineeringService


def run_menu_engineering() -> None:
    """
    Runs the menu engineering pipeline on available CSV data.

    Environment Variables:
        DATA_DIR: Root data directory (default: data)
        MENU_ITEMS_FILE: Path to dim_menu_items CSV
        MENU_ORDER_ITEMS_FILE: Path to fct_order_items CSV
        MENU_PLACE_ID: Optional place_id to filter
        MENU_OUTPUT_FILE: Optional output CSV path
    """
    data_dir = os.getenv("DATA_DIR", "data")
    menu_items_file = os.getenv(
        "MENU_ITEMS_FILE",
        "Menu Engineering Part 1/dim_menu_items.csv",
    )
    order_items_file = os.getenv(
        "MENU_ORDER_ITEMS_FILE",
        "Menu Engineering Part 2/fct_order_items.csv",
    )
    place_id = os.getenv("MENU_PLACE_ID")
    output_file = os.getenv("MENU_OUTPUT_FILE")

    loader = DataLoader(data_dir)
    service = MenuEngineeringService(loader)

    try:
        order_items = service.load_menu_data(menu_items_file, order_items_file, place_id)
    except FileNotFoundError as exc:
        print(f"Menu data files not found: {exc}")
        print("Download and extract Menu Engineering datasets into data/. See README.md.")
        return

    insights = service.build_menu_insights(order_items)
    summary = service.build_summary(insights)

    print("Menu Engineering Summary")
    for key, value in summary.items():
        print(f"- {key}: {value:,.2f}" if isinstance(value, float) else f"- {key}: {value}")

    if output_file:
        service.export_insights(insights, output_file)
        print(f"Insights exported to {output_file}")


if __name__ == "__main__":
    run_menu_engineering()
