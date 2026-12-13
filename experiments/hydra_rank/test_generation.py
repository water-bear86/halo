"""The diagnostic rejects incomplete pairs and preserves ordering."""

from generation import normalized, parse_answer, score


def test_response():
    assert parse_answer("<|channel>thought\n<channel|>\nD\n") == "D"
    assert parse_answer(" A ") == "A"
    assert parse_answer("B. A") != "B"


def test_permutations():
    result = score("?" + "A" * 719 + "D" * 2 + "A" * 1438, "A" * 2160)
    assert result["paired_by_order"] == [359, 359, 360]
    assert result["all_orders"] == 359 and result["correct"] == 2157


def test_header_spacing():
    assert normalized("A") == ("A", "letter")
    for blank in ["", "\n", "\n\n", "  \n "]:
        assert normalized("<|channel>thought" + blank + "<channel|>\nA") == ("A", "empty_header")
    assert normalized("<|channel>thought\ntext<channel|>D")[0] == "?"
    assert normalized("D. Cash")[0] == "?"
