import re
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


def slugify(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-")


class Source(BaseModel):
    title: str
    url: str
    publisher: str | None = None
    date: str | None = None


class StatCard(BaseModel):
    value: str
    label: str
    source_index: int


class ChartSpec(BaseModel):
    title: str
    chart_type: Literal["bar", "line", "pie", "donut"]
    x: list[str]
    y: list[float]
    y_label: str | None = None
    source_index: int


class Section(BaseModel):
    heading: str
    body_markdown: str
    stat_cards: list[StatCard] = Field(default_factory=list)
    charts: list[ChartSpec] = Field(default_factory=list)


class ResearchBundle(BaseModel):
    topic: str
    slug: str
    generated_at: datetime
    headline: str
    deck: str
    tldr_bullets: list[str]
    sections: list[Section]
    key_quote: str | None = None
    sources: list[Source]
