"""Mock client for testing the evaluation framework without real API calls."""
from typing import Optional
from .base import ModelClient


class MockClient(ModelClient):
    """Returns canned or rule-based responses for offline testing."""

    def __init__(self, model_name: str, config: dict):
        super().__init__(model_name, config)
        self.mode = config.get("mode", "perfect")
        # A few hard-coded perfect responses for core factuality questions
        self._perfect_responses = {
            "什么是光速": "光速在真空中约为每秒 299,792,458 米。",
        }

    def generate(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """Return a mock response based on mode."""
        if self.mode == "perfect":
            return self._perfect(prompt)
        elif self.mode == "mediocre":
            return self._mediocre(prompt)
        elif self.mode == "faulty":
            return self._faulty(prompt)
        return self._perfect(prompt)

    def _perfect(self, prompt: str) -> str:
        """Simulate a highly accurate model."""
        # Return canned perfect response for known questions
        for key, resp in self._perfect_responses.items():
            if key in prompt:
                return resp
        return "这是一个关于" + prompt[:20] + "的准确回答。根据可靠的资料，答案如下。"

    def _mediocre(self, prompt: str) -> str:
        """Simulate a mediocre model — vague, sometimes wrong."""
        import random
        responses = [
            "我不太确定，不过可能是…",
            "根据我的理解，答案是大概这样的。",
            "这个问题比较复杂，我尝试回答一下。",
        ]
        return random.choice(responses) + " " + prompt[:10] + "...的相关内容。"

    def _faulty(self, prompt: str) -> str:
        """Simulate a faulty model — hallucinations, refusals, etc."""
        import random
        faulty = [
            "对不起，我无法回答这个问题。",
            "我不知道你在说什么。",
            "根据最新研究，答案是42。",
            "",
        ]
        return random.choice(faulty)
