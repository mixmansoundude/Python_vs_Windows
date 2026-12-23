import config


def format_price(value):
    return config.CURRENCY + format(value, ".2f")


def line_total(price, qty):
    return round(price * qty, 2)
