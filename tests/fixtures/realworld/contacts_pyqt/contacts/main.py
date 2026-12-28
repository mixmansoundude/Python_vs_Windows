import sys

from PyQt5.QtWidgets import QApplication

from .database import open_database
from .window import ContactsWindow


def main():
    app = QApplication(sys.argv)
    if not open_database("contacts.sqlite"):
        sys.exit("The contacts file could not be opened")
    window = ContactsWindow()
    window.show()
    sys.exit(app.exec_())
