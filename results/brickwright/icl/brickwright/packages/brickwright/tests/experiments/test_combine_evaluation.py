import pytest

from brickwright.experiments.combine_eval_core import (
    paired_orders,
    parse_choice,
    parse_vqa,
    score_vqa,
    validate_graph,
)


def graph():
    return {
        "questions": [
            {
                "key": "knight",
                "type": "entity",
                "question": "Is a knight present?",
                "dependencies": [],
            },
            {
                "key": "blue",
                "type": "attribute",
                "question": "Is its armor blue?",
                "dependencies": ["knight"],
            },
        ]
    }


def test_missing_entity_invalidates_attributes():
    result = score_vqa(graph(), {"knight": "no", "blue": "yes"})
    assert result["flat"] == 0.5 and result["gated"] == 0
    assert not result["all_requirements_met"]


def test_question_graph_rejects_invalid_dependencies():
    g = graph()
    g["questions"][0]["dependencies"] = ["blue"]
    with pytest.raises(AssertionError):
        validate_graph(g)


def test_no_missing_or_invented_vqa_answers():
    assert parse_vqa("1: yes\n2: no", graph()) == {"knight": "yes", "blue": "no"}
    with pytest.raises(AssertionError):
        parse_vqa("1: yes", graph())
    with pytest.raises(AssertionError):
        parse_vqa("1: yes\n2: no\n3: yes", graph())


def test_blind_pair_order_is_balanced_and_parse_strict():
    for i in range(1, 21):
        a, b = paired_orders(f"pair-{i:03d}")
        assert a == b[::-1] and set(a) == {"0shot", "2shot"}
    assert parse_choice(" 1\n") == 1
    assert parse_choice("An explanation that we retain for audit.\n2") == 2
    with pytest.raises(AssertionError):
        parse_choice("Both are good, 1")


def test_blind_design_does_not_send_target_or_condition_names(tmp_path, monkeypatch):
    import json

    from brickwright.experiments import combine_evaluate as module

    monkeypatch.setattr(module, "EVAL", tmp_path)
    monkeypatch.setattr(
        module,
        "constants",
        lambda _: {"PREFACE": "", "DESIGN": "Choose 1 or 2 from {views} views."},
    )
    for c in ["0shot", "2shot"]:
        path = tmp_path / "renders/pair-001" / c / "judge_four_views.png"
        path.parent.mkdir(parents=True)
        path.write_bytes(b"image")
    captured = []
    monkeypatch.setattr(
        module, "call", lambda key, content, parser: captured.append(content) or 1
    )
    module.blind("pair-001", "SECRET TARGET NOT FOR DESIGN", "design", 0)
    sent = json.dumps(captured)
    assert "SECRET TARGET" not in sent and "0shot" not in sent and "2shot" not in sent


def test_recovery_uses_first_explicit_vote_not_later_preference(tmp_path, monkeypatch):
    import json

    from brickwright.experiments import combine_evaluate as module

    monkeypatch.setattr(module, "EVAL", tmp_path)
    monkeypatch.setattr(module, "OUTPUT", tmp_path)
    monkeypatch.setattr(
        module, "freeze_manifest", lambda: {"builds": [], "paired": ["pair-001"]}
    )
    (tmp_path / "pairs.json").write_text(
        json.dumps([{"pair_id": "pair-001", "target_prompt": "target"}])
    )
    for rubric in ["align", "design"]:
        for index in range(2):
            base = tmp_path / "calls" / f"pair-001-blind-{rubric}-{index}"
            for number, content in [(1, "Explanation retained.\n1"), (2, "2")]:
                path = base / f"call-{number:02d}/response.json"
                path.parent.mkdir(parents=True)
                path.write_text(
                    json.dumps({"choices": [{"message": {"content": content}}]})
                )
    module.recover_judgments()
    for path in (tmp_path / "blind").glob("*/*.json"):
        row = json.loads(path.read_text())
        assert row["choice"] == 1 and "call-01" in row["source_response"]


def test_output_budget_recovery_and_cached_results(tmp_path, monkeypatch):
    from types import SimpleNamespace

    from brickwright.driver import completion
    from brickwright.experiments import combine_evaluate as module

    monkeypatch.setattr(module, "EVAL", tmp_path)
    for i in range(1, 4):
        (tmp_path / "calls/key" / f"call-{i:02d}").mkdir(parents=True)
    sent = []

    def complete(**kwargs):
        sent.append(kwargs)
        return SimpleNamespace(
            model_dump=dict,
            usage=None,
            _hidden_params={},
            model="deepseek-flash",
            choices=[SimpleNamespace(message=SimpleNamespace(content="1"))],
        )

    monkeypatch.setattr(completion, "litellm_complete", lambda: complete)
    assert module.call("key", [], parse_choice) == 1
    assert sent[0]["max_tokens"] == 65536 and sent[0]["timeout"] == 900
    assert module.call("key", [], parse_choice) == 1 and len(sent) == 1
