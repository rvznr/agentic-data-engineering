import time
from dataclasses import dataclass
from typing import Dict, List, Any


# ---------------------------------------------------------
# Utility functions
# ---------------------------------------------------------

def print_section(title: str):
    print("\n" + "=" * 80)
    print(title)
    print("=" * 80)


def print_step(text: str, delay: float = 0.4):
    print(text)
    time.sleep(delay)


# ---------------------------------------------------------
# Simulated company environment
# ---------------------------------------------------------

SIMULATED_COMPANY_CONTEXT = {
    "alert": {
        "report_name": "Daily Performance Report",
        "metric_name": "Daily Transaction Count",
        "expected_range": "800 - 1200",
        "actual_value": 650,
        "status": "Below expected range"
    },

    "ssis_status": {
        "package_name": "DailyPerformance_ETL",
        "job_name": "JOB_Daily_Performance_Load",
        "status": "SUCCESS",
        "start_time": "07:00",
        "end_time": "07:42",
        "runtime_minutes": 42,
        "expected_runtime_minutes": 20,
        "failed_step": None
    },

    "channel_breakdown": {
        "Web": {
            "expected_range": "300 - 500",
            "actual_value": 420,
            "status": "NORMAL"
        },
        "Mobile": {
            "expected_range": "400 - 600",
            "actual_value": 120,
            "status": "ANOMALY"
        },
        "Branch": {
            "expected_range": "100 - 250",
            "actual_value": 160,
            "status": "NORMAL"
        }
    },

    "schema_changes": {
        "table": "MobileTransactions",
        "change_detected": True,
        "old_column": "customer_id",
        "new_column": "client_id",
        "risk": "Existing SQL or SSIS mapping may still reference customer_id."
    },

    "recent_deployments": {
        "deployment_detected": True,
        "deployment_time": "Yesterday 18:30",
        "changed_object": "sp_LoadMobileTransactions",
        "description": "Filter and column mapping logic was updated."
    },

    "runtime_performance": {
        "current_runtime_minutes": 42,
        "usual_runtime_minutes": 20,
        "observation": "Runtime is more than twice the usual duration.",
        "possible_reason": "Package may be processing unnecessary historical data."
    }
}


# ---------------------------------------------------------
# Tool definitions
# ---------------------------------------------------------

@dataclass
class ToolResult:
    tool_name: str
    result: Dict[str, Any]


class DiagnosticTools:
    """
    These tools simulate external systems.
    In a real company, these would read from:
    - MSSQL
    - SSISDB
    - SQL Server Agent history
    - Query Store
    - Data quality tables
    - Metadata catalog
    """

    def __init__(self, context: Dict[str, Any]):
        self.context = context

    def check_ssis_status(self) -> ToolResult:
        return ToolResult(
            tool_name="check_ssis_status",
            result=self.context["ssis_status"]
        )

    def check_channel_breakdown(self) -> ToolResult:
        return ToolResult(
            tool_name="check_channel_breakdown",
            result=self.context["channel_breakdown"]
        )

    def check_schema_changes(self) -> ToolResult:
        return ToolResult(
            tool_name="check_schema_changes",
            result=self.context["schema_changes"]
        )

    def check_recent_deployments(self) -> ToolResult:
        return ToolResult(
            tool_name="check_recent_deployments",
            result=self.context["recent_deployments"]
        )

    def check_runtime_performance(self) -> ToolResult:
        return ToolResult(
            tool_name="check_runtime_performance",
            result=self.context["runtime_performance"]
        )


# ---------------------------------------------------------
# Base Agent
# ---------------------------------------------------------

class BaseAgent:
    def __init__(self, name: str):
        self.name = name

    def say(self, message: str):
        print_step(f"[{self.name}] {message}")


# ---------------------------------------------------------
# Watcher Agent
# ---------------------------------------------------------

