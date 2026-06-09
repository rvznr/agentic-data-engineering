# LLM.py
# Agentic Data Engineering Demo
# Amaç: Gelen rapor/veri ihtiyacını Python backend üzerinden agentlara yönlendirmek

import json
from datetime import datetime


# ============================================================
# 1. MOCK DATABASE / METADATA
# ============================================================

# Normalde bu bilgiler SQL Server'dan sys.columns gibi metadata tablolarından çekilir.
db_current_schema = [
    "ProductID",
    "SalesOrderID",
    "OrderQty",
    "UnitPrice",
    "OverheadExpenses"
]


# ============================================================
# 2. AUDIT LOG TOOL
# ============================================================

def log_agent_action(agent_name, action_type, description, generated_sql=None):
    """
    Her agent aksiyonunu loglamak için kullanılır.
    Gerçek sistemde bu kayıt SQL Server'daki AuditLog tablosuna yazılır.
    """

    log_record = {
        "time": str(datetime.now()),
        "agent": agent_name,
        "action": action_type,
        "description": description,
        "generated_sql": generated_sql
    }

    print("\n[AUDIT LOG]")
    print(json.dumps(log_record, indent=2, ensure_ascii=False))


# ============================================================
# 3. WATCHER AGENT
# ============================================================

def watcher_agent(incoming_file_schema):
    """
    Watcher Agent:
    - Gelen dosyanın şemasını kontrol eder.
    - Mevcut veritabanı şemasıyla karşılaştırır.
    - Karar vermesi için LLM'e gönderilecek bilgiyi hazırlar.
    """

    print("\n[Watcher Agent] Gelen dosya şeması inceleniyor...")
    print("Mevcut DB Şeması:", db_current_schema)
    print("Gelen Dosya Şeması:", incoming_file_schema)

    llm_decision = llm_reasoning_hub(db_current_schema, incoming_file_schema)

    log_agent_action(
        agent_name="Watcher Agent",
        action_type="SCHEMA_ANALYSIS",
        description=llm_decision["reason"]
    )

    return llm_decision


# ============================================================
# 4. LLM REASONING HUB
# ============================================================

def llm_reasoning_hub(current_schema, incoming_schema):
    """
    Bu bölüm LLM karar merkezini temsil eder.

    Gerçek sistemde burada OpenAI, Azure OpenAI veya yerel Llama API çağrısı yapılır.
    Demo için LLM cevabı simüle edilmiştir.
    """

    print("\n[LLM Reasoning Hub] Şemalar semantik analiz için LLM'e gönderiliyor...")

    # LLM'e gidecek örnek prompt mantığı:
    prompt = f"""
    Mevcut veritabanı sütunları: {current_schema}
    Yeni gelen dosya sütunları: {incoming_schema}

    Görev:
    Gelen dosyada yeni, eksik veya isim benzerliği olan sütunları analiz et.
    Cevabı JSON formatında dön.
    """

    print("\n[LLM Prompt Örneği]")
    print(prompt)

    # Demo senaryosu:
    # over_head_exp aslında OverheadExpenses ile aynı anlamda.
    if "over_head_exp" in incoming_schema:
        return {
            "status": "ISIM_BENZERLIGI",
            "new_column": None,
            "suggested_type": None,
            "reason": "Gelen 'over_head_exp' sütunu mevcut 'OverheadExpenses' sütununun kısaltılmış halidir. Yeni kolon eklemeye gerek yoktur."
        }

    # Mevcut şemada olmayan sütunları bulur.
    unknown_columns = list(set(incoming_schema) - set(current_schema))

    if len(unknown_columns) > 0:
        detected_column = unknown_columns[0]

        return {
            "status": "ALTER_TABLE",
            "new_column": detected_column,
            "suggested_type": "VARCHAR(255)",
            "reason": f"'{detected_column}' mevcut veritabanı şemasında bulunmuyor. Yeni bir raporlama alanı olarak tabloya eklenmelidir."
        }

    return {
        "status": "READY",
        "new_column": None,
        "suggested_type": None,
        "reason": "Gelen dosya şeması mevcut veritabanı şemasıyla uyumludur."
    }


