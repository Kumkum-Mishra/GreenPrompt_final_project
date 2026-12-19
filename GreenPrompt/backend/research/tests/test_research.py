"""Tests for the research core: values must reproduce the papers' numbers."""

import math
import statistics

import pytest
from fastapi.testclient import TestClient

from app import app
from research import registry
from research.compression import guard, trim
from research.energy import (
    cascade_q_star,
    compression_break_even,
    compression_net_saving,
    energy_per_correct,
    output_control_saving,
    rebound,
    request_energy,
    to_grams_co2e,
    to_wh,
)
from research.recommender import cascade_check, pareto_ids, recommend
from research.service import analyze
from research.task_profile import detect_task


# ----------------------------------------------------------------- registry
class TestRegistry:
    def test_loads_fourteen_models(self):
        assert len(registry.models()) == 14

    def test_every_model_has_all_tasks(self):
        for m in registry.models():
            assert set(m["tasks"]) == {"gsm8k", "mmlu", "squad", "mbpp", "pooled"}

    def test_paper2_coefficient_llama32(self):
        m = registry.get_model("llama3.2:3b")
        assert m["coefficients"]["c_d"][0] == pytest.approx(0.78, abs=0.005)

    def test_lookup_by_label(self):
        assert registry.get_model("qwen3:30b-a3b")["id"].startswith("qwen3:30b-a3b-instruct")

    def test_unknown_model(self):
        with pytest.raises(KeyError):
            registry.get_model("not-a-model")

    def test_output_input_cost_ratio_range(self):
        ratios = [m["coefficients"]["cd_over_cp"] for m in registry.models()]
        assert min(ratios) == pytest.approx(21.8, abs=0.5)
        assert max(ratios) == pytest.approx(41.3, abs=0.5)

    def test_energy_per_correct_spread_is_7_4_fold(self):
        e = [m["tasks"]["pooled"]["energy_per_correct_j"] for m in registry.models()]
        assert max(e) / min(e) == pytest.approx(7.43, abs=0.05)


# ------------------------------------------------------------------- energy
class TestEnergy:
    def test_model_reproduces_measured_energy(self):
        errors = []
        for m in registry.models():
            for task in ("gsm8k", "mmlu", "squad", "mbpp"):
                t = m["tasks"][task]
                est = request_energy(m["coefficients"], t["input_tokens_mean"], t["output_tokens_mean"]).total_j
                errors.append(abs(est / t["energy_per_request_j"] - 1))
        assert statistics.median(errors) < 0.05
        assert max(errors) < 0.25

    def test_interval_contains_point(self):
        m = registry.get_model("gemma4:26b")
        e = request_energy(m["coefficients"], 300, 200)
        assert e.low_j <= e.total_j <= e.high_j

    def test_never_negative(self):
        m = registry.get_model("ministral-3:3b")  # e0 < 0
        assert request_energy(m["coefficients"], 0, 0).total_j == 0.0

    def test_rejects_negative_tokens(self):
        m = registry.get_model("gemma4:26b")
        with pytest.raises(ValueError):
            request_energy(m["coefficients"], -1, 10)

    def test_calibrated_range_flag(self):
        m = registry.get_model("gemma4:26b")
        rng = registry.load_registry()["meta"]["calibrated_range"]
        assert request_energy(m["coefficients"], 500, 200, rng).in_calibrated_range
        assert not request_energy(m["coefficients"], 500, 5000, rng).in_calibrated_range

    def test_energy_per_correct(self):
        assert energy_per_correct(100.0, 0.5) == 200.0
        assert math.isinf(energy_per_correct(100.0, 0.0))

    def test_output_control_saving_scales_with_cd(self):
        m = registry.get_model("llama3.2:3b")
        saving = output_control_saving(m["coefficients"], 0, 100, 50)
        assert saving == pytest.approx(50 * m["coefficients"]["c_d"][0])

    def test_paper1_break_even_llmlingua_llama(self):
        # Paper 1, E4 table: llama SQuAD, r = 0.51 -> L* = 3,254 tokens
        assert compression_break_even(5.88132, 0.00973, 0.0227, 0.50832) == pytest.approx(3254, rel=0.01)

    def test_paper1_break_even_llmlingua_mistral(self):
        # Paper 1: mistral SQuAD, r = 0.54 -> L* = 434 tokens
        c_p = registry.load_registry()["paper1"]["reference_models"][1]["c_p"][0]
        assert compression_break_even(5.88132, 0.00973, c_p, 0.54) == pytest.approx(434, rel=0.03)

    def test_ft_rewriter_never_pays(self):
        ft = registry.compressor("ft_v2")
        for m in registry.models():
            assert math.isinf(
                compression_break_even(ft["a_j"][0], ft["b_j_per_token"][0], m["coefficients"]["c_p"][0], ft["ratio_removed"])
            )

    def test_rebound_raises_break_even(self):
        base = compression_break_even(5.88, 0.0097, 0.04, 0.5)
        with_rebound = compression_break_even(5.88, 0.0097, 0.04, 0.5, c_d=1.17, d_t_out=5)
        assert with_rebound > base

    def test_net_saving_zero_at_break_even(self):
        args = (5.88, 0.0097, 0.04, 0.5, 1.17, 5)
        l_star = compression_break_even(*args)
        assert compression_net_saving(l_star, *args) == pytest.approx(0, abs=1e-9)

    def test_rebound_term(self):
        assert rebound(1.17, 8.2, 0.0432, -63.6) == pytest.approx(3.49, abs=0.05)

    def test_q_star(self):
        assert cascade_q_star(10, 10, 100) == pytest.approx(0.8)
        assert cascade_q_star(60, 60, 100) < 0

    def test_units(self):
        assert to_wh(3600) == 1.0
        assert to_grams_co2e(3.6e6, 480) == pytest.approx(480)


