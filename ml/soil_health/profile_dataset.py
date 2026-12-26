
import pandas as pd
from collections import Counter

file_path = "ml/soil_health/data/soil-nutrient-analysis.csv"

nutrients = Counter()
levels = Counter()
states = Counter()
value_stats = {}

print("Scanning dataset in chunks...")

for chunk in pd.read_csv(file_path, chunksize=500_000):

    nutrients.update(chunk["nutrient_name"].value_counts().to_dict())
    levels.update(chunk["nutrient_level"].value_counts().to_dict())
    states.update(chunk["state_name"].value_counts().to_dict())

    for name, group in chunk.groupby("nutrient_name"):
        values = pd.to_numeric(group["value"], errors="coerce").dropna()

        if name not in value_stats:
            value_stats[name] = {
                "min": values.min(),
                "max": values.max(),
                "sum": values.sum(),
                "count": len(values)
            }
        else:
            s = value_stats[name]
            s["min"] = min(s["min"], values.min())
            s["max"] = max(s["max"], values.max())
            s["sum"] += values.sum()
            s["count"] += len(values)

print("\n========== NUTRIENT COUNTS ==========")
for name, count in nutrients.most_common():
    print(name, ":", count)

print("\n========== NUTRIENT LEVELS ==========")
for name, count in levels.most_common():
    print(name, ":", count)

print("\n========== STATES ==========")
for name, count in states.most_common(15):
    print(name, ":", count)

print("\n========== VALUE STATISTICS ==========")
for name, s in value_stats.items():
    avg = s["sum"] / s["count"] if s["count"] else 0
    print(
        name,
        "| Min:", s["min"],
        "| Max:", s["max"],
        "| Average:", round(avg, 2)
    )

print("\n========== SCAN COMPLETED ==========")
