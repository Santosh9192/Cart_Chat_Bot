"""Write sample order records to data/orders.csv (for demos and tests).

Run from backend/: python scripts/seed_orders.py
The server imports this CSV into the orders table on start when the table is empty.
"""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config import ORDERS_CSV
from src.store import load_orders_csv

COLUMNS = [
    "order_id",
    "customer_email",
    "customer_name",
    "status",
    "items",
    "total",
    "placed_at",
    "shipped_at",
    "delivered_at",
]

SAMPLE_ORDERS = [
    {
        "order_id": "BC-1001",
        "customer_email": "asha.rao@example.com",
        "customer_name": "Asha Rao",
        "status": "delivered",
        "items": "Wireless Mouse x1, USB-C Cable x2",
        "total": "34.97",
        "placed_at": "2026-12-01",
        "shipped_at": "2026-12-02",
        "delivered_at": "2026-12-05",
    },
    {
        "order_id": "BC-1002",
        "customer_email": "liam.chen@example.com",
        "customer_name": "Liam Chen",
        "status": "shipped",
        "items": "Bluetooth Headphones x1",
        "total": "59.99",
        "placed_at": "2026-12-10",
        "shipped_at": "2026-12-11",
        "delivered_at": "",
    },
    {
        "order_id": "BC-1003",
        "customer_email": "maria.silva@example.com",
        "customer_name": "Maria Silva",
        "status": "paid",
        "items": "Smart Watch x1",
        "total": "129.00",
        "placed_at": "2026-12-15",
        "shipped_at": "",
        "delivered_at": "",
    },
    {
        "order_id": "BC-1004",
        "customer_email": "noah.patel@example.com",
        "customer_name": "Noah Patel",
        "status": "delivered",
        "items": "Portable Charger x1, Phone Case x1",
        "total": "42.50",
        "placed_at": "2026-12-03",
        "shipped_at": "2026-12-04",
        "delivered_at": "2026-12-08",
    },
    {
        "order_id": "BC-1005",
        "customer_email": "emma.wilson@example.com",
        "customer_name": "Emma Wilson",
        "status": "returned",
        "items": "Keyboard x1",
        "total": "49.99",
        "placed_at": "2026-11-25",
        "shipped_at": "2026-11-26",
        "delivered_at": "2026-11-29",
    },
    {
        "order_id": "BC-1006",
        "customer_email": "olivia.brown@example.com",
        "customer_name": "Olivia Brown",
        "status": "cancelled",
        "items": "Tablet Stand x1",
        "total": "24.00",
        "placed_at": "2026-12-09",
        "shipped_at": "",
        "delivered_at": "",
    },
]


def main() -> None:
    ORDERS_CSV.parent.mkdir(parents=True, exist_ok=True)
    with ORDERS_CSV.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(SAMPLE_ORDERS)
    imported = load_orders_csv(ORDERS_CSV)
    print(f"Wrote {len(SAMPLE_ORDERS)} orders to {ORDERS_CSV} and loaded {imported} into the database.")


if __name__ == "__main__":
    main()
