"""NVIDIA NIM AI provider implementation (fallback)."""

from app.providers.jsonutil import dumps as jdumps, loads as jloads
import httpx
from typing import Any

from app.providers.base import AcademicAIProvider
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class NvidiaProvider(AcademicAIProvider):
    def __init__(self):
        self.api_key = settings.nvidia_api_key
        self.base_url = "https://integrate.api.nvidia.com/v1"
        self.model = settings.nvidia_model
        self.client = httpx.AsyncClient(timeout=60.0)

    @property
    def provider_name(self) -> str:
        return "nvidia"

    async def _call_nvidia(self, messages: list[dict], response_format: dict = None) -> dict:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.2,
            "top_p": 0.95,
            "max_tokens": 4096,
            "stream": False,
            "chat_template_kwargs": {"enable_thinking": False},
        }
        if response_format:
            payload["response_format"] = response_format

        response = await self.client.post(
            f"{self.base_url}/chat/completions",
            headers=headers,
            json=payload,
        )
        response.raise_for_status()
        return response.json()

    async def extract_academic_data(
        self, text: str, page_metadata: list[dict]
    ) -> dict[str, Any]:
        system_prompt = """You are an academic data extraction specialist. Extract structured data from syllabus documents.
Return ONLY valid JSON matching the specified schema. No markdown, no explanations."""

        user_prompt = f"""Extract the following from this syllabus text:

TEXT:
{text}

PAGE METADATA:
{jdumps(page_metadata)}

Return JSON with this exact structure:
{{
  "subject": {{"name": "string", "code": "string|null"}},
  "units": [
    {{
      "name": "string",
      "topics": [
        {{"name": "string", "source_pages": [int], "needs_review": bool}}
      ]
    }}
  ],
  "events": [
    {{"title": "string", "date": "YYYY-MM-DD|null", "type": "exam|assignment|holiday|other", "source_pages": [int], "confidence": float}}
  ],
  "uncertainties": ["string"]
}}"""

        try:
            result = await self._call_nvidia([
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ])
            content = result["choices"][0]["message"]["content"]
            return jloads(content)
        except Exception as e:
            logger.error(f"NVIDIA extraction failed: {e}")
            raise

    async def answer_from_context(
        self, question: str, context: str, language: str | None = None
    ) -> dict[str, Any]:
        system_prompt = """You are a grounded study assistant. Answer ONLY using the provided context.
Cite sources as [p.X] where X is the page number. If context is insufficient, say so.
Return ONLY valid JSON."""

        lang_instruction = ""
        if language:
            lang_instruction = f"\nAnswer in {language} (the user asked in {language})."

        user_prompt = f"""CONTEXT (each block starts with "[Document <id>, Page <n>]"):
{context}

QUESTION: {question}{lang_instruction}

Return JSON:
{{
  "answer": "string",
  "citations": [{{"document_id": "string", "page": int}}],
  "insufficient_context": bool
}}

Rules:
- Cite only pages that actually appear in the context, using the exact
  document id and page number printed in their "[Document ..., Page ...]" tag.
- If the context does not contain the answer, set insufficient_context to true
  and say so in the answer.
- Never invent a document id, page number, or quotation.
"""

        try:
            result = await self._call_nvidia([
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ])
            content = result["choices"][0]["message"]["content"]
            return jloads(content)
        except Exception as e:
            logger.error(f"NVIDIA answer failed: {e}")
            raise

    async def propose_study_plan(self, constraints: dict[str, Any]) -> dict[str, Any]:
        system_prompt = """You are a study planner. Propose a weekly plan within the given constraints.
Return ONLY valid JSON."""

        user_prompt = f"""CONSTRAINTS:
{jdumps(constraints, indent=2)}

Return JSON:
{{
  "tasks": [
    {{
      "subject": "string",
      "topic": "string",
      "start": "YYYY-MM-DDTHH:MM:SS",
      "end": "YYYY-MM-DDTHH:MM:SS",
      "duration_hours": float,
      "priority": int,
      "reason": "string"
    }}
  ]
}}"""

        try:
            result = await self._call_nvidia([
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ])
            content = result["choices"][0]["message"]["content"]
            return jloads(content)
        except Exception as e:
            logger.error(f"NVIDIA plan proposal failed: {e}")
            raise

    async def parse_notice(
        self, text: str, known_events: list[dict]
    ) -> dict[str, Any]:
        system_prompt = """You are a notice parser for academic schedule changes.
Extract candidate changes from the notice text. Match against known events.
Return ONLY valid JSON."""

        user_prompt = f"""NOTICE TEXT:
{text}

KNOWN EVENTS:
{jdumps(known_events)}

Return JSON:
{{
  "changes": [
    {{
      "type": "reschedule|cancel|new_event|syllabus_change",
      "subject_hint": "string",
      "event_hint": "string",
      "old_date": "YYYY-MM-DD|null",
      "new_date": "YYYY-MM-DD|null",
      "confidence": float,
      "source_quote": "string"
    }}
  ],
  "uncertainties": ["string"]
}}"""

        try:
            result = await self._call_nvidia([
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ])
            content = result["choices"][0]["message"]["content"]
            return jloads(content)
        except Exception as e:
            logger.error(f"NVIDIA notice parsing failed: {e}")
            raise

    async def map_questions_to_topics(
        self, questions: list[dict], topics: list[dict]
    ) -> dict[str, Any]:
        system_prompt = """Map past paper questions to syllabus topics.
Return ONLY valid JSON."""

        user_prompt = f"""QUESTIONS:
{jdumps(questions)}

TOPICS:
{jdumps(topics)}

Return JSON:
{{
  "mappings": [
    {{
      "question_id": "string",
      "topic_id": "string",
      "confidence": float,
      "reasoning": "string"
    }}
  ]
}}"""

        try:
            result = await self._call_nvidia([
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ])
            content = result["choices"][0]["message"]["content"]
            return jloads(content)
        except Exception as e:
            logger.error(f"NVIDIA question mapping failed: {e}")
            raise

    async def close(self):
        await self.client.aclose()