# shopping list total - split into files like the tutorial said
import config
from utils import format_price, line_total

items = [
    ("apples", 0.5, 4),
    ("bread", 2.25, 1),
    ("milk", 1.1, 2),
]

print(config.SHOP_NAME)
print("-" * 24)
total = 0
for name, price, qty in items:
    cost = line_total(price, qty)
    total += cost
    print(f"{name:<10}{qty:>3} x {format_price(price)}")
print("-" * 24)
print("Total:", format_price(total))
