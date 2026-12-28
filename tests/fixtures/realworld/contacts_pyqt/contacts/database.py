from PyQt5.QtSql import QSqlDatabase, QSqlQuery


def open_database(path):
    db = QSqlDatabase.addDatabase("QSQLITE")
    db.setDatabaseName(path)
    if not db.open():
        return False
    return QSqlQuery().exec_("CREATE TABLE IF NOT EXISTS people (name TEXT, phone TEXT)")
