import httpx
import re

client = httpx.Client(headers={'User-Agent': 'Mozilla/5.0'})
for script in ['theme-scripts.js', 'scripts.js']:
    r = client.get(f'https://www.myflighttrip.com/assets/js/{script}')
    for m in re.finditer(r'site_fetch', r.text):
        start = max(0, m.start() - 100)
        end = min(len(r.text), m.end() + 300)
        print(f"--- {script} snippet ---")
        print(r.text[start:end])
