"""Provider factory for AI provider selection."""

from typing import Optional
from app.providers.base import AcademicAIProvider
from app.providers.adaption import AdaptionProvider
from app.providers.nvidia import NvidiaProvider
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

_provider: Optional[AcademicAIProvider] = None

# NVIDIA NIM is the working, verified provider for this deployment.
# The Adaption adapter is retained for when its endpoint is reachable again —
# switch the default back to "adaption" then.
_current_provider_name: str = "nvidia"


def get_provider() -> AcademicAIProvider:
    global _provider, _current_provider_name
    if _provider is None:
        _provider = _create_provider(_current_provider_name)
    return _provider


def _create_provider(name: str) -> AcademicAIProvider:
    if name == "adaption":
        return AdaptionProvider()
    elif name == "nvidia":
        return NvidiaProvider()
    else:
        raise ValueError(f"Unknown provider: {name}")


async def switch_to_nvidia() -> AcademicAIProvider:
    global _provider, _current_provider_name
    logger.info("Switching to NVIDIA AI provider")
    if _provider:
        await _provider.close()
    _current_provider_name = "nvidia"
    _provider = NvidiaProvider()
    return _provider


async def switch_to_adaption() -> AcademicAIProvider:
    global _provider, _current_provider_name
    logger.info("Switching to Adaption AI provider")
    if _provider:
        await _provider.close()
    _current_provider_name = "adaption"
    _provider = AdaptionProvider()
    return _provider


def get_current_provider_name() -> str:
    return _current_provider_name


async def test_provider(name: str) -> dict:
    """Test if a provider's API key is working."""
    try:
        provider = _create_provider(name)
        test_result = await provider.answer_from_context(
            question="Test",
            context="This is a test context.",
            language="en"
        )
        await provider.close()
        return {"provider": name, "status": "working", "result": test_result}
    except Exception as e:
        return {"provider": name, "status": "failed", "error": str(e)}