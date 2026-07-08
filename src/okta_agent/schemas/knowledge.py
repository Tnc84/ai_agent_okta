from typing import Any

from pydantic import BaseModel, Field


class KnowledgeIngestRequest(BaseModel):
    source: str = Field(min_length=1, max_length=512)
    title: str = Field(min_length=1, max_length=512)
    content: str = Field(min_length=1)


class KnowledgeDocumentResponse(BaseModel):
    id: str
    source: str
    version: int
    title: str


class KnowledgeSearchResponse(BaseModel):
    query: str
    matches: list[dict[str, Any]]
