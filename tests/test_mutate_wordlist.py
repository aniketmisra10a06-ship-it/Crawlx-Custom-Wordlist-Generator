from crawlx.extract.entities import Entities
from crawlx.mutate import case_variants, combine_pairs, join_words, leetspeak, mutate_word
from crawlx.wordlist import build_wordlist, collect_base_words, write_wordlist


def test_case_variants():
    assert case_variants("acme") == {"acme", "ACME", "Acme"}


def test_leetspeak():
    assert leetspeak("Castle") == "c45tl3"


def test_join_words_multi_word_phrase():
    joins = join_words("Acme Corp")
    assert "AcmeCorp" in joins and "Acme_Corp" in joins and "AC" in joins


def test_mutate_word_basic_vs_full_and_years():
    basic = mutate_word("Acme", level="basic")
    full = mutate_word("Acme", level="full", years=["2024"])
    assert "Acme123" in basic
    assert "acme4cm3" not in full  # leetspeak only applies to the lowered word itself
    assert any(w.endswith("2024") for w in full)
    assert len(full) > len(basic)


def test_combine_pairs_is_bounded():
    words = [f"w{i}" for i in range(20)]
    out = combine_pairs(words, limit=10)
    assert len(out) <= 10


def test_collect_base_words_dedupes_case_insensitively_keeping_best_score():
    ent = Entities()
    ent.people["Jane Doe"] += 5
    ent.terms["jane"] += 1
    base = collect_base_words(ent, [])
    scores = {w.word.lower(): w.score for w in base}
    assert scores["jane"] > 9  # person-derived score (20+count) wins over the plain term score (8+count)


def test_build_wordlist_respects_length_bounds_and_mutate_none():
    ent = Entities()
    ent.people["Al Bo"] += 1
    ent.org_names["Acme"] += 1
    words, stats = build_wordlist(ent, [], mutate_level="none", min_len=4, max_len=10)
    assert all(4 <= len(w) <= 10 for w in words)
    assert stats.base_words > 0


def test_build_wordlist_mutation_grows_the_list():
    ent = Entities()
    ent.org_names["Acme"] += 1
    none_words, _ = build_wordlist(ent, [], mutate_level="none")
    basic_words, _ = build_wordlist(ent, [], mutate_level="basic")
    assert len(basic_words) > len(none_words)


def test_write_wordlist(tmp_path):
    path = tmp_path / "w.txt"
    n = write_wordlist(["b", "a", "a"], path)
    assert n == 3
    assert path.read_text().splitlines() == ["b", "a", "a"]


def test_base_words_strip_accents_and_punctuation():
    ent = Entities()
    ent.people["Zoë O'Brien"] += 1
    base = collect_base_words(ent, [])
    words = {w.word for w in base}
    assert any(w.isascii() and "Zo" in w for w in words)
