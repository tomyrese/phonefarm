import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

with open("scratch/compose_dump.xml", "r", encoding="utf-8") as f:
    content = f.read()

import re
matches = re.findall(r'text="([^"]*)"', content)
matches_desc = re.findall(r'content-desc="([^"]*)"', content)

print("All text attributes in XML:")
for m in matches:
    if m:
        print(f"  text: '{m}'")
        
print("All content-desc attributes in XML:")
for m in matches_desc:
    if m:
        print(f"  desc: '{m}'")
