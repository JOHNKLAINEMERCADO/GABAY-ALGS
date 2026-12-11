from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    query: str = Field(..., min_length=2)
    lang: Literal["en", "tl"] = "en"
    eligible_program_ids: Optional[List[int]] = None
    top_k: int = Field(default=3, ge=1, le=5)


class ProgramMatch(BaseModel):
    id: int
    name: str
    score: float
    summary: str
    required_documents: List[str]
    office_name: str
    has_facility_list: bool = False
    facility_program_tag: Optional[str] = None


class AskResponse(BaseModel):
    reply: str
    matches: List[ProgramMatch]


class FacilityRequest(BaseModel):
    lat: float = Field(..., example=13.7565)   # Batangas City center
    lon: float = Field(..., example=121.0583)
    amenity_type: Optional[str] = Field(default=None, example="hospital")
    program: Optional[str] = Field(default=None, example="PhilHealth GAMOT")
    top_k: int = Field(default=5, ge=1, le=20)


class FacilityItem(BaseModel):
    name: str
    amenity: str
    distance_km: float
    lat: float
    lon: float
    address: str
    hospital_level: Optional[str] = None
    supported_programs: List[str] = Field(default_factory=list)
    accredited_services: List[str] = Field(default_factory=list)


class FacilityResponse(BaseModel):
    facilities: List[FacilityItem]