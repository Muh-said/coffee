from typing import TypedDict


class Product(TypedDict):
    name: str
    price: int
    description: str
    image: str


PRODUCTS: dict[str, Product] = {
    "espresso": {"name": "Espresso", "price": 18000, "description": "Kuchli ta'm, sof qahva. 30 ml.", "image": "https://images.unsplash.com/photo-1510707577719-ae7c14805e3a?auto=format&fit=crop&w=700&q=80"},
    "americano": {"name": "Americano", "price": 22000, "description": "Espresso va qaynoq suv. 200 ml.", "image": "https://images.unsplash.com/photo-1551030173-122aabc4489c?auto=format&fit=crop&w=700&q=80"},
    "cappuccino": {"name": "Cappuccino", "price": 28000, "description": "Espresso, sut va yumshoq ko‘pik. 250 ml.", "image": "https://images.unsplash.com/photo-1572442388796-11668a67e53d?auto=format&fit=crop&w=700&q=80"},
    "latte": {"name": "Latte", "price": 30000, "description": "Mayin sutli klassik qahva. 300 ml.", "image": "https://images.unsplash.com/photo-1461023058943-07fcbe16d735?auto=format&fit=crop&w=700&q=80"},
    "iced-latte": {"name": "Iced latte", "price": 32000, "description": "Espresso, sovuq sut va muz. 350 ml.", "image": "https://images.unsplash.com/photo-1517701604599-bb29b565090c?auto=format&fit=crop&w=700&q=80"},
    "raf": {"name": "Raf coffee", "price": 34000, "description": "Qaymoqli, xushbo‘y va juda mayin. 250 ml.", "image": "https://images.unsplash.com/photo-1498804103079-a6351b050096?auto=format&fit=crop&w=700&q=80"},
}