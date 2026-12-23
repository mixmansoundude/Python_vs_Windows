# Make a QR code for a line of text. The file is named qrcode.py, like the package it imports from.
from qrcode import QRCode

text = input("Text for the QR code: ")
qr = QRCode()
qr.add_data(text)
qr.make(fit=True)
qr.print_ascii()
