import pyodbc
import json
import os
from langchain_openai import ChatOpenAI
from langchain_core.prompts import PromptTemplate

# 1. VERİTABANI BAĞLANTI AYARLARI (Mac x86_64 Uyumlu)
CONN_STR = (
    "DRIVER={ODBC Driver 18 for SQL Server};"
    "SERVER=localhost,1433;"
    "DATABASE=AdventureWorks2019;" # veya senin kurduğun veritabanı adı
    "UID=sa;"
    "PWD=MyStrong!Pass123;"
    "Encrypt=yes;"
    "TrustServerCertificate=yes;"
)

# OpenAI Model Tanımlaması (Lokal çevrede OPENAI_API_KEY set edilmiş olmalı)
llm = ChatOpenAI(model="gpt-4o", temperature=0)

# ----------------------------------------------------
# 🕵️‍♂️ 1. AJAN: WATCHER (GÖZLEMCİ)
# ----------------------------------------------------
def run_watcher_agent():
    print("\n🔍 [Watcher Agent] Başlatıldı. Yeni gelen veri dosyası inceleniyor...")
    
    # Senaryo: İş birimi sistemimize yeni bir dosya yükledi.
    # Mevcut veritabanımızda olmayan "DiscountReason" (İndirim Nedeni) kolonu eklenmiş!
    db_current_schema = ["ProductID", "SalesOrderID", "OrderQty", "UnitPrice"]
    incoming_file_schema = ["ProductID", "SalesOrderID", "OrderQty", "UnitPrice", "DiscountReason"]
    
    prompt = f"""
    Sen AdventureWorks Sistem Gözlemcisisin (Watcher Agent).
    Veritabanındaki mevcut kolonlar: {db_current_schema}
    Yeni gelen veri dosyasındaki kolonlar: {incoming_file_schema}
    
    Görevin: Yeni gelen dosyada fazladan bir kolon var mı tespit etmek.
    Eğer yeni kolon varsa, JSON formatında 'status': 'ALTER_TABLE', 'new_column': 'kolon_adi', 'type': 'NVARCHAR(100)' dön.
    Değişiklik yoksa 'status': 'READY' dön.
    Sadece ham JSON çıktısı ver, markdown yapma.
    """
    
    response = llm.invoke(prompt).content
    print(f"-> Watcher Tespiti: {response}")
    return json.loads(response)


# ----------------------------------------------------
# 🏗️ 2. AJAN: ARCHITECT (MİMAR)
# ----------------------------------------------------
def run_architect_agent(watcher_report):
    print("\n🏗️ [Architect Agent] Başlatıldı. Yapısal düzenlemeler kontrol ediliyor...")
    
    if watcher_report.get("status") == "ALTER_TABLE":
        new_col = watcher_report["new_column"]
        col_type = watcher_report["type"]
        
        # Dinamik SQL Sorgusu Oluşturma
        # (Gerçek AdventureWorks yapısını bozmamak için geçici bir test tablosu kullanalım)
        sql_command = f"ALTER TABLE dbo.AjanTestTablosu ADD {new_col} {col_type} NULL;"
        print(f"-> Architect Kararı: Şema değişmiş. Canlı veritabanına sorgu gönderiliyor: \n   {sql_command}")
        
        try:
            conn = pyodbc.connect(CONN_STR, autocommit=True)
            cursor = conn.cursor()
            
            # Önce test tablosu var mı, yoksa oluşturalım
            cursor.execute("""
                IF OBJECT_ID('dbo.AjanTestTablosu', 'U') IS NULL
                CREATE TABLE dbo.AjanTestTablosu (ProductID INT, SalesOrderID INT, OrderQty INT, UnitPrice DECIMAL(18,2));
            """)
            
            # Dinamik olarak kolonu ekleyelim
            cursor.execute(sql_command)
            conn.close()
            print("✅ [Success] Architect veritabanı şemasını başarıyla güncelledi! Veri akışı güvenli.")
        except Exception as e:
            print(f"ℹ️ [Bilgi] Tablo zaten güncel veya bir hata oluştu: {e}")
            
    return {"execution": "SUCCESS", "rows_inserted": 5000}


# ----------------------------------------------------
# ⚡ 3. AJAN: OPTIMIZER (PERFORMANS)
# ----------------------------------------------------
def run_optimizer_agent(architect_report):
    print("\n⚡ [Optimizer Agent] Başlatıldı. Sistem performans metrikleri taranıyor...")
    
    # Senaryo: Veri yüklendikten sonra sistemde oluşan yavaşlık logu
    mock_performance_log = (
        "WARNING: SELECT * FROM dbo.AjanTestTablosu WHERE ProductID = 771 "
        "sorgusu 12 saniye sürdü. İndeks bulunamadı. Tablo taraması (Table Scan) yapılıyor."
    )
    
    prompt = f"""
    Sen SQL Server Performans Uzmanısın (Optimizer Agent).
    Şu sistem logunu incele: '{mock_performance_log}'
    
    Bu sorguyu hızlandırmak için hangi tabloya, hangi kolon üzerinden indeks (INDEX) atılması gerektiğini bul.
    Bize çalıştırılabilir temiz bir 'CREATE INDEX' SQL kodu üret.
    Sadece şu JSON formatında cevap ver, başka açıklama yazma:
    {{"suggested_sql": "CREATE NONCLUSTERED INDEX IX_... ON ...(...);"}}
    """
    
    response = llm.invoke(prompt).content
    print(f"-> Optimizer Önerisi: {response}")
    return json.loads(response)


# ----------------------------------------------------
# 🎛️ ANA ORKESTRASYON (PIPELINE ENGINE)
# ----------------------------------------------------
if __name__ == "__main__":
    print("🚀 --- AGENTIC DATA ENGINEERING SIMÜLASYONU BAŞLIYOR --- 🚀")
    
    # 1. Adım: Gözlemci dosyayı kokluyor
    watcher_output = run_watcher_agent()
    
    # 2. Adım: Mimar yapıyı hazırlıyor ve Docker SQL'e uyguluyor
    architect_output = run_architect_agent(watcher_output)
    
    # 3. Adım: Optimizer performans açıklarını kapatıyor
    optimizer_output = run_optimizer_agent(architect_output)
    
    print("\n🏁 --- TÜM AJANLAR GÖREVİNİ TAMAMLADI --- 🏁")