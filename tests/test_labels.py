from pathlib import Path

import pandas as pd

LABELS = Path(__file__).resolve().parents[1] / "data" / "relevance_labels.csv"


def test_label_file_is_well_formed():
    rel = pd.read_csv(LABELS)
    assert list(rel.columns) == ["query", "pantun_id", "relevance"]
    assert set(rel["relevance"].unique()) <= {1, 2}
    assert not rel.duplicated(["query", "pantun_id"]).any()
    assert rel["query"].nunique() >= 20
    assert rel["query"].str.len().max() <= 500
