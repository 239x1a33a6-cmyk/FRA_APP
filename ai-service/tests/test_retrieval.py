import pytest

from app.retrieval import fuse_rankings, parse_reference


def test_agreement_beats_a_single_first_place():
    # 2 is second in both lists; 1 and 3 are first in only one list.
    assert fuse_rankings([[1, 2], [3, 2]])[0] == 2


def test_one_ranking_keeps_its_order():
    assert fuse_rankings([[5, 3, 9]]) == [5, 3, 9]


def test_empty_keyword_results_do_not_break_fusion():
    assert fuse_rankings([[4, 2], []]) == [4, 2]


def test_ties_always_give_the_same_order():
    assert fuse_rankings([[7], [3]]) == [3, 7]


@pytest.mark.parametrize(
    "question, expected",
    [
        ("What does section 3(1)(m) say?", ("Section 3:", "(m)")),
        ("Explain RULE 12a please", ("Rule 12A:", "")),
        ("Is rule 4 and its quorum strict?", ("Rule 4:", "")),
        ("How many rules are there?", None),
    ],
)
def test_section_and_rule_numbers_are_recognised(question, expected):
    assert parse_reference(question) == expected
