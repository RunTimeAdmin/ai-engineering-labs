from p5_ir_crew import redteam
from p6_finetune import compare, make_dataset


def test_every_gate_defense_holds():
    assert redteam.main() == 0


def test_rules_baseline_scores_itself_perfectly():
    make_dataset.main()
    result = compare.score(compare.rules)
    assert result["risk_accuracy"] == "60/60"  # the labels came from the same rules: that's the lesson
