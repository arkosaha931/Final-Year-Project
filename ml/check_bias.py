import re

import cv2
import pandas as pd

from decode_qr import decode_qr

pattern = re.compile(r"^(\d+)\s+(\S+)")
manifest = pd.read_csv("data/manifest.csv")
rows = []

for label in (0, 1):
    paths = manifest[manifest["label"] == label].sample(1000, random_state=1)["filepath"]
    for path in paths:
        payload = decode_qr(cv2.imread(path))["payload"]
        m = pattern.match(payload or "")
        if m:
            url = m.group(2)
            rows.append((label, int(m.group(1)), url.startswith("https://"), "://www." in url))

df = pd.DataFrame(rows, columns=["label", "row_index", "https", "www"])
print(df.groupby("label")["row_index"].agg(["min", "max"]))
print(df.groupby("label")[["https", "www"]].mean())