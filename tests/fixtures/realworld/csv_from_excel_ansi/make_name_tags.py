# makes one name tag per row of guests.csv
# guests.csv comes from Excel: File, Save As, CSV (Comma delimited)
import csv

tags = []

with open("guests.csv") as f:
    reader = csv.DictReader(f)
    for row in reader:
        tags.append(row["First name"] + " " + row["Last name"] + "\n" + "Table " + row["Table"])

with open("name_tags.txt", "w") as out:
    for tag in tags:
        out.write(tag + "\n\n")

print("Wrote", len(tags), "name tags")