class WatcherAgent(BaseAgent):
    """
    The Watcher Agent receives an alert and decides which tools to use.
    This is the agentic part:
    it does not only apply a fixed rule; it gathers context from multiple sources.
    """

    def __init__(self, tools: DiagnosticTools):
        super().__init__("WATCHER AGENT")
        self.tools = tools
        self.tool_results: List[ToolResult] = []

    def receive_alert(self, alert: Dict[str, Any]):
        print_section("1. ALERT RECEIVED")
        self.say(f"Alert received from {alert['report_name']}.")
        self.say(f"Metric: {alert['metric_name']}")
        self.say(f"Expected range: {alert['expected_range']}")
        self.say(f"Actual value: {alert['actual_value']}")
        self.say(f"Status: {alert['status']}")

    def plan_diagnosis(self) -> List[str]:
        print_section("2. WATCHER AGENT PLANS THE INVESTIGATION")

        plan = [
            "check_ssis_status",
            "check_channel_breakdown",
            "check_schema_changes",
            "check_recent_deployments",
            "check_runtime_performance"
        ]

        self.say("I need more context before explaining the alarm.")
        self.say("I will use the following diagnostic tools:")

        for tool in plan:
            print_step(f"  - {tool}", delay=0.2)

        return plan

    def use_tools(self, plan: List[str]):
        print_section("3. WATCHER AGENT USES TOOLS")

        for tool_name in plan:
            self.say(f"Calling tool: {tool_name}()")

            if tool_name == "check_ssis_status":
                result = self.tools.check_ssis_status()
            elif tool_name == "check_channel_breakdown":
                result = self.tools.check_channel_breakdown()
            elif tool_name == "check_schema_changes":
                result = self.tools.check_schema_changes()
            elif tool_name == "check_recent_deployments":
                result = self.tools.check_recent_deployments()
            elif tool_name == "check_runtime_performance":
                result = self.tools.check_runtime_performance()
            else:
                continue

            self.tool_results.append(result)
            print_step(f"  Result: {result.result}", delay=0.5)

    def reason_over_results(self) -> Dict[str, Any]:
        print_section("4. WATCHER AGENT REASONS OVER THE RESULTS")

        context = {item.tool_name: item.result for item in self.tool_results}

        ssis_status = context["check_ssis_status"]
        channel_breakdown = context["check_channel_breakdown"]
        schema_changes = context["check_schema_changes"]
        recent_deployments = context["check_recent_deployments"]
        runtime_performance = context["check_runtime_performance"]

        conclusions = []
        suggested_checks = []
        severity = "MEDIUM"

        if ssis_status["status"] == "SUCCESS":
            conclusions.append(
                "The SSIS package completed successfully, so this does not look like a full package failure."
            )
        else:
            conclusions.append(
                "The SSIS package failed, so the first investigation point should be the failed SSIS step."
            )
            severity = "HIGH"

        anomalous_channels = [
            channel
            for channel, data in channel_breakdown.items()
            if data["status"] == "ANOMALY"
        ]

        if anomalous_channels:
            conclusions.append(
                f"The anomaly is concentrated in the following channel(s): {', '.join(anomalous_channels)}."
            )
            suggested_checks.append(
                f"Check source extraction and target load results for {', '.join(anomalous_channels)} channel(s)."
            )
            severity = "HIGH"

        if schema_changes["change_detected"]:
            conclusions.append(
                f"A schema change was detected in {schema_changes['table']}: "
                f"{schema_changes['old_column']} changed to {schema_changes['new_column']}."
            )
            suggested_checks.append(
                "Check whether SQL queries or SSIS mappings still use the old column name."
            )
            severity = "HIGH"

        if recent_deployments["deployment_detected"]:
            conclusions.append(
                f"A recent deployment was detected: {recent_deployments['changed_object']} was changed {recent_deployments['deployment_time']}."
            )
            suggested_checks.append(
                "Review the recent deployment because it may be related to the current anomaly."
            )

        if runtime_performance["current_runtime_minutes"] > runtime_performance["usual_runtime_minutes"]:
            conclusions.append(
                "The package runtime is significantly higher than usual."
            )
            suggested_checks.append(
                "Check whether the package is reprocessing unnecessary historical data."
            )

        self.say("Based on the collected context, my interpretation is:")

        for conclusion in conclusions:
            print_step(f"  - {conclusion}", delay=0.25)

        self.say("Suggested checks:")

        for check in suggested_checks:
            print_step(f"  - {check}", delay=0.25)

        return {
            "severity": severity,
            "conclusions": conclusions,
            "suggested_checks": suggested_checks,
            "anomalous_channels": anomalous_channels,
            "schema_changes": schema_changes,
            "runtime_performance": runtime_performance
        }


