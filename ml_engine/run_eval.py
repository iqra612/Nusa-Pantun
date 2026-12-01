"""Measure search quality against the labelled queries in data/relevance_labels.csv.

Usage:  python -m ml_engine.run_eval            (word similarity vs the current ranker)
        python -m ml_engine.run_eval --dense    (also use Sentence-BERT embeddings)
        python -m ml_engine.run_eval --cv       (also train on some queries, test on others)

Labels: relevance 2 = clearly expresses the query, 1 = partly related, unlisted pairs count as 0.
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from database import db

from .evaluate import _eval_queries, cross_validate
from .pipeline import PantunEngine

LABELS = Path(__file__).resolve().parents[1] / "data" / "relevance_labels.csv"


def _mean(pairs):
    return round(float(np.mean([a for a, _ in pairs])), 3), round(float(np.mean([b for _, b in pairs])), 3)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dense", action="store_true", help="use Sentence-BERT embeddings")
    ap.add_argument("--cv", action="store_true", help="also run cross-validated training")
    ap.add_argument("-k", type=int, default=5)
    args = ap.parse_args()

    df = db.load_pantun()
    rel = pd.read_csv(LABELS)
    queries = sorted(rel["query"].unique())
    engine = PantunEngine(df, None, use_dense=args.dense)
    res = _eval_queries(engine, df, rel, queries, args.k)
    print(f"{len(queries)} queries, {len(rel)} labelled pairs, k={args.k}, dense={args.dense}")
    print("                     precision  ndcg")
    for name, key in (("word similarity only", "baseline"), ("current ranker", "model")):
        p, n = _mean(res[key])
        print(f"{name:<20} {p:>9}  {n:>5}")
    if args.cv:
        cv = cross_validate(df, rel, k=args.k, use_dense=args.dense)
        print(f"{'trained (cross-val)':<20} {cv['model']['precision']:>9.3f}  {cv['model']['ndcg']:>5.3f}")


if __name__ == "__main__":
    main()
