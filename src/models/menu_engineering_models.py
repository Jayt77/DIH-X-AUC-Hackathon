"""
File: menu_engineering_models.py
Description: Data models for menu engineering analysis.
Dependencies: dataclasses, typing
Author: Hackathon Team
"""

from dataclasses import dataclass
from typing import Optional


@dataclass
class MenuItemMetrics:
    """
    Aggregated metrics for a menu item.

    Attributes:
        menu_item_id (str): Unique identifier for the menu item.
        title (str): Human-readable menu item name.
        total_quantity (float): Total units sold.
        total_revenue (float): Total revenue in DKK.
        total_cost (float): Total cost of goods in DKK.
        contribution_margin (float): Revenue minus cost.
        margin_percentage (float): Contribution margin percentage.
        popularity_score (float): Relative popularity score.
        category (str): Menu engineering quadrant classification.
        suggested_action (Optional[str]): Recommended action for improvement.
    """

    menu_item_id: str
    title: str
    total_quantity: float
    total_revenue: float
    total_cost: float
    contribution_margin: float
    margin_percentage: float
    popularity_score: float
    category: str
    suggested_action: Optional[str] = None
