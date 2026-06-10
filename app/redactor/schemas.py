from pydantic import BaseModel, Field
from typing import List, Optional, Dict
from app.engine.schemas import DetectionSchema, StatsSchema

class RedactRequestSchema(BaseModel):
    """Schema for a single text redaction request."""
    text: str = Field(..., description="The unstructured text to scan and redact")
    entities: Optional[List[str]] = Field(default=None, description="Optional list of entity types to scan. If omitted, scans for all.")
    language: str = Field(default="en", description="Language of the text")

class RedactResultSchema(BaseModel):
    """Schema for a single text redaction response."""
    redacted_text: str = Field(..., description="The redacted text with placeholders")
    detections: List[DetectionSchema] = Field(..., description="List of detected entities")
    stats: StatsSchema = Field(..., description="Processing stats")

class BatchRedactItemSchema(BaseModel):
    """Schema for an individual item in a batch redaction request."""
    text: str = Field(..., description="The unstructured text to scan and redact")
    entities: Optional[List[str]] = Field(default=None, description="Optional list of entity types to scan. If omitted, scans for all.")
    language: str = Field(default="en", description="Language of the text")

class BatchRedactRequestSchema(BaseModel):
    """Schema for a batch redaction request."""
    items: List[BatchRedactItemSchema] = Field(..., description="List of items to redact")

class BatchRedactItemResultSchema(BaseModel):
    """Schema for an individual item in a batch redaction response."""
    index: int = Field(..., description="Index of the item in the input batch")
    redacted_text: str = Field(..., description="The redacted text with placeholders")
    detections: List[DetectionSchema] = Field(..., description="List of detected entities")
    stats: StatsSchema = Field(..., description="Processing stats")

class BatchStatsSchema(BaseModel):
    """Schema for batch-level processing statistics."""
    total_items: int = Field(..., description="Total items in the batch")
    total_detections: int = Field(..., description="Total detections across all items")
    processing_ms: int = Field(..., description="Total processing time in milliseconds")

class BatchRedactResultSchema(BaseModel):
    """Schema for a batch redaction response."""
    results: List[BatchRedactItemResultSchema] = Field(..., description="List of redacted results")
    batch_stats: BatchStatsSchema = Field(..., description="Batch level stats")

class VerifyRequestSchema(BaseModel):
    """Schema for a redaction verification request."""
    original_text: str = Field(..., description="The original unredacted text")
    redacted_text: str = Field(..., description="The redacted text to verify")

class VerifyResultSchema(BaseModel):
    """Schema for a redaction verification response."""
    missed_detections: List[DetectionSchema] = Field(..., description="List of detected entities that were not redacted")
    is_clean: bool = Field(..., description="Whether the redacted text is clean of PII")
    missed_count: int = Field(..., description="Count of missed detections")
