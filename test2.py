import pyodbc
import os

# DYLD_LIBRARY_PATH ayarı (M1/M2 Mac için)
os.environ['DYLD_LIBRARY_PATH'] = '/opt/homebrew/opt/unixodbc/lib:' + os.environ.get('DYLD_LIBRARY_PATH','')

# SQL Server connection (autocommit=True)
conn = pyodbc.connect(
    "Driver={ODBC Driver 18 for SQL Server};"
    "Server=localhost,1433;"
    "Database=master;"
    "UID=sa;"
    "PWD=MyStrong!Pass123;"
    "TrustServerCertificate=yes;",
    autocommit=True
)
cursor = conn.cursor()

# Logical file isimlerini al
cursor.execute("RESTORE FILELISTONLY FROM DISK='/var/opt/mssql/data/AdventureWorks2019.bak'")
for row in cursor.fetchall():
    print(row)