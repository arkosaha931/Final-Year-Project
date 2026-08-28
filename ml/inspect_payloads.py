import cv2
import pandas as pd

from decode_qr import decode_qr

manifest = pd.read_csv("data/manifest.csv")
sample = manifest.groupby("label").apply(lambda g: g.sample(8, random_state=1)).reset_index(drop=True)

for path, label in zip(sample["filepath"], sample["label"]):
    img = cv2.imread(path)
    d = decode_qr(img)
    print(f"label={label}  method={d['decode_method']}  payload={d['payload']!r}")
    