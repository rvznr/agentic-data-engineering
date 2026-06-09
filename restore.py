import pyodbc
import os
import time

# DYLD_LIBRARY_PATH ayarı (M1/M2 Mac için)
os.environ['DYLD_LIBRARY_PATH'] = '/opt/homebrew/opt/unixodbc/lib:' + os.environ.get('DYLD_LIBRARY_PATH','')

# SQL Server bağlantısı (autocommit=True restore için zorunlu)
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

# Restore başlat
print("AdventureWorksDW2019 restore işlemi başlatılıyor...")
cursor.execute("""
RESTORE DATABASE AdventureWorksDW2019
FROM DISK='/var/opt/mssql/data/AdventureWorks2019.bak'
WITH MOVE 'AdventureWorks2019' TO '/var/opt/mssql/data/AdventureWorksDW2019.mdf',
     MOVE 'AdventureWorks2019_log' TO '/var/opt/mssql/data/AdventureWorksDW2019_log.ldf',
     REPLACE
""")

# Restore bitene kadar bekle
while True:
    try:
        cursor.execute("SELECT state_desc FROM sys.databases WHERE name='AdventureWorksDW2019'")
        state = cursor.fetchone()[0]
        print(f"Current state: {state}")
        if state == 'ONLINE':
            break
    except pyodbc.OperationalError:
        print("SQL Server yanıt vermiyor, bekleniyor...")
    time.sleep(5)

print("Restore tamamlandı. Test sorgusu çalıştırılıyor...")

# Test sorgusu
cursor.execute("SELECT TOP 5 * FROM AdventureWorksDW2019.dbo.DimProduct")
for row in cursor.fetchall():
    print(row)

print("Test sorgusu tamamlandı.")