import numpy as np
import pandas as pd

from ml_engine.retrieval import Retriever, _makna


def _docs(makna):
    return pd.DataFrame({
        "id": [1, 2],
        "pembayang": ["Pergi ke pasar membeli padi,\nBeli ikan di tepi laut;", "Anak ayam turun sepuluh,\nMati seekor tinggal sembilan;"],
        "maksud": ["Hati rindu tak terubat lagi,\nSiang malam teringat kekasih.", "Budi baik dikenang selalu,\nJasa sahabat tidak ternilai."],
        "makna": makna,
        "tema": ["rindu", "budi"],
    })


def test_makna_handles_missing_values():
    class Row:
        makna = float("nan")
    assert _makna(Row()) == ""
    assert _makna(type("R", (), {"makna": "  rindu  "})()) == "rindu"
    assert _makna(type("R", (), {})()) == ""


def test_retriever_works_without_makna():
    r = Retriever(_docs(["", ""]))
    X, _ = r.features("rindu kekasih")
    assert X.shape[0] == 2
    assert X[0, 0] > X[1, 0]  # the rindu pantun scores higher on word similarity


def test_makna_text_is_searchable():
    r = Retriever(_docs(["perasaan rindu yang mendalam", ""]))
    X, _ = r.features("perasaan mendalam")
    assert X[0, 0] > X[1, 0]
