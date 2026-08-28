import argparse
import csv
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default="../QR codes")
    parser.add_argument("--out", default="data/manifest.csv")
    args = parser.parse_args()

    root = Path(args.root)
    benign_dir = root / "benign" / "benign"
    malicious_dir = root / "malicious" / "malicious"

    rows = []
    for p in benign_dir.glob("*.png"):
        rows.append((str(p.resolve()), 0))
    for p in malicious_dir.glob("*.png"):
        rows.append((str(p.resolve()), 1))

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["filepath", "label"])
        writer.writerows(rows)

    print(f"Wrote {len(rows)} rows to {args.out}")


if __name__ == "__main__":
    main()