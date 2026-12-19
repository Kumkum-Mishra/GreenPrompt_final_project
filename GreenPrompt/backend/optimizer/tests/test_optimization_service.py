"""Unit tests for optimization service orchestration."""

import pytest

from analyzer.analyzer import PromptAnalyzer
from carbon.carbon_service import CarbonService
from optimizer.optimization_service import OptimizationService
from optimizer.optimizer import PromptOptimizer
from optimizer.providers.base import LLMProviderUnavailableError, LLMTimeoutError
from optimizer.providers.mock_provider import MockLLMProvider
from optimizer.providers.rule_based_provider import RuleBasedProvider


@pytest.fixture
def service() -> OptimizationService:
    return OptimizationService(
        optimizer=PromptOptimizer(
            provider=MockLLMProvider(
                optimized_prompt=(
                    "Explain artificial intelligence with examples and its "
                    "applications across industries."
                )
            )
        )
    )


class TestOptimizationService:
    def test_verbose_explain_prompt_does_not_increase_carbon(self) -> None:
        service = OptimizationService(optimizer=PromptOptimizer(provider=RuleBasedProvider()))
        prompt = (
            "Can you please explain in great detail, with many examples, how "
            "neural networks work and also discuss all their applications?"
        )
        result = service.optimize_prompt(prompt)
        assert result.success is True
        assert (
            result.optimization.optimized_tokens
            <= result.optimization.original_tokens
        )
        assert result.optimization.carbon_reduction_percent >= 0
        assert "at most 100 words" not in result.optimization.optimized_prompt.lower()

    def test_complete_optimization_flow(self, service: OptimizationService) -> None:
        prompt = (
            "Can you please explain artificial intelligence in great detail with "
            "lots of examples and also discuss its applications in different industries?"
        )
        result = service.optimize_prompt(prompt)
        assert result.success is True
        assert result.optimization.original_prompt == prompt
        assert result.optimization.optimized_tokens > 0
        assert (
            result.optimization.optimized_tokens
            <= result.optimization.original_tokens
        )
        assert (
            result.optimization.optimized_carbon_score
            <= result.optimization.original_carbon_score
        )
        assert result.optimization.carbon_reduction_percent >= 0
        assert result.optimization.original_carbon_score > 0
        assert result.optimization.optimized_carbon_score > 0

    def test_coding_prompt(self) -> None:
        service = OptimizationService(
            optimizer=PromptOptimizer(
                provider=MockLLMProvider(
                    optimized_prompt="Write Python code to implement a CNN using PyTorch."
                )
            )
        )
        result = service.optimize_prompt(
            "Can you please write Python code to implement a CNN using PyTorch for me?"
        )
        assert result.success is True
        assert result.optimization.original_task_type == "Coding"

    def test_writing_prompt(self) -> None:
        service = OptimizationService(
            optimizer=PromptOptimizer(
                provider=MockLLMProvider(
                    optimized_prompt="Write a blog post about sustainable commuting."
                )
            )
        )
        result = service.optimize_prompt(
            "Please write a detailed blog post about sustainable commuting options."
        )
        assert result.success is True
        assert result.optimization.original_task_type == "Writing"

    def test_translation_prompt(self) -> None:
        service = OptimizationService(
            optimizer=PromptOptimizer(
                provider=MockLLMProvider(
                    optimized_prompt="Translate this paragraph into Hindi."
                )
            )
        )
        result = service.optimize_prompt(
            "Can you please translate this paragraph into Hindi for me?"
        )
        assert result.success is True
        assert result.optimization.original_task_type == "Translation"

    def test_llm_timeout(self) -> None:
        service = OptimizationService(
            optimizer=PromptOptimizer(
                provider=MockLLMProvider(
                    raise_error=LLMTimeoutError("Optimization timed out.")
                )
            )
        )
        result = service.optimize_prompt("Explain AI in detail.")
        assert result.success is False
        assert result.message == "Optimization timed out."

    def test_llm_unavailable_falls_back_to_shorter_rule_based(self) -> None:
        service = OptimizationService(
            optimizer=PromptOptimizer(
                provider=MockLLMProvider(
                    raise_error=LLMProviderUnavailableError("LLM provider unavailable.")
                )
            )
        )
        result = service.optimize_prompt("Explain AI in detail.")
        assert result.success is True
        assert (
            result.optimization.optimized_tokens
            <= result.optimization.original_tokens
        )
        assert result.optimization.carbon_reduction_percent >= 0

    def test_llm_optimization_failed(self) -> None:
        service = OptimizationService(
            optimizer=PromptOptimizer(provider=MockLLMProvider(optimized_prompt=""))
        )
        result = service.optimize_prompt("Explain AI in detail.")
        assert result.success is False
        assert result.message == "Optimization failed."

    def test_pipeline_with_real_analyzer_and_carbon(self) -> None:
        analyzer = PromptAnalyzer()
        carbon = CarbonService(analyzer=analyzer)
        service = OptimizationService(
            analyzer=analyzer,
            carbon_service=carbon,
            optimizer=PromptOptimizer(
                provider=MockLLMProvider(optimized_prompt="Explain AI.")
            ),
        )
        result = service.optimize_prompt("Can you please explain AI in great detail?")
        assert result.success is True
        assert (
            result.optimization.optimized_tokens
            <= result.optimization.original_tokens
        )
        assert result.optimization.carbon_reduction_percent >= 0