# ============================================================
# 5. ARCHITECT AGENT
# ============================================================

def architect_agent(llm_decision):
    """
    Architect Agent:
    - LLM kararını input olarak alır.
    - Eğer yeni kolon gerekiyorsa SQL tasarımını üretir.
    - Gerçek sistemde ALTER TABLE işlemi burada çalıştırılabilir.
    """

    print("\n[Architect Agent] LLM kararı değerlendiriliyor...")

    if llm_decision["status"] != "ALTER_TABLE":
        print("[Architect Agent] Şema değişikliği gerekmiyor. Bu adım atlandı.")
        return None

    new_column = llm_decision["new_column"]
    column_type = llm_decision["suggested_type"]

    generated_sql = f"""
    ALTER TABLE dbo.Fact_Revenue_Ledger
    ADD {new_column} {column_type} NULL;
    """

    print("[Architect Agent] Yeni tablo değişikliği önerildi:")
    print(generated_sql)

    log_agent_action(
        agent_name="Architect Agent",
        action_type="ALTER_TABLE_PROPOSAL",
        description=f"{new_column} kolonu için tablo genişletme SQL'i üretildi.",
        generated_sql=generated_sql
    )

    return generated_sql


# ============================================================
# 6. OPTIMIZER AGENT
# ============================================================

def optimizer_agent(llm_decision):
    """
    Optimizer Agent:
    - Yeni kolon eklendiyse performans etkisini değerlendirir.
    - Gerekirse indeks önerisi üretir.
    """

    print("\n[Optimizer Agent] Performans ihtiyacı değerlendiriliyor...")

    if llm_decision["status"] != "ALTER_TABLE":
        print("[Optimizer Agent] Yeni kolon eklenmediği için indeks önerisine gerek yok.")
        return None

    new_column = llm_decision["new_column"]

    index_sql = f"""
    CREATE NONCLUSTERED INDEX IX_{new_column}
    ON dbo.Fact_Revenue_Ledger({new_column});
    """

    print("[Optimizer Agent] Performans için indeks önerildi:")
    print(index_sql)

    log_agent_action(
        agent_name="Optimizer Agent",
        action_type="INDEX_PROPOSAL",
        description=f"{new_column} kolonu için indeks önerisi üretildi.",
        generated_sql=index_sql
    )

    return index_sql


# ============================================================
# 7. PYTHON BACKEND / ORCHESTRATOR
# ============================================================

def orchestrator(user_request, incoming_file_schema):
    """
    Orchestrator:
    - Kullanıcı isteğini alır.
    - Hangi agentların çalışacağını belirler.
    - Agentlar arası iletişimi Python backend üzerinden sağlar.
    """

    print("\n===================================================")
    print("AGENTIC DATA ENGINEERING PIPELINE STARTED")
    print("===================================================")

    print("\n[User Request]")
    print(user_request)

    # 1. Watcher Agent çalışır.
    llm_decision = watcher_agent(incoming_file_schema)

    print("\n[LLM Decision]")
    print(json.dumps(llm_decision, indent=2, ensure_ascii=False))

    # 2. Architect Agent, Watcher/LLM çıktısını input olarak alır.
    architecture_sql = architect_agent(llm_decision)

    # 3. Optimizer Agent da aynı LLM kararına göre çalışır.
    optimization_sql = optimizer_agent(llm_decision)

    print("\n===================================================")
    print("PIPELINE COMPLETED")
    print("===================================================")

    return {
        "llm_decision": llm_decision,
        "architecture_sql": architecture_sql,
        "optimization_sql": optimization_sql
    }


# ============================================================
# 8. MAIN DEMO
# ============================================================

if __name__ == "__main__":

    user_request = """
    Yeni gelen revenue ledger dosyasını kontrol et.
    Raporlama için gerekiyorsa tablo yapısını güncelle
    ve performans risklerini değerlendir.
    """

    incoming_file_schema = [
        "ProductID",
        "SalesOrderID",
        "OrderQty",
        "UnitPrice",
        "DiscountReason"
    ]

    result = orchestrator(user_request, incoming_file_schema)