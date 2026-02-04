# FlavorCraft Menu Intelligence

## Overview
FlavorCraft Menu Intelligence is a menu engineering module that analyzes sales and cost data to
classify menu items into the four classic quadrants (stars, plowhorses, puzzles, dogs). The module
produces clear recommendations to improve profitability, pricing, and promotion decisions.

## What the Solution Delivers
- **Profitability insights**: Contribution margin and margin % by menu item.
- **Popularity insights**: Sales volume distribution and popularity score.
- **Quadrant classification**: Stars, Plowhorses, Puzzles, Dogs.
- **Actionable guidance**: Pricing hints and optimization actions for each category.

## Menu Engineering Data Explained
The menu engineering datasets are split across **Menu Engineering Part 1** and **Menu Engineering Part 2**.
The module focuses on a small set of high-impact tables to answer profitability and demand questions.

### Core Tables Used
| Table | Why it Matters | Example Fields | Notes |
| --- | --- | --- | --- |
| `dim_menu_items` | Menu catalog and configuration | `id`, `title`, `price`, `status` | The master list of items and their listed prices. |
| `fct_order_items` | Sales transactions by item | `menu_item_id`, `quantity`, `price`, `cost` | Used to compute revenue, cost of goods, and quantities. |
| `dim_bill_of_materials` | Recipe/ingredient cost modeling (optional) | `menu_item_id`, `item_id`, `quantity` | Helpful if cost is missing in `fct_order_items`. |

### How Data is Interpreted
- **Popularity** is calculated by total quantity sold per item.
- **Contribution margin** is calculated as `revenue - cost`.
- **Menu status** is pulled from `dim_menu_items` to flag inactive items.

### Minimum Columns Needed for Analysis
| Dataset | Required Columns | Optional Columns |
| --- | --- | --- |
| `dim_menu_items` | `id`/`menu_item_id`, `title` | `status` |
| `fct_order_items` | `menu_item_id`/`item_id`, `quantity`, `price` | `cost`, `place_id` |

### Why This Matters
This structure allows the team to:
- Identify items with strong demand but weak margins (plowhorses).
- Spot high-margin items that need better placement or marketing (puzzles).
- Protect top performers with both strong margins and popularity (stars).
- Remove or redesign items with weak demand and weak margins (dogs).
