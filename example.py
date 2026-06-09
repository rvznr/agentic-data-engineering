import time


def print_step(title, content):
    print("\n" + "=" * 60)
    print(title)
    print("=" * 60)
    print(content)
    time.sleep(1)


def architect_agent_initial_design():
    content = """
Business Goal:
Create a daily sales reporting pipeline.

Architect Agent Output:
- Source tables detected: customers, orders, payments
- Target table suggested: daily_sales_report
- Join logic:
  1. orders.customer_id = customers.customer_id
  2. payments.order_id = orders.order_id
- Load strategy: Incremental load by order_date
- Data quality checks:
  1. order_id should not be null
  2. customer_id should exist in customers table
  3. payment_amount should not be negative
"""
    print_step("[Architect Agent] Pipeline Design", content)


def watcher_agent_volume_check(expected_count, today_count):
    difference_ratio = (expected_count - today_count) / expected_count

    if difference_ratio >= 0.5:
        status = f"""
Expected daily order count: {expected_count}
Today's order count: {today_count}

Alert:
Abnormal data volume detected.

Reason:
Today's order count is {difference_ratio:.0%} lower than expected.

Possible causes:
- Incomplete data load
- Source system delay
- Failed extraction process
"""
    else:
        status = f"""
Expected daily order count: {expected_count}
Today's order count: {today_count}

Status:
Data volume looks normal.
"""

    print_step("[Watcher Agent] Data Volume Monitoring", status)


def watcher_agent_schema_check(expected_columns, current_columns):
    missing_columns = [col for col in expected_columns if col not in current_columns]
    new_columns = [col for col in current_columns if col not in expected_columns]

    if missing_columns or new_columns:
        status = f"""
Schema drift detected.

Missing expected columns:
{missing_columns}

New or changed columns:
{new_columns}

Risk:
The existing pipeline may fail because the expected column name no longer exists.
"""
    else:
        status = """
No schema drift detected.
The table structure matches the expected schema.
"""

    print_step("[Watcher Agent] Schema Drift Detection", status)


def architect_agent_mapping_fix():
    content = """
Architect Agent Suggestion:

Old mapping:
orders.customer_id = customers.customer_id

Detected change:
orders.customer_id was changed to orders.client_id

New suggested mapping:
orders.client_id = customers.customer_id

Suggested action:
Update the transformation logic and validate join results before production deployment.
"""
    print_step("[Architect Agent] Updated Mapping Suggestion", content)


def optimizer_agent():
    content = """
Optimizer Agent Analysis:

Issue detected:
The pipeline scans the full orders table every day.

Current approach:
Full refresh

Recommended approach:
Incremental load based on order_date

Expected benefit:
- Lower runtime
- Reduced compute cost
- Less unnecessary data processing
- More reliable daily pipeline execution
"""
    print_step("[Optimizer Agent] Performance and Cost Optimization", content)


def human_review():
    content = """
Human-in-the-Loop Review:

The agent suggestions are not applied directly to production.

Process:
1. Data engineer reviews the alert and suggestions.
2. The updated SQL logic is tested.
3. Data quality checks are validated.
4. The change is approved.
5. The improved pipeline is deployed.

Final message:
Agentic data engineering supports data engineers, but critical actions still require human approval.
"""
    print_step("[Human Review] Approval Process", content)


def main():
    print("\nAGENTIC DATA ENGINEERING DEMO")
    print("Scenario: Daily Sales Reporting Pipeline")

    architect_agent_initial_design()

    expected_daily_orders = 10000
    today_orders = 2000
    watcher_agent_volume_check(expected_daily_orders, today_orders)

    expected_schema = ["order_id", "customer_id", "order_date", "payment_amount"]
    current_schema = ["order_id", "client_id", "order_date", "payment_amount"]
    watcher_agent_schema_check(expected_schema, current_schema)

    architect_agent_mapping_fix()

    optimizer_agent()

    human_review()


if __name__ == "__main__":
    main()