# -------------------------------------------------------------- recommender
class TestRecommender:
    def test_pooled_pick_is_moe(self):
        r = recommend(None)
        assert r["recommended"]["label"] == "qwen3:30b-a3b"

    def test_catalogue_pick_is_gemma4(self):
        assert recommend(None)["catalogue_pick"] == "gemma4:26b"

    def test_recommended_is_adequate_and_cheapest_adequate(self):
        for task in ("gsm8k", "mmlu", "squad", "mbpp"):
            r = recommend(task)
            adequate = [m for m in r["models"] if m["adequate"]]
            assert r["recommended"]["id"] == min(adequate, key=lambda m: m["energy_per_correct_j"])["id"]

    def test_min_accuracy_threshold(self):
        r = recommend("gsm8k", min_accuracy=0.95)
        assert r["recommended"]["accuracy"] >= 0.95

    def test_impossible_threshold_falls_back_to_most_accurate(self):
        r = recommend("gsm8k", min_accuracy=0.999)
        assert r["recommended"]["id"] == r["most_accurate"]

    def test_pareto_front_not_dominated(self):
        rows = recommend("mmlu")["models"]
        front = pareto_ids(rows)
        assert "gemma4:26b" in front  # most accurate is always on the front

    def test_unknown_task(self):
        with pytest.raises(ValueError):
            recommend("chess")

    def test_cascade_mmlu_two_cheapest_pays(self):
        # Paper 2: the only cascade that saved energy (MMLU, two cheapest)
        c = cascade_check("mmlu", "ministral-3:3b", "mistral-nemo:12b", "gemma4:26b")
        assert 0.5 < c["q_star"] < 0.65
        assert c["observed"]["observed_saving"] is True


# ------------------------------------------------------------- task profile
class TestTaskProfile:
    @pytest.mark.parametrize(
        "prompt,expected",
        [
            ("Solve for x: 3x + 7 = 22. Show your steps.", "maths"),
            ("What is 17 times 23?", "maths"),
            ("A shop sells 12 apples for $3. How much do 30 apples cost?", "maths"),
            ("Describe what is happening in this photo.", "image"),
            ("Generate an image of a sunset over the sea.", "image"),
            ("Write a Python function that reverses a list.", "code"),
            ("Why does this JavaScript code throw a TypeError?\n```js\nlet a = null; a.b```", "code"),
            ("Which of the following is a prime number?\nA. 4\nB. 6\nC. 7\nD. 9", "knowledge"),
            ("What is the capital of Australia?", "knowledge"),
            ("Write a 300 word blog post about electric cars.", "open"),
            ("Summarize this article in three sentences.", "open"),
            ("According to the passage below, when was the bridge built?\n\nPassage: The bridge opened in 1932.", "reading"),
        ],
    )
    def test_detects(self, prompt, expected):
        assert detect_task(prompt).profile == expected

    def test_benchmark_mapping(self):
        assert detect_task("Solve 2x + 3 = 9").benchmark == "gsm8k"
        assert detect_task("Write a cover letter for a teaching job").benchmark is None

    def test_requested_length(self):
        assert detect_task("Write a 300 word essay on rivers").requested_output_tokens == 405


# -------------------------------------------------------------- compression
class TestSafeTrim:
    @pytest.mark.parametrize(
        "prompt",
        [
            "Solve for x: 3x + 7 = 22. Show your steps.",
            "What is 17 times 23?",
            "Generate an image of a sunset.",
        ],
    )
    def test_leaves_meaningful_prompts_alone(self, prompt):
        r = trim(prompt)
        assert r.trimmed == prompt and not r.changed

    def test_removes_politeness(self):
        r = trim("Could you please explain how photosynthesis works?")
        assert r.trimmed == "Explain how photosynthesis works."
        assert r.guard_passed

    def test_keeps_quotes_and_names(self):
        r = trim('Please summarize this: "The Fed raised rates on Tuesday." Thank you.')
        assert '"The Fed raised rates on Tuesday."' in r.trimmed
        assert "Please" not in r.trimmed

    def test_keeps_negation(self):
        r = trim("Please write a function that is not recursive.")
        assert "not recursive" in r.trimmed

    def test_code_block_untouched(self):
        code = "```python\n# please just return x\nreturn x\n```"
        r = trim("Please fix this:\n" + code)
        assert code in r.trimmed

    def test_guard_detects_number_change(self):
        assert guard("Solve 3x + 7 = 22", "Solve 3-x + 7 = 22")

    def test_guard_detects_question_change(self):
        assert guard("What is 17 times 23?", "How is 17 times 23?")

    def test_guard_detects_negation_change(self):
        assert guard("Do not use loops.", "Use loops.")


