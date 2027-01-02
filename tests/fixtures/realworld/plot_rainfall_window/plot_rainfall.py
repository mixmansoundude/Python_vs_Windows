import csv

import matplotlib.pyplot as plt
import numpy as np

months, rain = [], []
with open("rainfall.csv") as f:
    for row in csv.DictReader(f):
        months.append(row["month"])
        rain.append(float(row["mm"]))

fig, ax = plt.subplots()
ax.bar(months, rain, color="steelblue")
ax.axhline(np.mean(rain), color="gray", linestyle="--", label="average")
ax.set_title("Rainfall in my town")
ax.set_ylabel("mm")
ax.legend()
plt.show()