# ---------------------------------------------------------
# Architect Agent
# ---------------------------------------------------------

class ArchitectAgent(BaseAgent):
    """
    The Architect Agent suggests changes in the pipeline design or mapping.
    """

    def __init__(self):
        super().__init__("ARCHITECT AGENT")

    def suggest_pipeline_fix(self, watcher_analysis: Dict[str, Any]) -> Dict[str, Any]:
        print_section("5. ARCHITECT AGENT SUGGESTS PIPELINE / MAPPING FIX")

        schema_changes = watcher_analysis["schema_changes"]

        if schema_changes["change_detected"]:
            old_column = schema_changes["old_column"]
            new_column = schema_changes["new_column"]
            table = schema_changes["table"]

            suggestion = {
                "problem": "Possible mapping issue caused by schema drift.",
                "old_mapping": f"{table}.{old_column}",
                "new_mapping": f"{table}.{new_column}",
                "recommended_action": (
                    f"Update SQL logic and SSIS mapping from {old_column} to {new_column}. "
                    "Then validate join results and row counts before production deployment."
                )
            }

            self.say("Schema drift may have affected the pipeline design.")
            self.say(f"Old mapping: {suggestion['old_mapping']}")
            self.say(f"New mapping: {suggestion['new_mapping']}")
            self.say(f"Recommended action: {suggestion['recommended_action']}")

            return suggestion

        suggestion = {
            "problem": "No mapping issue detected.",
            "recommended_action": "No pipeline design change is required."
        }

        self.say("No schema-related mapping issue found.")
        return suggestion


# ---------------------------------------------------------
# Optimizer Agent
# ---------------------------------------------------------

class OptimizerAgent(BaseAgent):
    """
    The Optimizer Agent suggests performance and cost improvements.
    """

    def __init__(self):
        super().__init__("OPTIMIZER AGENT")

    def suggest_optimization(self, watcher_analysis: Dict[str, Any]) -> Dict[str, Any]:
        print_section("6. OPTIMIZER AGENT SUGGESTS PERFORMANCE IMPROVEMENT")

        runtime = watcher_analysis["runtime_performance"]

        recommendations = []

        if runtime["current_runtime_minutes"] > runtime["usual_runtime_minutes"]:
            recommendations.extend([
                "Investigate whether the SSIS package is doing full load instead of incremental load.",
                "Use incremental load based on transaction_date or last_modified_date.",
                "Check indexes on transaction_date, channel, and transaction_id columns.",
                "Avoid reprocessing historical data if only daily data is required."
            ])

            self.say("Runtime is higher than usual.")
            self.say(f"Current runtime: {runtime['current_runtime_minutes']} minutes")
            self.say(f"Usual runtime: {runtime['usual_runtime_minutes']} minutes")
            self.say("Recommended improvements:")

            for rec in recommendations:
                print_step(f"  - {rec}", delay=0.25)

        else:
            recommendations.append("Runtime is normal. No major optimization is required.")
            self.say("Runtime is within the expected range.")

        return {
            "runtime_issue": runtime["current_runtime_minutes"] > runtime["usual_runtime_minutes"],
            "recommendations": recommendations
        }


# ---------------------------------------------------------
# Human Review
# ---------------------------------------------------------

