import argparse
import multiprocessing as mp

import cv2
import pandas as pd
from tqdm import tqdm

from decode_qr import decode_qr
from image_features import extract_image_features
from url_features import extract_url_features


def process_row(row):
    path, label = row
    image = cv2.imread(path)
    if image is None:
        return None
    decoded = decode_qr(image)
    feats = extract_image_features(image, decoded["module_grid"])
    feats.update(extract_url_features(decoded["payload"]))
    feats["filepath"] = path
    feats["label"] = label
    feats["decode_method"] = decoded["decode_method"] or "none"
    return feats


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", default="data/manifest.csv")
    parser.add_argument("--out", default="data/features.csv")
    parser.add_argument("--workers", type=int, default=max(mp.cpu_count() - 1, 1))
    parser.add_argument("--limit", type=int, default=None,
                         help="cap rows per class, for a quick test run")
    args = parser.parse_args()

    manifest = pd.read_csv(args.manifest)
    if args.limit:
        manifest = manifest.groupby("label").head(args.limit).reset_index(drop=True)

    rows = list(zip(manifest["filepath"], manifest["label"]))

    results = []
    with mp.Pool(args.workers) as pool:
        for r in tqdm(pool.imap(process_row, rows, chunksize=64), total=len(rows)):
            if r is not None:
                results.append(r)

    df = pd.DataFrame(results)
    df.to_csv(args.out, index=False)
    print(f"Saved {len(df)} rows to {args.out}")
    print(df["label"].value_counts())
    print(df["decode_method"].value_counts())


if __name__ == "__main__":
    main()