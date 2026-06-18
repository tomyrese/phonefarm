import requests

SHEET_ID = "1ML6wpZRM0uhZDPDvOB3aOFqXYD7xRP3y6hmVRMqhTPA"
GID = "0"

url = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/export?format=csv&gid={GID}"

response = requests.get(url)
response.raise_for_status()

lines = []

for row in response.text.splitlines():
    cols = row.split(",")

    for col in cols:
        col = col.strip().strip('"')

        if col.startswith("http://") or col.startswith("https://"):
            lines.append(col)

with open("links.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(lines))

print(f"Đã lưu {len(lines)} link vào links.txt")