class HumanReview:
    """
    This simulates human-in-the-loop.
    The agents analyze and suggest, but the human approves or rejects.
    """

    def review(
        self,
        watcher_analysis: Dict[str, Any],
        architect_suggestion: Dict[str, Any],
        optimizer_suggestion: Dict[str, Any]
    ) -> Dict[str, Any]:

        print_section("7. HUMAN-IN-THE-LOOP REVIEW")

        print_step("The agent suggestions are not applied directly to production.")
        print_step("A data engineer reviews the analysis, tests the fix, and approves the action.")

        print_step("\nReview summary:")

        print_step("\nWatcher Agent conclusion:")
        for conclusion in watcher_analysis["conclusions"]:
            print_step(f"  - {conclusion}", delay=0.2)

        print_step("\nArchitect Agent recommendation:")
        print_step(f"  - {architect_suggestion['recommended_action']}")

        print_step("\nOptimizer Agent recommendation:")
        for rec in optimizer_suggestion["recommendations"]:
            print_step(f"  - {rec}", delay=0.2)

        decision = {
            "approved_for_testing": True,
            "approved_for_production": False,
            "decision": (
                "Proceed with investigation and testing in a non-production environment. "
                "Production deployment requires validation."
            )
        }

        print_step("\nDecision:")
        print_step(f"  - Approved for testing: {decision['approved_for_testing']}")
        print_step(f"  - Approved for production: {decision['approved_for_production']}")
        print_step(f"  - Note: {decision['decision']}")

        return decision


# ---------------------------------------------------------
# Agent Orchestrator
# ---------------------------------------------------------

class AgentOrchestrator:
    """
    The orchestrator coordinates the agents.
    This is where the workflow becomes agentic:
    one alert is received, then multiple agents collaborate.
    """

    def __init__(self, context: Dict[str, Any]):
        self.context = context
        self.tools = DiagnosticTools(context)
        self.watcher = WatcherAgent(self.tools)
        self.architect = ArchitectAgent()
        self.optimizer = OptimizerAgent()
        self.human_review = HumanReview()

    def run(self):
        print_section("AGENTIC DATA ENGINEERING DEMO")
        print_step("Scenario: Daily Performance Report in an MSSQL + SQL + SSIS environment")
        print_step("This is a Python-only simulation. No real database connection is used.")
        print_step("The goal is to show how an agentic layer can work on top of an existing alarm system.")

        alert = self.context["alert"]

        self.watcher.receive_alert(alert)

        diagnosis_plan = self.watcher.plan_diagnosis()

        self.watcher.use_tools(diagnosis_plan)

        watcher_analysis = self.watcher.reason_over_results()

        architect_suggestion = self.architect.suggest_pipeline_fix(watcher_analysis)

        optimizer_suggestion = self.optimizer.suggest_optimization(watcher_analysis)

        decision = self.human_review.review(
            watcher_analysis=watcher_analysis,
            architect_suggestion=architect_suggestion,
            optimizer_suggestion=optimizer_suggestion
        )

        print_section("8. FINAL SUMMARY")

        print_step("Existing system produced the initial alarm.")
        print_step("Watcher Agent gathered context from simulated SSIS logs, channel metrics, schema changes, and runtime data.")
        print_step("Architect Agent suggested a mapping fix for the schema drift.")
        print_step("Optimizer Agent suggested incremental loading and performance improvements.")
        print_step("Human review kept the process controlled and safe.")

        print_step("\nKey message:")
        print_step("Agentic data engineering does not replace MSSQL, SQL, or SSIS.")
        print_step("It adds an intelligent layer that investigates, explains, suggests, and supports data engineers.")

        return {
            "watcher_analysis": watcher_analysis,
            "architect_suggestion": architect_suggestion,
            "optimizer_suggestion": optimizer_suggestion,
            "human_decision": decision
        }


# ---------------------------------------------------------
# Main
# ---------------------------------------------------------

if __name__ == "__main__":
    orchestrator = AgentOrchestrator(SIMULATED_COMPANY_CONTEXT)
    orchestrator.run()