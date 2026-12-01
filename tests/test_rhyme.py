from ml_engine.rhyme import rhyme_label, rhyme_score, split_lines, structure_score, syllables

NEWLINE = ("Kutip lokan samanya kerang,\nKetam batu samanya lala;",
           "Benar bukan pada seseorang,\nBenar itu kalam azzawajalla.")
SLASH = ("Kutip lokan samanya kerang, / Ketam batu samanya lala;",
         "Benar bukan pada seseorang, / Benar itu kalam azzawajalla.")


def test_split_lines_accepts_newlines_and_slashes():
    assert len(split_lines(*NEWLINE)) == 4
    assert split_lines(*NEWLINE) == split_lines(*SLASH)


def test_split_lines_handles_missing_values():
    assert split_lines(None, "satu\ndua") == ["satu", "dua"]


def test_abab_rhyme_is_detected():
    lines = split_lines(*NEWLINE)
    assert rhyme_score(lines) > 0.5
    assert rhyme_label(rhyme_score(lines)) != "Tiada rima"


def test_non_four_line_verse_has_no_rhyme_score():
    assert rhyme_score(["a", "b"]) == 0.0
    assert structure_score(["a", "b"]) == 0.0


def test_syllables_counts_vowels():
    assert syllables("belayar") == 3
