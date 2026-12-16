from research.flores_routing import roles_for, top_mask
from research.multilingual import sample, summarize


def test_document_and_duplicate_source_links_stay_in_one_role():
    rows = [
        {"group": "article-a", "source": " First sentence!"},
        {"group": "article-a", "source": "Another sentence."},
        {"group": "article-b", "source": "another sentence."},
        {"group": "article-b", "source": "A third sentence."},
    ]
    roles = roles_for(rows)
    assert sorted(int(mask.sum()) for mask in roles.values()) == [0, 0, 4]


def test_matched_policy_selects_exact_count_even_with_ties():
    import numpy as np

    assert top_mask(np.array([1, 1, 0, 1]), 2).tolist() == [True, True, False, False]


def test_benchmark_charges_full_batch_once_and_counts_empty_predictions():
    rows = [
        {"id": 1, "source": "a", "reference": "exact answer here", "hypothesis": "exact answer here",
         "batch_ms": 20, "batch_offset": 0},
        {"id": 2, "source": "b", "reference": "different answer here", "hypothesis": "",
         "batch_ms": 20, "batch_offset": 1},
    ]
    assert sample(rows, 1) == sample(list(reversed(rows)), 1)
    report = summarize(rows)
    assert report["failures"] == 1
    assert report["warm_examples_per_second"] == 100
    assert report["all"]["chrf_pp"] < report["successful"]["chrf_pp"]
