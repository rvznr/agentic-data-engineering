import pyodbc
import os

# DYLD_LIBRARY_PATH ayarı
os.environ['DYLD_LIBRARY_PATH'] = '/usr/local/opt/unixodbc/lib:' + os.environ.get('DYLD_LIBRARY_PATH','')

# Connection, autocommit=True ekliyoruz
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

# Restore komutu artık transaction dışı çalışacak
cursor.execute("""
RESTORE DATABASE AdventureWorksDW2019
FROM DISK='/var/opt/mssql/data/AdventureWorks2019.bak'
WITH MOVE 'AdventureWorksDW2019_Data' TO '/var/opt/mssql/data/AdventureWorksDW2019.mdf',
     MOVE 'AdventureWorksDW2019_Log' TO '/var/opt/mssql/data/AdventureWorksDW2019_log.ldf'
""")

# Test
cursor.execute("SELECT TOP 5 * FROM AdventureWorksDW2019.dbo.DimProduct")
for row in cursor.fetchall():
    print(row)