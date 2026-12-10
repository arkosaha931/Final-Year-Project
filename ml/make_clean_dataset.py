import argparse
import multiprocessing as mp
import re
from pathlib import Path

import cv2
import pandas as pd
import qrcode
from tqdm import tqdm

from decode_qr import decode_qr
from url_features import clean_payload

MAX_LEN = 35
OUT_ROOT = Path("../QR codes clean")
FOLDERS = {0: "benign", 1: "malicious"}


def read_url(row):
    path, label = row
    image = cv2.imread(path)
    if image is None:
        return None, path, label
    url = clean_payload(decode_qr(image)["payload"])
    if not url:
        return None, path, label
    url = url.removesuffix("...")
    url = re.sub(r"^https?://", "", url, flags=re.I)
    url = re.sub(r"^www\.", "", url, flags=re.I)
    return url[:MAX_LEN].rstrip("/"), path, label


def write_qr(job):
    url, out_path = job
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=10, border=4)
    qr.add_data(url)
    qr.make(fit=True)
    qr.make_image().save(out_path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args()

    manifest = pd.read_csv("data/manifest.csv")
    if args.limit:
        manifest = manifest.groupby("label").head(args.limit)
    rows = list(zip(manifest["filepath"], manifest["label"]))

    for name in FOLDERS.values():
        (OUT_ROOT / name / name).mkdir(parents=True, exist_ok=True)

    with mp.Pool(max(mp.cpu_count() - 1, 1)) as pool:
        seen, jobs, counts = set(), [], {0: 0, 1: 0}
        for url, path, label in tqdm(pool.imap(read_url, rows, chunksize=64), total=len(rows)):
            if url and url not in seen:
                seen.add(url)
                name = FOLDERS[label]
                jobs.append((url, str(OUT_ROOT / name / name / Path(path).name)))
                counts[label] += 1
        list(tqdm(pool.imap_unordered(write_qr, jobs, chunksize=64), total=len(jobs)))

    print("Images written per class:", counts)


if __name__ == "__main__":
    main()