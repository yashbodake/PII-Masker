from pydantic import BaseModel, Field
from typing import List, Optional, Dict

class AnalyzeRequestSchema(BaseModel):
    text: str = Field(..., description="The unstructured text to scan for PII")
    entities: Optional[List[str]] = Field(default=None, description="Optional list of entity types to scan. If omitted, scans for all.")
    language: str = Field(default="en", description="Language of the text")

class DetectionSchema(BaseModel):
    entity_type: str
    start: int
    end: int
    score: float
    matched_text: Optional[str] = None

class StatsSchema(BaseModel):
    total_detections: int
    entity_counts: Dict[str, int]
    processing_ms: int

class AnalyzeResponseSchema(BaseModel):
    detections: List[DetectionSchema]
    stats: StatsSchema

class EntityCatalogItemSchema(BaseModel):
    entity_type: str
    description: str
    method: str

class EntityCatalogGroupsSchema(BaseModel):
    standard_pii: List[EntityCatalogItemSchema]
    security: List[EntityCatalogItemSchema]
    financial_india: List[EntityCatalogItemSchema]

class EntitiesResponseSchema(BaseModel):
    groups: EntityCatalogGroupsSchema
    total: int

class HealthResponseSchema(BaseModel):
    status: str
    engine_ready: bool
    spacy_model: Optional[str] = None
    total_recognizers: Optional[int] = None
    custom_recognizers: Optional[int] = None
    uptime_seconds: Optional[int] = None
    error: Optional[str] = None
