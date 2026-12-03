from typing import List, Literal, Optional
from pydantic import BaseModel, Field

class AskRequest(BaseModel):
    query: str = Field(..., min_length=2, example="kailangan ng tatay ko ng dialysis")
    lang: Literal["en", "tl"] = "en"
    eligible_program_ids: Optional[List[str]] = None
    barangay: Optional[str] = None
    top_k: int = Field(default=3, ge=1, le=5)

class ProgramMatch(BaseModel):
    id: str
    name: str
    score: float
    summary: str
    required_documents: List[str]
    office_name: str

class AskResponse(BaseModel):
    reply: str
    matches: List[ProgramMatch]

class FacilityRequest(BaseModel):
    lat: float = Field(..., example=13.7565)   # Batangas City center
    lon: float = Field(..., example=121.0583)
    amenity_type: Optional[str] = Field(default=None, example="hospital")
    top_k: int = Field(default=5, ge=1, le=20)

class FacilityItem(BaseModel):
    name: str
    amenity: str
    distance_km: float
    lat: float
    lon: float
    address: str

class FacilityResponse(BaseModel):
    facilities: List[FacilityItem]