import cv2
import pandas as pd

from decode_qr import decode_qr

manifest = pd.read_csv("data/manifest.csv")
benign = manifest[manifest["label"] == 0].sample(8, random_state=1)
malicious = manifest[manifest["label"] == 1].sample(8, random_state=1)
sample = pd.concat([benign, malicious]).reset_index(drop=True)

for path, label in zip(sample["filepath"], sample["label"]):
    img = cv2.imread(path)
    d = decode_qr(img)
    print(f"label={label}  method={d['decode_method']}  payload={d['payload']!r}")