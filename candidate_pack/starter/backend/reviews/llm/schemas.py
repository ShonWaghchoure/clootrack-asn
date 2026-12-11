"""Structured classification payloads validated with Pydantic."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

SentimentLiteral = Literal["positive", "negative", "neutral"]
ALLOWED_SENTIMENTS = frozenset({"positive", "negative", "neutral"})


class LabelOut(BaseModel):
    theme: str = Field(min_length=1, max_length=128)
    sub_theme: str = Field(default="", max_length=128)
    sentiment: SentimentLiteral

    @field_validator("theme", "sub_theme", mode="before")
    @classmethod
    def strip_strings(cls, value: object) -> object:
        if isinstance(value, str):
            return " ".join(value.split()).strip()
        return value

    @field_validator("sentiment", mode="before")
    @classmethod
    def normalize_sentiment(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip().lower()
        return value

    @model_validator(mode="after")
    def reject_none_as_ordinary_theme(self) -> LabelOut:
        if self.theme.upper() == "NONE":
            raise ValueError("Use an empty labels list for unclassifiable reviews, not theme NONE")
        if not self.theme:
            raise ValueError("theme must be non-empty")
        if self.sub_theme.upper() == "NONE":
            raise ValueError("Use an empty sub_theme for no sub-topic, not sub_theme NONE")
        return self


class ReviewLabelsOut(BaseModel):
    review_id: str = Field(min_length=1, max_length=64)
    labels: list[LabelOut] = Field(default_factory=list)

    @field_validator("review_id", mode="before")
    @classmethod
    def strip_review_id(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip()
        return value


class BatchClassificationOut(BaseModel):
    results: list[ReviewLabelsOut]

    @model_validator(mode="after")
    def require_results(self) -> BatchClassificationOut:
        if self.results is None:
            raise ValueError("results is required")
        return self


def parse_batch_payload(data: object) -> BatchClassificationOut:
    """Validate provider JSON into BatchClassificationOut."""
    return BatchClassificationOut.model_validate(data)
