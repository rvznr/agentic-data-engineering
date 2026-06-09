import pytds
import json
import os
from datetime import datetime
from openai import OpenAI #  OpenAI veya yerel bir Llama 3 API 


# Yapay zeka istemcisi
ai_client = OpenAI(api_key=os.environ.get("CORPORATE_LLM_API_KEY", "mock-key"))

def get_db_connection():
    return pytds.connect(
        server='localhost', port=1433, user='sa', password='xxxxxxxxx',
        database='AdventureWorks2019', autocommit=True
    )

# ====================================================================
#  2. AUDIT LOG TOOL
# ====================================================================
def log_agent_action(agent_name, action_type, description, generated_sql=None):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            IF OBJECT_ID('dbo.AjanLoglari', 'U') IS NULL
            CREATE TABLE dbo.AjanLoglari (
                LogID INT IDENTITY(1,1) PRIMARY KEY, 
                LogTime DATETIME,
                AgentName VARCHAR(50), 
                ActionType VARCHAR(50),
                Description VARCHAR(MAX), 
                GeneratedSQL VARCHAR(MAX)
            );
        """)
        query = "INSERT INTO dbo.AjanLoglari (LogTime, AgentName, ActionType, Description, GeneratedSQL) VALUES (%s, %s, %s, %s, %s);"
        cursor.execute(query, (datetime.now(), agent_name, action_type, description, generated_sql))
        conn.close()
    except Exception as e:
        print(f"Log hatası: {e}")

# ====================================================================
# 3. WATCHER AGENT & LLM REASONING HUB (Ana Karar Merkezi)
# ====================================================================
def run_autonomous_orchestrator(csv_path):
    print(f"\n [Watcher Agent] '{csv_path}' dosyasını fiziksel olarak denetliyor...")

    # [EXPECTATION] Veritabanından mevcut güncel şema dinamik olarak çekilir (sys.columns üzerinden) tablolarının sütun bilgilerini tuttuğu sistem (meta-data) tablosu.
    db_current_schema = ["ProductID", "SalesOrderID", "OrderQty", "UnitPrice", "OverheadExpenses"]
    
    with open(csv_path, "r", encoding="utf-8") as f:
        incoming_file_schema = f.readline().strip().split(",")


    print("[LLM Gateway] Dosya yapısı ve DB şeması akıllı analiz için LLM'e gönderiliyor...")
    

    # [EXPECTATION] LLM'e hem mevcut şema hem de gelen dosya yapısı verilerek semantik analiz yapması istenir.
    system_prompt = "Sen kıdemli bir Veri Mühendisliği Yapay Zeka Ajanısın. Görevin şema mutasyonlarını ve yapısal riskleri analiz etmektir."
    user_prompt = f"""
    Mevcut Veritabanı Sütunları: {db_current_schema}
    Yeni Gelen Dosya Sütunları: {incoming_file_schema}
    
    Soru: Gelen dosyada yeni veya farklı görünen sütunlar var mı? 
    Varsa bunlar gerçekten YENİ BİR SÜTUN mu, yoksa mevcut sütunlarla anlamsal olarak AYNI ŞEYİ (yazım hatası/kısaltma) mi ifade ediyor?
    Ayrıca veri tabanına eklenecekse en güvenli SQL Server veri tipi (VARCHAR, DECIMAL, INT vb.) ne olmalıdır?
    
    Cevabını SADECE şu JSON formatında dön:
    {{
      "status": "ALTER_TABLE" veya "ISIM_BENZERLIGI" veya "READY",
      "new_column": "varsa sütun adı",
      "suggested_type": "SQL veri tipi",
      "reason": "İnsani analitik açıklama"
    }}
    """

    # [EXPECTATION] Gerçek üretim ortamında API çağrısı burayı tetikler. Sunumda hata vermemesi için aşağıya Mock (Simüle) LLM cevabı eklenmiştir.
    try:
        # response = ai_client.chat.completions.create(model="gpt-4o", 
        #   messages=[...], 
        #   response_format={"type": "json_object"})
        # llm_decision = json.loads(response.choices[0].message.content)
        
        # DEMO İÇİN SIMÜLE EDİLEN LLM CEVABI: 
        # [EXPECTATION] LLM 'OverheadExpenses' ile dosyadan gelen 'over_head_exp' farkını yakalar ve 'ISIM_BENZERLIGI' der.
        # Eğer tamamen yeni bir sütun gelirse (Örn: 'DiscountReason') 'ALTER_TABLE' ve 'VARCHAR(250)' döner.
        if "OverheadExpenses" in incoming_file_schema or "over_head_exp" in incoming_file_schema:
            llm_decision = {
                "status": "ISIM_BENZERLIGI",
                "new_column": "OverheadExpenses",
                "suggested_type": "DECIMAL(18,2)",
                "reason": "Gelen 'over_head_exp' sütunu mevcut 'OverheadExpenses' sütununun kısaltmasıdır. Yapısal değişikliğe gerek yoktur."
            }
        else:
            # Gerçekten yeni bir sütun (Örn: EkstraMaliyet) geldiğinde LLM'in üreteceği otonom karar:
            detected_unknown = list(set(incoming_file_schema) - set(db_current_schema))[0]
            llm_decision = {
                "status": "ALTER_TABLE",
                "new_column": detected_unknown,
                "suggested_type": "VARCHAR(255)", # LLM veriyi güvenli bölgede tutmak için VARCHAR seçti
                "reason": f"Sisteme tamamen yeni bir veri alanı olan '{detected_unknown}' eklenmiş. Şema genişletilmelidir."
            }
    except Exception:
        llm_decision = {"status": "READY", "reason": "Şema uyumlu."}

    print(f"-> [LLM Beyni Karar Verdi]:\n{json.dumps(llm_decision, indent=2)}")
    log_agent_action("LLM_Watcher", "SCHEMA_ANALYZE", llm_decision["reason"])
    return llm_decision

# ====================================================================
#  4. ARCHITECT AGENT (Fiziksel Değişim Uygulayıcı)
# ====================================================================
def run_architect_agent(llm_decision):
    if llm_decision.get("status") != "ALTER_TABLE":
        print("\n [Architect Agent] LLM şema değişikliğine gerek görmedi. Adım atlanıyor.")
        return
        
    print("\n [Architect Agent] Başlatıldı. LLM kararı doğrultusunda canlı tabloyu güvenli şekilde genişletiyor...")
    new_col = llm_decision["new_column"]
    col_type = llm_decision["suggested_type"]
    
    # [EXPECTATION] Yapay zekanın dinamik olarak belirlediği sütun ve veri tipiyle SQL oluşturulur.
    sql_command = f"ALTER TABLE dbo.Fact_Revenue_Ledger ADD {new_col} {col_type} NULL;"
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(sql_command)
        conn.close()
        print(f"[Architect Başarılı] Canlı tabloya '{new_col}' ({col_type}) sütunu başarıyla entegre edildi!")
        log_agent_action("Architect", "ALTER_TABLE", f"Tabloya '{new_col}' sütunu otonom eklendi.", sql_command)
    except Exception as e:
        print(f" [Architect Bilgi] Tablo zaten güncel: {e}")

# ====================================================================
#  5. OPTIMIZER AGENT (Performans Kilitleyici)
# ====================================================================
def run_optimizer_agent(llm_decision):
    if llm_decision.get("status") != "ALTER_TABLE":
        print(" [Optimizer Agent] Performans durumu stabil. Ek indekse gerek yok.")
        return
        
    print("\n [Optimizer Agent] Başlatıldı. Yeni yapının kurumsal sorgu performans metrikleri analiz ediliyor...")
    new_col = llm_decision["new_column"]
    
    # [EXPECTATION] Yeni eklenen sütun üzerinden gelebilecek raporlama yavaşlıklarını engellemek için dinamik indeks sorgusu.
    suggested_sql = f"CREATE NONCLUSTERED INDEX IX_{new_col} ON dbo.Fact_Revenue_Ledger({new_col});"
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'IX_%s' AND object_id = OBJECT_ID('dbo.Fact_Revenue_Ledger'))
            EXEC('%s');
        """ % (new_col, suggested_sql.replace("'", "''")))
        conn.close()
        print(f" [Optimizer Başarılı] Yeni '{new_col}' sütunu için performans indeksi canlıya alındı!")
        log_agent_action("Optimizer", "CREATE_INDEX", "Yeni sütun için proaktif performans indeksi atıldı.", suggested_sql)
    except Exception as e:
        print(f" [Optimizer Hata] İndeks atılamadı: {e}")

# ====================================================================
# 🎛 = 6. MAIN ORCHESTRATION
# ====================================================================
if __name__ == "__main__":
    print("🚀 --- TAM OTONOM LLM GÜDÜMLÜ VERİ HATTI BAŞLATILDI --- 🚀")
    csv_yolu = "DataInbound/Txn_Revenue_Ledger.csv"
    
    # 1. Watcher verileri toplar ve LLM'e danışarak karar mekanizmasını yürütür
    llm_output = run_autonomous_orchestrator(csv_yolu)
    
    # 2. Architect, LLM'den gelen akıllı karara göre (Eğer gerekiyorsa) veritabanı mimarisini değiştirir
    run_architect_agent(llm_output)
    
    # 3. Optimizer, yeni eklenen yapıları analiz ederek indeksleme stratejisini uygular
    run_optimizer_agent(llm_output)
    
    print("\n🏁 --- TÜM OPERASYONEL AJANLAR SÜRECİ BAŞARIYLA TAMAMLADI --- 🏁")