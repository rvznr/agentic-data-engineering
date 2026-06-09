# LLM.py

import os
import json
import pytds
from datetime import datetime
from openai import OpenAI


client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])


def get_db_connection():
    return pytds.connect(
        server="localhost",
        port=1433,
        user="sa",
        password=os.environ["DB_PASSWORD"],
        database="AdventureWorks2019",
        autocommit=True
    )


def get_table_schema(table_name):
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT COLUMN_NAME, DATA_TYPE
        FROM INFORMATION_SCHEMA.COLUMNS
        WHERE TABLE_NAME = %s
        ORDER BY ORDINAL_POSITION
    """, (table_name,))

    schema = cursor.fetchall()
    conn.close()

    return [{"column": row[0], "type": row[1]} for row in schema]


def log_agent_action(agent_name, action_type, description, generated_sql=None):
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        IF OBJECT_ID('dbo.AgentAuditLog', 'U') IS NULL
        CREATE TABLE dbo.AgentAuditLog (
            LogID INT IDENTITY(1,1) PRIMARY KEY,
            LogTime DATETIME,
            AgentName VARCHAR(100),
            ActionType VARCHAR(100),
            Description VARCHAR(MAX),
            GeneratedSQL VARCHAR(MAX)
        )
    """)

    cursor.execute("""
        INSERT INTO dbo.AgentAuditLog
        (LogTime, AgentName, ActionType, Description, GeneratedSQL)
        VALUES (%s, %s, %s, %s, %s)
    """, (
        datetime.now(),
        agent_name,
        action_type,
        description,
        generated_sql
    ))

    conn.close()


def call_llm_for_schema_analysis(current_schema, incoming_schema):
    system_prompt = """
    You are a senior data engineering agent.
    Your task is to analyze schema differences safely.
    Return only valid JSON.
    """

    user_prompt = f"""
    Current SQL Server table schema:
    {json.dumps(current_schema, indent=2)}

    Incoming file schema:
    {json.dumps(incoming_schema, indent=2)}

    Decide whether the table needs a schema change.

    Return JSON in this format:
    {{
      "status": "READY" or "ALTER_TABLE" or "NAME_SIMILARITY",
      "new_column": null or "column_name",
      "suggested_type": null or "VARCHAR(255)" or "INT" or "DECIMAL(18,2)" or "DATETIME",
      "reason": "short explanation"
    }}
    """

    response = client.chat.completions.create(
        model="gpt-4.1-mini",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        response_format={"type": "json_object"}
    )

    return json.loads(response.choices[0].message.content)


def watcher_agent(table_name, incoming_schema):
    print("\n[Watcher Agent] Metadata okunuyor...")

    current_schema = get_table_schema(table_name)

    print("[Watcher Agent] LLM schema analysis başlatılıyor...")

    llm_decision = call_llm_for_schema_analysis(
        current_schema=current_schema,
        incoming_schema=incoming_schema
    )

    log_agent_action(
        agent_name="Watcher Agent",
        action_type="SCHEMA_ANALYSIS",
        description=llm_decision["reason"]
    )

    return llm_decision


def architect_agent(table_name, llm_decision, auto_execute=False):
    print("\n[Architect Agent] LLM kararı değerlendiriliyor...")

    if llm_decision["status"] != "ALTER_TABLE":
        print("[Architect Agent] Şema değişikliği gerekmiyor.")
        return None

    new_column = llm_decision["new_column"]
    column_type = llm_decision["suggested_type"]

    sql = f"""
    ALTER TABLE dbo.{table_name}
    ADD [{new_column}] {column_type} NULL;
    """

    print("[Architect Agent] Üretilen SQL:")
    print(sql)

    log_agent_action(
        agent_name="Architect Agent",
        action_type="ALTER_TABLE_PROPOSAL",
        description=f"{new_column} kolonu için ALTER TABLE üretildi.",
        generated_sql=sql
    )

    if auto_execute:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(sql)
        conn.close()

        log_agent_action(
            agent_name="Architect Agent",
            action_type="ALTER_TABLE_EXECUTED",
            description=f"{new_column} kolonu tabloya eklendi.",
            generated_sql=sql
        )

    return sql


def optimizer_agent(table_name, llm_decision, auto_execute=False):
    print("\n[Optimizer Agent] Performans kontrolü yapılıyor...")

    if llm_decision["status"] != "ALTER_TABLE":
        print("[Optimizer Agent] Yeni kolon yok. İndeks önerisi yok.")
        return None

    new_column = llm_decision["new_column"]

    sql = f"""
    CREATE NONCLUSTERED INDEX IX_{table_name}_{new_column}
    ON dbo.{table_name}([{new_column}]);
    """

    print("[Optimizer Agent] Önerilen indeks SQL:")
    print(sql)

    log_agent_action(
        agent_name="Optimizer Agent",
        action_type="INDEX_PROPOSAL",
        description=f"{new_column} kolonu için indeks önerildi.",
        generated_sql=sql
    )

    if auto_execute:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(sql)
        conn.close()

        log_agent_action(
            agent_name="Optimizer Agent",
            action_type="INDEX_EXECUTED",
            description=f"{new_column} için indeks oluşturuldu.",
            generated_sql=sql
        )

    return sql


def orchestrator(user_request, table_name, incoming_schema):
    print("\n=== PYTHON BACKEND ORCHESTRATOR STARTED ===")
    print("\n[User Request]")
    print(user_request)

    llm_decision = watcher_agent(table_name, incoming_schema)

    print("\n[LLM Decision]")
    print(json.dumps(llm_decision, indent=2, ensure_ascii=False))

    architecture_sql = architect_agent(
        table_name=table_name,
        llm_decision=llm_decision,
        auto_execute=False
    )

    optimization_sql = optimizer_agent(
        table_name=table_name,
        llm_decision=llm_decision,
        auto_execute=False
    )

    print("\n=== ORCHESTRATION COMPLETED ===")

    return {
        "llm_decision": llm_decision,
        "architecture_sql": architecture_sql,
        "optimization_sql": optimization_sql
    }


if __name__ == "__main__":

    user_request = """
    Yeni gelen revenue ledger dosyasını kontrol et.
    Raporlama için gerekiyorsa tablo yapısını güncelle
    ve performans risklerini değerlendir.
    """

    incoming_schema = [
        "ProductID",
        "SalesOrderID",
        "OrderQty",
        "UnitPrice",
        "DiscountReason"
    ]

    orchestrator(
        user_request=user_request,
        table_name="Fact_Revenue_Ledger",
        incoming_schema=incoming_schema
    )