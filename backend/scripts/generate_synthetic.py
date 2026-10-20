"""Écrit le jeu synthétique au format CSV générique : python -m scripts.generate_synthetic [sortie.csv]"""
import csv
import sys

from app.services.synthetic import generate_synthetic


def main() -> None:
    out = sys.argv[1] if len(sys.argv) > 1 else "data/synthetic.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["tx_id", "src", "dst", "amount", "step", "type", "is_fraud"])
        for t in generate_synthetic():
            w.writerow([t.tx_id, t.src, t.dst, t.amount, t.step, t.tx_type, int(t.is_fraud)])
    print(f"Écrit : {out}")


if __name__ == "__main__":
    main()
