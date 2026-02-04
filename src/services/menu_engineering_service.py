"""
File: menu_engineering_service.py
Description: Menu engineering analytics and recommendation logic.
Dependencies: pandas, numpy
Author: Hackathon Team
"""

from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from src.models.data_loader import DataLoader


class MenuEngineeringService:
    """
    Provides menu engineering analytics such as profitability, popularity,
    and quadrant-based recommendations.
    """

    def __init__(self, data_loader: DataLoader, currency: str = "DKK") -> None:
        """
        Initializes the service with a data loader.

        Args:
            data_loader (DataLoader): Utility for loading CSV data.
            currency (str): Currency label for reporting.
        """
        self.data_loader = data_loader
        self.currency = currency

    def load_menu_data(
        self,
        menu_items_file: str,
        order_items_file: str,
        place_id: Optional[str] = None,
    ) -> pd.DataFrame:
        """
        Loads menu and order data from CSVs and prepares a merged dataset.

        Args:
            menu_items_file (str): CSV path for dim_menu_items.
            order_items_file (str): CSV path for fct_order_items.
            place_id (Optional[str]): Filter for a specific place/merchant.

        Returns:
            pd.DataFrame: Normalized order items with menu metadata.
        """
        menu_items = self.data_loader.load_csv(menu_items_file)
        order_items = self.data_loader.load_csv(order_items_file)
        return self.prepare_order_items(menu_items, order_items, place_id)

    def prepare_order_items(
        self,
        menu_items: pd.DataFrame,
        order_items: pd.DataFrame,
        place_id: Optional[str] = None,
    ) -> pd.DataFrame:
        """
        Normalizes order items and enriches them with menu metadata.

        Expected columns (flexible naming):
            - Menu items: id/menu_item_id, title, status (optional)
            - Order items: menu_item_id/item_id/product_id, quantity, price, cost (optional)
            - Order items: place_id/location_id (optional)

        Args:
            menu_items (pd.DataFrame): Menu items master list.
            order_items (pd.DataFrame): Order line items.
            place_id (Optional[str]): Filter for a specific place/merchant.

        Returns:
            pd.DataFrame: Cleaned and normalized order item data.
        """
        menu_id_col = self._resolve_column(menu_items, ["id", "menu_item_id", "item_id"])
        menu_title_col = self._resolve_column(menu_items, ["title", "name", "menu_item_title"])
        menu_status_col = self._resolve_column(
            menu_items,
            ["status", "is_active", "available"],
            optional=True,
        )

        order_menu_id_col = self._resolve_column(
            order_items,
            ["menu_item_id", "item_id", "product_id", "menu_item"],
        )
        order_qty_col = self._resolve_column(order_items, ["quantity", "qty", "item_quantity"])
        order_price_col = self._resolve_column(order_items, ["price", "unit_price", "item_price"])
        order_cost_col = self._resolve_column(
            order_items,
            ["cost", "unit_cost", "item_cost"],
            optional=True,
        )
        order_place_col = self._resolve_column(
            order_items,
            ["place_id", "location_id", "merchant_id"],
            optional=True,
        )
        order_title_col = self._resolve_column(
            order_items,
            ["title", "item_name", "menu_item_title"],
            optional=True,
        )

        normalized = order_items.copy()
        normalized = normalized.rename(
            columns={
                order_menu_id_col: "menu_item_id",
                order_qty_col: "quantity",
                order_price_col: "unit_price",
            }
        )

        if order_cost_col:
            normalized = normalized.rename(columns={order_cost_col: "unit_cost"})
        else:
            normalized["unit_cost"] = 0.0

        if order_place_col:
            normalized = normalized.rename(columns={order_place_col: "place_id"})

        if order_title_col:
            normalized = normalized.rename(columns={order_title_col: "item_title"})
        else:
            normalized["item_title"] = np.nan

        if place_id and "place_id" in normalized.columns:
            normalized = normalized[normalized["place_id"].astype(str) == str(place_id)]

        menu_subset = menu_items[[menu_id_col, menu_title_col]].copy()
        menu_subset = menu_subset.rename(
            columns={menu_id_col: "menu_item_id", menu_title_col: "menu_title"}
        )

        if menu_status_col:
            menu_subset["menu_status"] = menu_items[menu_status_col]
        else:
            menu_subset["menu_status"] = "unknown"

        merged = normalized.merge(menu_subset, on="menu_item_id", how="left")
        merged["item_title"] = merged["item_title"].fillna(merged["menu_title"])

        merged["unit_price"] = merged["unit_price"].astype(float)
        merged["unit_cost"] = merged["unit_cost"].fillna(0).astype(float)
        merged["quantity"] = merged["quantity"].astype(float)
        merged["item_revenue"] = merged["unit_price"] * merged["quantity"]
        merged["item_cost"] = merged["unit_cost"] * merged["quantity"]

        return merged

    def build_menu_insights(self, order_items: pd.DataFrame) -> pd.DataFrame:
        """
        Builds menu engineering insights from prepared order data.

        Args:
            order_items (pd.DataFrame): Normalized order items.

        Returns:
            pd.DataFrame: Menu insights with classification and recommendations.
        """
        grouped = (
            order_items.groupby(["menu_item_id", "item_title"], dropna=False)
            .agg(
                total_quantity=("quantity", "sum"),
                total_revenue=("item_revenue", "sum"),
                total_cost=("item_cost", "sum"),
                avg_price=("unit_price", "mean"),
                avg_cost=("unit_cost", "mean"),
                menu_status=("menu_status", "last"),
            )
            .reset_index()
        )

        grouped["contribution_margin"] = grouped["total_revenue"] - grouped["total_cost"]
        grouped["margin_percentage"] = np.where(
            grouped["total_revenue"] > 0,
            (grouped["contribution_margin"] / grouped["total_revenue"]) * 100,
            0,
        )

        total_qty = grouped["total_quantity"].sum()
        grouped["popularity_score"] = np.where(
            total_qty > 0,
            grouped["total_quantity"] / total_qty,
            0,
        )

        popularity_threshold = grouped["total_quantity"].median()
        margin_threshold = grouped["contribution_margin"].median()

        grouped["category"] = grouped.apply(
            lambda row: self._classify_item(row, popularity_threshold, margin_threshold),
            axis=1,
        )
        grouped["suggested_action"] = grouped.apply(
            lambda row: self._recommend_action(row["category"], row["margin_percentage"]),
            axis=1,
        )

        grouped["price_hint"] = grouped.apply(
            lambda row: self._price_hint(row["category"], row["avg_price"], row["margin_percentage"]),
            axis=1,
        )

        return grouped.sort_values(["category", "total_revenue"], ascending=[True, False])

    def build_summary(self, insights: pd.DataFrame) -> Dict[str, float]:
        """
        Builds a summary of menu performance metrics.

        Args:
            insights (pd.DataFrame): Menu insights dataframe.

        Returns:
            Dict[str, float]: Summary metrics.
        """
        return {
            "total_items": float(insights.shape[0]),
            "total_revenue": float(insights["total_revenue"].sum()),
            "total_cost": float(insights["total_cost"].sum()),
            "total_margin": float(insights["contribution_margin"].sum()),
            "average_margin_pct": float(insights["margin_percentage"].mean()),
        }

    def export_insights(self, insights: pd.DataFrame, output_path: str) -> None:
        """
        Exports menu insights to a CSV file.

        Args:
            insights (pd.DataFrame): Menu insights dataframe.
            output_path (str): File path to save the CSV.
        """
        insights.to_csv(output_path, index=False)

    def _resolve_column(
        self,
        df: pd.DataFrame,
        candidates: List[str],
        optional: bool = False,
    ) -> Optional[str]:
        """
        Finds a column name that exists in the dataframe.

        Args:
            df (pd.DataFrame): DataFrame to inspect.
            candidates (List[str]): Candidate column names.
            optional (bool): Whether to allow missing columns.

        Returns:
            Optional[str]: The resolved column name or None if optional.
        """
        for candidate in candidates:
            if candidate in df.columns:
                return candidate
        if optional:
            return None
        raise ValueError(f"Missing required column. Expected one of: {candidates}")

    def _classify_item(
        self,
        row: pd.Series,
        popularity_threshold: float,
        margin_threshold: float,
    ) -> str:
        """
        Classifies a menu item into menu engineering quadrants.

        Args:
            row (pd.Series): Menu item row.
            popularity_threshold (float): Median quantity threshold.
            margin_threshold (float): Median margin threshold.

        Returns:
            str: Category label (star, plowhorse, puzzle, dog).
        """
        popularity = row["total_quantity"] >= popularity_threshold
        margin = row["contribution_margin"] >= margin_threshold

        if popularity and margin:
            return "star"
        if popularity and not margin:
            return "plowhorse"
        if not popularity and margin:
            return "puzzle"
        return "dog"

    def _recommend_action(self, category: str, margin_pct: float) -> str:
        """
        Generates action guidance based on category.

        Args:
            category (str): Menu engineering category.
            margin_pct (float): Margin percentage for context.

        Returns:
            str: Recommended action.
        """
        if category == "star":
            return "Promote aggressively and protect availability."
        if category == "plowhorse":
            return "Increase margin via portion control or price optimization."
        if category == "puzzle":
            return "Improve discoverability with placement, bundles, or description tweaks."
        if margin_pct < 5:
            return "Consider removal or full recipe redesign."
        return "Evaluate for removal, seasonal rotation, or re-engineering."

    def _price_hint(self, category: str, avg_price: float, margin_pct: float) -> str:
        """
        Suggests pricing hints based on category and margins.

        Args:
            category (str): Menu engineering category.
            avg_price (float): Average selling price.
            margin_pct (float): Margin percentage.

        Returns:
            str: Pricing hint description.
        """
        if avg_price == 0:
            return "Price data missing. Validate pricing data source."
        if category == "plowhorse":
            return f"Test +5% to +8% pricing (current avg {self.currency} {avg_price:,.2f})."
        if category == "puzzle":
            return f"Test bundles or limited-time offers around {self.currency} {avg_price:,.2f}."
        if category == "dog" and margin_pct < 5:
            return "Limit promotions; focus on cost reduction before price changes."
        return "Maintain pricing and monitor weekly performance."
