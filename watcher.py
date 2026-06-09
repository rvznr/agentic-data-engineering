from dataclasses import dataclass
from typing import Dict, List, Any


# --------------------------------------------------
# Simulated data sources
# Bunlar gerçek sistemde MSSQL tabloları, SSIS logları,
# FTP audit tabloları veya job history olabilir.
# --------------------------------------------------


##control adımından geçemeyen veriler otomatik buraya gelir.
ALARM = {
    "report_name": "Dijital Kanallar İşlem Özeti Raporu",
    "channel": "Android",
    "transaction_type": "Money Transfer",
    "expected_lower": 40000,
    "expected_upper": 60000,
    "actual_value": 28000,
    "status": "OPEN"
}


CHANNEL_METRICS = [
    {
        "channel": "Web",
        "transaction_type": "Money Transfer",
        "expected_lower": 30000,
        "expected_upper": 45000,
        "actual_value": 38500
    },
    {
        "channel": "Android",
        "transaction_type": "Money Transfer",
        "expected_lower": 40000,
        "expected_upper": 60000,
        "actual_value": 28000
    },
    {
        "channel": "iPhone",
        "transaction_type": "Money Transfer",
        "expected_lower": 35000,
        "expected_upper": 55000,
        "actual_value": 42000
    },
    {
        "channel": "Android",
        "transaction_type": "Login",
        "expected_lower": 80000,
        "expected_upper": 120000,
        "actual_value": 95000
    },
    {
        "channel": "Android",
        "transaction_type": "Bill Payment",
        "expected_lower": 20000,
        "expected_upper": 35000,
        "actual_value": 27000
    }
]


FTP_AUDIT = {
    "file_name": "android_transaction_summary_20260522.csv",
    "file_status": "RECEIVED",
    "expected_row_count": 50000,
    "actual_row_count": 28000,
    "file_size_status": "LOWER_THAN_EXPECTED"
}


SSIS_LOG = {
    "package_name": "PKG_Load_Digital_Channel_Transactions",
    "job_name": "JOB_Digital_Channel_Transaction_Load",
    "status": "SUCCESS",
    "runtime_minutes": 32,
    "expected_runtime_minutes": 25
}


CHANGE_LOG = {
    "recent_change_detected": True,
    "changed_object": "sp_LoadAndroidMoneyTransfer",
    "change_date": "2026-05-21",
    "description": "Android Money Transfer mapping logic was updated."
}


# --------------------------------------------------
# Helper functions
# --------------------------------------------------

def is_anomaly(metric: Dict[str, Any]) -> bool:
    return (
        metric["actual_value"] < metric["expected_lower"]
        or metric["actual_value"] > metric["expected_upper"]
    )


def metric_status(metric: Dict[str, Any]) -> str:
    if is_anomaly(metric):
        return "ANOMALY"
    return "NORMAL"


# --------------------------------------------------
# Watcher Agent
# --------------------------------------------------

@dataclass
class WatcherResult:
    summary: str
    possible_reason: str
    suggested_checks: List[str]
    severity: str


