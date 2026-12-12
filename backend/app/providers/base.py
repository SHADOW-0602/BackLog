"""AI Provider abstraction layer."""

from abc import ABC, abstractmethod
from typing import Any


class AcademicAIProvider(ABC):
    """Abstract base class for AI providers used by Backlog."""

    @abstractmethod
    async def extract_academic_data(
        self, text: str, page_metadata: list[dict]
    ) -> dict[str, Any]:
        """Extract structured academic data from syllabus text."""
        pass

    @abstractmethod
    async def answer_from_context(
        self, question: str, context: str, language: str | None = None
    ) -> dict[str, Any]:
        """Answer a question using provided context with citations."""
        pass

    @abstractmethod
    async def propose_study_plan(self, constraints: dict[str, Any]) -> dict[str, Any]:
        """Propose a study plan within given constraints."""
        pass

    @abstractmethod
    async def parse_notice(
        self, text: str, known_events: list[dict]
    ) -> dict[str, Any]:
        """Parse a notice into candidate changes against known events."""
        pass

    @abstractmethod
    async def map_questions_to_topics(
        self, questions: list[dict], topics: list[dict]
    ) -> dict[str, Any]:
        """Map past paper questions to syllabus topics."""
        pass

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Return the provider identifier."""
        pass