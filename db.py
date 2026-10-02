import mysql.connector

def get_connection():
    return mysql.connector.connect(
        host="localhost", user="sangha",
        password="sangha123", database="sanghaconnect")