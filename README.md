Agentic Data Engineering Demo

Overview

This project demonstrates a simplified Agentic Data Engineering architecture powered by Large Language Models (LLMs).

The system simulates how autonomous agents can collaborate to analyze incoming data schemas, identify structural changes, propose database modifications, and optimize query performance.

The architecture consists of three main agents:

* Watcher Agent – Monitors incoming data structures and performs schema analysis.
* Architect Agent – Generates database design recommendations based on LLM decisions.
* Optimizer Agent – Suggests indexing and performance optimization strategies.
* Orchestrator – Coordinates communication between all agents.

⸻

Architecture

User Request
      ↓
Python Backend / Orchestrator
      ↓
Watcher Agent
      ↓
LLM Reasoning Layer
      ↓
Architect Agent
      ↓
Optimizer Agent

⸻

Workflow

1. An incoming file schema is received.
2. The Watcher Agent compares the incoming schema with the current database schema.
3. Schema information is sent to the LLM reasoning layer.
4. The LLM returns a structured JSON decision.
5. The Architect Agent generates database modification recommendations if necessary.
6. The Optimizer Agent generates performance optimization recommendations.
7. All actions are logged for auditability.

⸻

Technologies

* Python
* SQL Server
* OpenAI API (or local LLMs)
* pytds
* JSON-based agent communication

⸻

Example Use Case

Incoming file:

ProductID
SalesOrderID
OrderQty
UnitPrice
DiscountReason

Current database schema:

ProductID
SalesOrderID
OrderQty
UnitPrice

LLM Decision:

{
  "status": "ALTER_TABLE",
  "new_column": "DiscountReason",
  "suggested_type": "VARCHAR(255)"
}

Architect Agent Output:

ALTER TABLE dbo.Fact_Revenue_Ledger
ADD DiscountReason VARCHAR(255) NULL;

Optimizer Agent Output:

CREATE NONCLUSTERED INDEX IX_DiscountReason
ON dbo.Fact_Revenue_Ledger(DiscountReason);

⸻

Disclaimer

This repository is a proof-of-concept created for educational and demonstration purposes. Database modification statements are generated as recommendations and should be reviewed before execution in production environments.
