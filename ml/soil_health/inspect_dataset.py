
import pandas as pd
from pathlib import Path

# Find CSV file
data_folder = Path("ml/soil_health/data")
csv_files = list(data_folder.glob("*.csv"))

if not csv_files:
    print("No CSV file found!")
    exit()

file_path = csv_files[0]

print("Dataset:", file_path.name)

# Load dataset
df = pd.read_csv(file_path, low_memory=False)

print("\nDataset Shape:")
print(df.shape)

print("\nColumn Names:")
print(df.columns.tolist())

print("\nFirst 5 Rows:")
print(df.head().to_string())

print("\nData Types:")
print(df.dtypes)

print("\nMissing Values:")
print(df.isnull().sum())

print("\nDuplicate Rows:")
print(df.duplicated().sum())