class WatcherAgent:
    def __init__(
        self,
        alarm: Dict[str, Any],
        channel_metrics: List[Dict[str, Any]],
        ftp_audit: Dict[str, Any],
        ssis_log: Dict[str, Any],
        change_log: Dict[str, Any]
    ):
        self.alarm = alarm
        self.channel_metrics = channel_metrics
        self.ftp_audit = ftp_audit
        self.ssis_log = ssis_log
        self.change_log = change_log

    def analyze(self) -> WatcherResult:
        affected_channel = self.alarm["channel"]
        affected_transaction_type = self.alarm["transaction_type"]

        same_transaction_other_channels = [
            metric for metric in self.channel_metrics
            if metric["transaction_type"] == affected_transaction_type
            and metric["channel"] != affected_channel
        ]

        affected_channel_other_transactions = [
            metric for metric in self.channel_metrics
            if metric["channel"] == affected_channel
            and metric["transaction_type"] != affected_transaction_type
        ]

        other_channels_normal = all(
            metric_status(metric) == "NORMAL"
            for metric in same_transaction_other_channels
        )

        other_android_transactions_normal = all(
            metric_status(metric) == "NORMAL"
            for metric in affected_channel_other_transactions
        )

        ftp_file_received = self.ftp_audit["file_status"] == "RECEIVED"
        ftp_row_count_low = (
            self.ftp_audit["actual_row_count"]
            < self.ftp_audit["expected_row_count"]
        )

        ssis_success = self.ssis_log["status"] == "SUCCESS"
        recent_change = self.change_log["recent_change_detected"]

        summary_parts = []
        reason_parts = []
        suggested_checks = []

        # 1. Alarm özeti
        summary_parts.append(
            f"{affected_channel} kanalındaki {affected_transaction_type} işlem hacmi "
            f"beklenen aralığın altında. "
            f"Beklenen aralık {self.alarm['expected_lower']} - {self.alarm['expected_upper']}, "
            f"bugünkü değer {self.alarm['actual_value']}."
        )

        # 2. Diğer kanallar normal mi?
        if other_channels_normal:
            summary_parts.append(
                f"Aynı işlem tipi Web ve iPhone kanallarında normal görünüyor."
            )
            reason_parts.append(
                "Bu nedenle problem genel Money Transfer sisteminden çok Android kanalına özel olabilir."
            )
        else:
            reason_parts.append(
                "Aynı işlem tipinde diğer kanallarda da anomali bulunduğu için daha genel bir sistem problemi olabilir."
            )

        # 3. Android’in diğer işlem tipleri normal mi?
        if other_android_transactions_normal:
            summary_parts.append(
                f"{affected_channel} kanalındaki diğer işlem tipleri normal aralıkta."
            )
            reason_parts.append(
                f"Bu durum problemin tüm {affected_channel} kanalında değil, "
                f"özellikle {affected_transaction_type} işlem tipinde yoğunlaştığını gösterir."
            )

        # 4. FTP dosyası kontrolü
        if ftp_file_received and ftp_row_count_low:
            reason_parts.append(
                "FTP dosyası gelmiş ancak dosyadaki kayıt sayısı beklenenden düşük."
            )
            suggested_checks.append(
                "FTP’ye gelen Android işlem dosyasındaki Money Transfer kayıt sayısı kontrol edilmeli."
            )
            suggested_checks.append(
                "Kaynak sistemde oluşan Money Transfer kayıt sayısı ile FTP dosyasındaki kayıt sayısı karşılaştırılmalı."
            )
        elif not ftp_file_received:
            reason_parts.append(
                "FTP dosyası gelmemiş. Problem dosya aktarımı kaynaklı olabilir."
            )
            suggested_checks.append(
                "FTP dosyasının kaynak sistem tarafından oluşturulup oluşturulmadığı kontrol edilmeli."
            )

        # 5. SSIS kontrolü
        if ssis_success:
            reason_parts.append(
                "SSIS paketi başarılı tamamlanmış. Bu yüzden problem doğrudan package failure gibi görünmüyor."
            )
        else:
            reason_parts.append(
                "SSIS paketi başarısız olmuş. Öncelikle SSIS hata logları incelenmeli."
            )
            suggested_checks.append(
                "SSIS package error log ve failed step bilgisi kontrol edilmeli."
            )

        # 6. Son değişiklik kontrolü
        if recent_change:
            reason_parts.append(
                f"Yakın zamanda {self.change_log['changed_object']} üzerinde değişiklik yapılmış: "
                f"{self.change_log['description']}"
            )
            suggested_checks.append(
                "Son mapping değişikliğinin Android Money Transfer işlem tipini etkileyip etkilemediği kontrol edilmeli."
            )

        # 7. Genel öneriler
        suggested_checks.append(
            "Staging tablo ve rapor tablosundaki Android Money Transfer kayıt sayıları karşılaştırılmalı."
        )
        suggested_checks.append(
            "Aynı alarmın önceki günlerde de oluşup oluşmadığı kontrol edilmeli."
        )

        severity = "HIGH" if ftp_row_count_low or recent_change else "MEDIUM"

        return WatcherResult(
            summary=" ".join(summary_parts),
            possible_reason=" ".join(reason_parts),
            suggested_checks=suggested_checks,
            severity=severity
        )

    def print_report(self, result: WatcherResult):
        print("\n" + "=" * 70)
        print("WATCHER AGENT ANALYSIS")
        print("=" * 70)

        print("\nSummary:")
        print(result.summary)

        print("\nPossible Reason:")
        print(result.possible_reason)

        print("\nSuggested Checks:")
        for index, check in enumerate(result.suggested_checks, start=1):
            print(f"{index}. {check}")

        print("\nSeverity:")
        print(result.severity)

        print("\nNotification Example:")
        print(
            f"[{result.severity} ALERT] "
            f"{self.alarm['report_name']} - "
            f"{self.alarm['channel']} / {self.alarm['transaction_type']} anomaly detected."
        )


# --------------------------------------------------
# Run demo
# --------------------------------------------------

if __name__ == "__main__":
    watcher = WatcherAgent(
        alarm=ALARM,
        channel_metrics=CHANNEL_METRICS,
        ftp_audit=FTP_AUDIT,
        ssis_log=SSIS_LOG,
        change_log=CHANGE_LOG
    )

    result = watcher.analyze()
    watcher.print_report(result)