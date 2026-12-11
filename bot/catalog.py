from typing import TypedDict


class Product(TypedDict):
    name: str
    price: int


PRODUCTS: dict[str, Product] = {
    "espresso": {"name": "Espresso", "price": 18000},
    "americano": {"name": "Americano", "price": 22000},
    "cappuccino": {"name": "Cappuccino", "price": 28000},
    "latte": {"name": "Latte", "price": 30000},
    "iced-latte": {"name": "Iced latte", "price": 32000},
    "raf": {"name": "Raf coffee", "price": 34000},
}