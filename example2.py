import statistics
import random
import time
from datetime import datetime


def slow_print(text, delay=0.5):
    print(text)
    time.sleep(delay)


def section(title):
    print("\n" + "=" * 80)
    print(title)
    print("=" * 80)


# ---------------------------------------------------------
# 1. Simulated existing system: Daily Performance Report
# ---------------------------------------------------------

def generate_historical_performance(days=89):
    """
    This simulates the last 89 days of daily performance values.
    In a real company, these values would come from MSSQL reports or tables.
    """
    random.seed(42)
    historical_values = []

    for _ in range(days):
        # Normal daily performance around 1000 with some natural variation
        value = random.randint(900, 1100)
        historical_values.append(value)

    return historical_values


def run_existing_control_step(historical_values, today_value):
    """
    This simulates the current control step inside a SQL/SSIS job.
    It calculates the average and standard deviation, then creates lower/upper limits.
    """

    avg = statistics.mean(historical_values)
    std_dev = statistics.stdev(historical_values)

    lower_bound = avg - (2 * std_dev)
    upper_bound = avg + (2 * std_dev)

    alarm = today_value < lower_bound or today_value > upper_bound

    return {
        "report_name": "Daily Performance Report",
        "metric_name": "Daily Transaction Count",
        "historical_days": len(historical_values),
        "average": round(avg, 2),
        "std_dev": round(std_dev, 2),
        "lower_bound": round(lower_bound, 2),
        "upper_bound": round(upper_bound, 2),
        "today_value": today_value,
        "alarm": alarm,
        "alarm_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }


# ---------------------------------------------------------
# 2. Simulated MSSQL / SSIS environment
# ---------------------------------------------------------

def simulate_ssis_logs():
    """
    This simulates SSIS package execution logs.
    In a real system, these would come from SSISDB or SQL Server Agent job history.
    """
    return {
        "package_name": "DailyPerformance_ETL",
        "job_name": "JOB_Daily_Performance_Load",
        "status": "SUCCESS",
        "start_time": "07:00",
        "end_time": "07:42",
        "runtime_minutes": 42,
        "expected_runtime_minutes": 20,
        "failed_step": None,
        "last_successful_step": "Load_Mobile_Transactions"
    }


def simulate_channel_breakdown():
    """
    This simulates channel-based performance values.
    This helps the Watcher Agent understand whether the issue is general or channel-specific.
    """
    return {
        "Web": {
            "expected_range": (300, 500),
            "actual": 420,
            "status": "NORMAL"
        },
        "Mobile": {
            "expected_range": (400, 600),
            "actual": 120,
            "status": "ANOMALY"
        },
        "Branch": {
            "expected_range": (100, 250),
            "actual": 160,
            "status": "NORMAL"
        }
    }


def simulate_schema_status():
    """
    This simulates whether a schema change happened in the source system.
    """
    return {
        "table": "MobileTransactions",
        "expected_columns": ["transaction_id", "customer_id", "transaction_date", "amount", "status"],
        "current_columns": ["transaction_id", "client_id", "transaction_date", "amount", "status"],
        "schema_drift_detected": True,
        "changed_column": {
            "old": "customer_id",
            "new": "client_id"
        }
    }


# ---------------------------------------------------------
# 3. Watcher Agent
# ---------------------------------------------------------

def watcher_agent(control_result, ssis_logs, channel_breakdown, schema_status):
    """
    Watcher Agent interprets the alarm.
    It does not only say 'there is an alarm'.
    It explains possible reasons and suggested checks.
    """

    section("[WATCHER AGENT] Monitoring and Alarm Interpretation")

    if not control_result["alarm"]:
        slow_print("No alarm detected. Daily performance is within the expected range.")
        return {
            "severity": "NORMAL",
            "summary": "No abnormal situation detected.",
            "possible_causes": [],
            "suggested_checks": []
        }

    slow_print("Alarm detected in Daily Performance Report.")
    slow_print(f"Metric: {control_result['metric_name']}")
    slow_print(f"Expected range: {control_result['lower_bound']} - {control_result['upper_bound']}")
    slow_print(f"Today's value: {control_result['today_value']}")

    anomalous_channels = [
        channel for channel, data in channel_breakdown.items()
        if data["status"] == "ANOMALY"
    ]

    possible_causes = []
    suggested_checks = []

    if anomalous_channels:
        possible_causes.append(
            f"The decrease is concentrated in the following channel(s): {', '.join(anomalous_channels)}."
        )
        suggested_checks.append(
            f"Check source data and extraction step for {', '.join(anomalous_channels)} channel(s)."
        )

    if ssis_logs["status"] == "SUCCESS":
        possible_causes.append(
            "The SSIS package completed successfully, so the issue may be related to incomplete source data rather than package failure."
        )
    else:
        possible_causes.append(
            "The SSIS package failed. The issue may be caused by a failed ETL step."
        )
        suggested_checks.append("Check failed SSIS step and error logs.")

    if schema_status["schema_drift_detected"]:
        possible_causes.append(
            f"Schema drift detected in {schema_status['table']}: "
            f"{schema_status['changed_column']['old']} changed to {schema_status['changed_column']['new']}."
        )
        suggested_checks.append(
            "Check whether SQL queries or SSIS mappings still reference the old column name."
        )

    if ssis_logs["runtime_minutes"] > ssis_logs["expected_runtime_minutes"]:
        possible_causes.append(
            "SSIS package runtime is longer than expected."
        )
        suggested_checks.append(
            "Check whether the package is processing unnecessary historical data."
        )

    slow_print("\nWatcher Agent Analysis:")
    for cause in possible_causes:
        slow_print(f"- {cause}", delay=0.2)

    slow_print("\nSuggested Checks:")
    for check in suggested_checks:
        slow_print(f"- {check}", delay=0.2)

    return {
        "severity": "HIGH",
        "summary": "Daily performance value is outside expected range.",
        "possible_causes": possible_causes,
        "suggested_checks": suggested_checks,
        "affected_channels": anomalous_channels
    }


# ---------------------------------------------------------
# 4. Architect Agent
# ---------------------------------------------------------

def architect_agent(schema_status):
    """
    Architect Agent suggests how the pipeline or mapping should be updated.
    """

    section("[ARCHITECT AGENT] Pipeline and Mapping Suggestion")

    if schema_status["schema_drift_detected"]:
        old_col = schema_status["changed_column"]["old"]
        new_col = schema_status["changed_column"]["new"]
        table = schema_status["table"]

        suggestion = {
            "issue": "Schema drift detected",
            "old_mapping": f"{table}.{old_col}",
            "new_mapping": f"{table}.{new_col}",
            "recommended_action": (
                f"Update SQL queries and SSIS mappings that use {old_col}. "
                f"Replace them with {new_col}, then validate join results."
            )
        }

        slow_print("Architect Agent detected a possible mapping issue.")
        slow_print(f"Old column: {suggestion['old_mapping']}")
        slow_print(f"New column: {suggestion['new_mapping']}")
        slow_print("\nRecommended action:")
        slow_print(suggestion["recommended_action"])

        return suggestion

    slow_print("No schema-related pipeline design issue detected.")
    return {
        "issue": "No schema drift",
        "recommended_action": "No mapping change required."
    }


# ---------------------------------------------------------
# 5. Optimizer Agent
# ---------------------------------------------------------

def optimizer_agent(ssis_logs):
    """
    Optimizer Agent suggests performance and cost improvements.
    """

    section("[OPTIMIZER AGENT] Performance and Runtime Optimization")

    suggestions = []

    if ssis_logs["runtime_minutes"] > ssis_logs["expected_runtime_minutes"]:
        suggestions.append(
            "The SSIS package runtime is higher than expected."
        )
        suggestions.append(
            "Consider using incremental load instead of full load."
        )
        suggestions.append(
            "Check whether indexes are available on transaction_date and channel columns."
        )
        suggestions.append(
            "Review whether old historical data is being reprocessed unnecessarily."
        )
    else:
        suggestions.append(
            "Runtime is within expected range. No major optimization required."
        )

    slow_print(f"Package name: {ssis_logs['package_name']}")
    slow_print(f"Current runtime: {ssis_logs['runtime_minutes']} minutes")
    slow_print(f"Expected runtime: {ssis_logs['expected_runtime_minutes']} minutes")

    slow_print("\nOptimizer Agent Recommendations:")
    for suggestion in suggestions:
        slow_print(f"- {suggestion}", delay=0.2)

    return {
        "runtime_issue": ssis_logs["runtime_minutes"] > ssis_logs["expected_runtime_minutes"],
        "recommendations": suggestions
    }


# ---------------------------------------------------------
# 6. Human-in-the-loop
# ---------------------------------------------------------

def human_review(watcher_output, architect_output, optimizer_output):
    """
    Human review simulates the approval step.
    In a real company, this could be a data engineer reviewing a ticket,
    pull request, dashboard alert, or Teams notification.
    """

    section("[HUMAN-IN-THE-LOOP] Review and Approval")

    slow_print("Agent suggestions are not applied directly to production.")
    slow_print("A data engineer reviews the findings before making changes.")

    slow_print("\nReview Summary:")

    slow_print("\n1. Watcher Agent:")
    slow_print(watcher_output["summary"])

    slow_print("\n2. Architect Agent:")
    slow_print(architect_output["recommended_action"])

    slow_print("\n3. Optimizer Agent:")
    for rec in optimizer_output["recommendations"]:
        slow_print(f"- {rec}", delay=0.2)

    slow_print("\nFinal decision:")
    slow_print("Data engineer approves investigation and testing in a non-production environment.")
    slow_print("Production change will be applied only after validation.")

    return {
        "approved_for_testing": True,
        "approved_for_production": False,
        "decision": "Proceed with testing, not direct production deployment."
    }


# ---------------------------------------------------------
# 7. Full simulation
# ---------------------------------------------------------

def main():
    section("AGENTIC DATA ENGINEERING SIMULATION")
    slow_print("Scenario: Daily Performance Report with MSSQL + SQL + SSIS style pipeline")
    slow_print("Note: This is a Python-only simulation. No real SQL connection is used.")

    # Step 1: Simulate historical data and today's abnormal value
    historical_values = generate_historical_performance(days=89)
    today_value = 650

    # Step 2: Existing control step calculates thresholds and alarm
    section("[EXISTING SYSTEM] Control Step")
    control_result = run_existing_control_step(historical_values, today_value)

    slow_print(f"Report: {control_result['report_name']}")
    slow_print(f"Metric: {control_result['metric_name']}")
    slow_print(f"Historical days: {control_result['historical_days']}")
    slow_print(f"Average: {control_result['average']}")
    slow_print(f"Standard deviation: {control_result['std_dev']}")
    slow_print(f"Lower bound: {control_result['lower_bound']}")
    slow_print(f"Upper bound: {control_result['upper_bound']}")
    slow_print(f"Today's value: {control_result['today_value']}")

    if control_result["alarm"]:
        slow_print("\nResult: Alarm generated because today's value is outside the expected range.")
    else:
        slow_print("\nResult: No alarm. Today's value is within the expected range.")

    # Step 3: Simulate SSIS logs, channel values, and schema status
    ssis_logs = simulate_ssis_logs()
    channel_breakdown = simulate_channel_breakdown()
    schema_status = simulate_schema_status()

    # Step 4: Watcher Agent interprets the alarm
    watcher_output = watcher_agent(
        control_result=control_result,
        ssis_logs=ssis_logs,
        channel_breakdown=channel_breakdown,
        schema_status=schema_status
    )

    # Step 5: Architect Agent suggests mapping/pipeline adjustment
    architect_output = architect_agent(schema_status=schema_status)

    # Step 6: Optimizer Agent suggests performance improvements
    optimizer_output = optimizer_agent(ssis_logs=ssis_logs)

    # Step 7: Human review
    decision = human_review(
        watcher_output=watcher_output,
        architect_output=architect_output,
        optimizer_output=optimizer_output
    )

    # Step 8: Final conclusion
    section("FINAL SUMMARY")
    slow_print("Existing system detected the anomaly using historical average and standard deviation.")
    slow_print("Watcher Agent explained the alarm and suggested what to check.")
    slow_print("Architect Agent suggested how to handle the schema/mapping change.")
    slow_print("Optimizer Agent suggested runtime and performance improvements.")
    slow_print("Human review kept the process safe before production changes.")

    slow_print("\nKey message:")
    slow_print("Agentic data engineering does not replace MSSQL, SQL, or SSIS.")
    slow_print("It adds an intelligent layer that observes, analyzes, suggests, and supports data engineers.")


if __name__ == "__main__":
    main()