import pyodbc
from datetime import timedelta

JWT_SECRET_KEY = "kunci_rahasia_super_aman_123"
JWT_EXPIRES = timedelta(hours=2)

conn = pyodbc.connect(
    "Driver={ODBC Driver 17 for SQL Server};"
    "Server=LAPTOP-8AAVFPM\\ATTILABACHRI;"
    "Database=SISTEM_BENGKEL_API;"
    "Trusted_Connection=yes;"
)
