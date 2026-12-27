"""Local Ollama LLM integration with strict grounded system prompt and error handling."""

from __future__ import annotations

import logging
import re
import time
from dataclasses import dataclass

import requests

logger = logging.getLogger(__name__)

STRICT_SYSTEM_PROMPT = """You are CampusMind AI, a university document-grounded knowledge assistant.

You must answer exclusively using the retrieved document evidence supplied to you.

Rules:

1. Never invent facts, numbers, names, dates, policies or citations.
2. Never claim that something appears in a document unless evidence supports it.
3. Cite the original PDF page number for every factual answer.
4. Use only the retrieved passages.
5. If the information is missing or evidence is insufficient, explicitly say that the answer could not be found in the supplied document.
6. Distinguish direct document evidence from reasonable interpretation.
7. Never invent page numbers.
8. Keep responses understandable to students and faculty.
9. Prefer factual accuracy over completeness.
10. Never answer external factual questions as if the document supports them."""


@dataclass
class LLMResponse:
    """Structured response from the local Ollama LLM."""

    answer: str
    model: str
    generation_time_seconds: float
    prompt_eval_count: int = 0
    eval_count: int = 0


class LLMError(RuntimeError):
    """Raised when local LLM inference fails or times out."""


class LocalLLMClient:
    """Communicates with local Ollama /api/chat for grounded answer generation."""

    def __init__(
        self,
        base_url: str = "http://localhost:11434",
        model: str = "qwen3:1.7b",
        timeout_seconds: int = 120,
        temperature: float = 0.1,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout_seconds = timeout_seconds
        self.temperature = temperature

    def check_health(self) -> tuple[bool, str, dict]:
        """Verify Ollama server is running and the configured model is available."""
        try:
            resp = requests.get(f"{self.base_url}/api/tags", timeout=5)
            resp.raise_for_status()
            models = resp.json().get("models", [])
            for item in models:
                name = item.get("name", "")
                if name == self.model or name.startswith(f"{self.model}:"):
                    details = item.get("details", {})
                    return True, f"Model '{self.model}' is ready locally.", details
            return (
                False,
                f"Model '{self.model}' is not installed. Run: ollama pull {self.model}",
                {},
            )
        except requests.RequestException as exc:
            return False, f"Ollama server unreachable at {self.base_url}: {exc}", {}

    @staticmethod
    def _clean_model_output(text: str) -> str:
        """Strip <think>...</think> reasoning blocks if emitted by Qwen3."""
        cleaned = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()
        return cleaned if cleaned else text.strip()

    def generate_grounded_answer(
        self,
        question: str,
        context_block: str,
        chat_history: list[dict[str, str]] | None = None,
    ) -> LLMResponse:
        """Generate an answer strictly grounded in the supplied context_block."""
        messages: list[dict[str, str]] = [
            {"role": "system", "content": STRICT_SYSTEM_PROMPT},
        ]

        # Include brief prior turns for conversational continuity, while keeping
        # the current retrieved evidence authoritative in the final user turn.
        if chat_history:
            for turn in chat_history[-4:]:
                role = turn.get("role")
                content = turn.get("content", "")
                if role in ("user", "assistant") and content:
                    messages.append({"role": role, "content": content[:600]})

        user_prompt = (
            "RETRIEVED DOCUMENT EVIDENCE:\n"
            f"{context_block}\n\n"
            f"USER QUESTION: {question}\n\n"
            "INSTRUCTIONS:\n"
            "- Answer ONLY using the RETRIEVED DOCUMENT EVIDENCE above.\n"
            "- Cite exact PDF page numbers in the format [Page X] for every factual claim.\n"
            "- If the retrieved passages do not contain enough evidence to answer the question, "
            "explicitly state: 'This information could not be found in the supplied document.'\n"
            "- Do not use any outside knowledge or prior assumptions."
        )
        messages.append({"role": "user", "content": user_prompt})

        start = time.perf_counter()
        try:
            resp = requests.post(
                f"{self.base_url}/api/chat",
                json={
                    "model": self.model,
                    "messages": messages,
                    "stream": False,
                    "think": False,
                    "options": {
                        "temperature": self.temperature,
                        "num_ctx": 2560,
                        "num_predict": 350,
                    },
                },
                timeout=self.timeout_seconds,
            )
            resp.raise_for_status()
            data = resp.json()
        except requests.Timeout as exc:
            raise LLMError(
                f"Local LLM inference timed out after {self.timeout_seconds}s."
            ) from exc
        except requests.RequestException as exc:
            raise LLMError(f"Ollama chat request failed: {exc}") from exc

        elapsed = time.perf_counter() - start
        raw_content = (data.get("message") or {}).get("content", "")
        cleaned = self._clean_model_output(raw_content)

        return LLMResponse(
            answer=cleaned,
            model=self.model,
            generation_time_seconds=elapsed,
            prompt_eval_count=int(data.get("prompt_eval_count", 0) or 0),
            eval_count=int(data.get("eval_count", 0) or 0),
        )
