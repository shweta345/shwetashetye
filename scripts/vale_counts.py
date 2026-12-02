"""Count Vale alerts by severity from .vale-results.json. Prints: errors warnings suggestions"""
import json

data = json.load(open(".vale-results.json"))
counts = {"error": 0, "warning": 0, "suggestion": 0}
for alerts in data.values():
    for alert in alerts:
        counts[alert["Severity"]] = counts.get(alert["Severity"], 0) + 1
print(counts["error"], counts["warning"], counts["suggestion"])
