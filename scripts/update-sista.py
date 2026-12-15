"""Run python3 scripts/update-sista.py to refresh the embedded shop menu."""
import json
import re
from pathlib import Path
from urllib.request import urlopen

path = Path(__file__).resolve().parents[1] / "index.html"
with urlopen("https://sistafeels.ru/shop", timeout=30) as response:
    html = response.read().decode()
items = {}
for raw in re.findall(r'self.__next_f.push\((.*?)\)</script>', html):
    chunk = json.loads(raw)[-1]
    if not isinstance(chunk, str) or '"items":[' not in chunk:
        continue
    rows, _ = json.JSONDecoder().raw_decode(chunk.split('"items":', 1)[1])
    for row in rows:
        a = row["attributes"]
        if not a["active"]:
            continue
        image = a["image"]["data"]["attributes"]["formats"]["small"]["url"]
        if not image.startswith("https://s3.twcstorage.ru/"):
            raise ValueError("Unexpected image source")
        dest = path.parent / "sista" / image.rsplit("/", 1)[1]
        if dest.suffix.lower() not in {".jpg", ".jpeg", ".png", ".webp"}:
            raise ValueError("Unexpected image type")
        dest.parent.mkdir(exist_ok=True)
        if not dest.exists():
            with urlopen(image, timeout=30) as response:
                dest.write_bytes(response.read())
        image = "./sista/" + dest.name
        items[row["id"]] = dict(name=a["title"].strip(), price=str(a["price"])+" ₽", image=image)
if not items:
    raise ValueError("No active products found")
data = json.dumps(list(items.values()), ensure_ascii=False, indent=2).replace("<", r"\u003c")
source = path.read_text()
start = source.index("/* SISTA_START */") + len("/* SISTA_START */")
end = source.index("/* SISTA_END */", start)
path.write_text(source[:start]+"\n"+data+"\n"+source[end:])
print(len(items))
