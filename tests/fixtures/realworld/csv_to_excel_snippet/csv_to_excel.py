# convert sales.csv to excel so my boss can open it
import pandas as pd

df = pd.read_csv("sales.csv")
df.to_excel("sales.xlsx", index=False)
print("Saved sales.xlsx with", len(df), "rows")
