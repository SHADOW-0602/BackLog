"""Adaption AI provider implementation."""

import json
import httpx
from typing import Any

from app.providers.base import AcademicAIProvider
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class AdaptionProvider(AcademicAIProvider):
    def __init__(self):
        self.api_key = settings.adaption_api_key
        self.base_url = settings.adaption_base_url.rstrip("/")
        self.model = settings.adaption_model
        self.client = httpx.AsyncClient(timeout=60.0)

    @property
    def provider_name(self) -> str:
        return "adaption"

    async def _call_adaption(self, messages: list[dict], response_format: dict = None) -> dict:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.1,
        }
        if response_format:
            payload["response_format"] = response_format

        response = await self.client.post(
            f"{self.base_url}/v1/chat/completions",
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
{json.dumps(page_metadata)}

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
            result = await self._call_adaption([
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ])
            content = result["choices"][0]["message"]["content"]
            return json.loads(content)
        except Exception as e:
            logger.error(f"Adaption extraction failed: {e}")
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

Cite only pages that actually appear in the context, using the exact
document id and page number printed in their tag. Never invent either.
"""

        try:
            result = await self._call_adaption([
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ])
            content = result["choices"][0]["message"]["content"]
            return json.loads(content)
        except Exception as e:
            logger.error(f"Adaption answer failed: {e}")
            raise

    async def propose_study_plan(self, constraints: dict[str, Any]) -> dict[str, Any]:
        system_prompt = """You are a study planner. Propose a weekly plan within the given constraints.
Return ONLY valid JSON."""

        user_prompt = f"""CONSTRAINTS:
{json.dumps(constraints, indent=2)}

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
            result = await self._call_adaption([
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ])
            content = result["choices"][0]["message"]["content"]
            return json.loads(content)
        except Exception as e:
            logger.error(f"Adaption plan proposal failed: {e}")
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
{json.dumps(known_events)}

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
            result = await self._call_adaption([
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ])
            content = result["choices"][0]["message"]["content"]
            return json.loads(content)
        except Exception as e:
            logger.error(f"Adaption notice parsing failed: {e}")
            raise

    async def map_questions_to_topics(
        self, questions: list[dict], topics: list[dict]
    ) -> dict[str, Any]:
        system_prompt = """Map past paper questions to syllabus topics.
Return ONLY valid JSON."""

        user_prompt = f"""QUESTIONS:
{json.dumps(questions)}

TOPICS:
{json.dumps(topics)}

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
            result = await self._call_adaption([
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ])
            content = result["choices"][0]["message"]["content"]
            return json.loads(content)
        except Exception as e:
            logger.error(f"Adaption question mapping failed: {e}")
            raise

    async def close(self):
        await self.client.aclose()