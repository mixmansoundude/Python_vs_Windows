from PyQt5.QtSql import QSqlTableModel
from PyQt5.QtWidgets import QMainWindow, QPushButton, QTableView, QVBoxLayout, QWidget


class ContactsWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("My contacts")
        self.model = QSqlTableModel(self)
        self.model.setTable("people")
        self.model.select()
        table = QTableView()
        table.setModel(self.model)
        add = QPushButton("Add a person")
        add.clicked.connect(lambda: self.model.insertRow(self.model.rowCount()))
        layout = QVBoxLayout()
        layout.addWidget(table)
        layout.addWidget(add)
        body = QWidget()
        body.setLayout(layout)
        self.setCentralWidget(body)