# ------------------------------------------------------------------ service
class TestAnalyze:
    def test_output_control_is_top_lever_for_maths(self):
        a = analyze("Solve for x: 3x + 7 = 22. Show your steps.")
        assert a["task"]["profile"] == "maths"
        assert a["levers"][0]["id"] == "output_control"
        assert a["levers"][0]["saving_j"] > 0

    def test_neural_rewrite_flagged_avoid(self):
        a = analyze("Explain how backpropagation works.")
        lever = next(lv for lv in a["levers"] if lv["id"] == "neural_rewrite")
        assert lever["status"] == "avoid" and lever["saving_j"] is None

    def test_compression_not_worth_for_short_prompt(self):
        a = analyze("What is the capital of Australia?")
        lever = next(lv for lv in a["levers"] if lv["id"] == "compression")
        assert lever["status"] == "not_worth"

    def test_image_prompt_gets_no_estimate(self):
        a = analyze("Generate an image of a cat in a hat.")
        assert a["estimate"] is None and a["message"]

    def test_output_dominates_energy(self):
        a = analyze("What is 17 times 23?", model_id="gemma3:12b")
        assert a["estimate"]["output_share"] > 0.9

    def test_model_override_and_switch(self):
        a = analyze("Solve 2x + 3 = 9", model_id="gemma3:27b")
        assert a["model"]["id"] == "gemma3:27b"
        assert a["switch"]["energy_per_correct_change_pct"] < 0

    def test_task_override(self):
        a = analyze("Tell me about rivers", task_override="reading")
        assert a["task"]["benchmark"] == "squad"

    def test_empty_prompt(self):
        with pytest.raises(ValueError):
            analyze("   ")


# ------------------------------------------------------------------- routes
@pytest.fixture(scope="module")
def client():
    return TestClient(app)


class TestRoutes:
    def test_health(self, client):
        r = client.get("/v2/health")
        assert r.status_code == 200 and r.json()["status"] == "healthy"

    def test_analyze(self, client):
        r = client.post("/v2/analyze", json={"prompt": "What is 17 times 23?"})
        assert r.status_code == 200
        assert r.json()["task"]["profile"] == "maths"

    def test_analyze_validation(self, client):
        assert client.post("/v2/analyze", json={"prompt": ""}).status_code == 422
        assert client.post("/v2/analyze", json={"prompt": "hi", "model": "zzz"}).status_code == 404
        assert client.post("/v2/analyze", json={"prompt": "hi", "task": "zzz"}).status_code == 422

    def test_estimate(self, client):
        r = client.post("/v2/estimate", json={"model": "gemma4:26b", "input_tokens": 100, "output_tokens": 200})
        assert r.status_code == 200 and r.json()["total_j"] > 0

    def test_recommend(self, client):
        r = client.get("/v2/recommend", params={"task": "gsm8k"})
        assert r.status_code == 200 and len(r.json()["models"]) == 14
        assert client.get("/v2/recommend", params={"task": "chess"}).status_code == 422

    def test_models_and_detail(self, client):
        assert len(client.get("/v2/models").json()) == 14
        assert client.get("/v2/models/gemma4:26b").json()["moe"] is True
        assert client.get("/v2/models/nope").status_code == 404

    def test_break_even_and_q_star(self, client):
        r = client.post("/v2/break-even", json={"model": "llama3.2:3b", "compressor": "ft_v2"})
        assert r.json()["never_pays"] is True
        assert client.get("/v2/q-star", params={"e_s1": 10, "e_s2": 10, "e_large": 100}).json()["q_star"] == pytest.approx(0.8)

    def test_datasets_and_research(self, client):
        assert len(client.get("/v2/datasets").json()) >= 10
        assert "paper1" in client.get("/v2/research").json()


def test_frontend_parity_fixture_is_current():
    """The frontend tests compare its TypeScript formulas against this fixture."""
    import json

    from research.export_parity_fixture import OUT, build

    assert OUT.exists(), "run: python -m research.export_parity_fixture"
    assert json.loads(OUT.read_text()) == json.loads(json.dumps(build())), (
        "frontend/__tests__/fixtures/backend_parity.json is stale: run python -m research.export_parity_fixture"
    )
