"""Agent package for the NDR Rescue conversation engine."""

from .llm import (  # noqa: F401
    LLMProvider,
    LLMResult,
    StubProvider,
    get_llm_provider,
    register_provider,
    detect_language_stub,
)

__all__ = [
    "LLMProvider",
    "LLMResult",
    "StubProvider",
    "get_llm_provider",
    "register_provider",
    "detect_language_stub",
]
