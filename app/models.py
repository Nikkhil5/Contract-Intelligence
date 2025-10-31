from sqlalchemy import Column, Integer, String, Text, DateTime, JSON
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime
from pydantic import BaseModel
from typing import List, Dict

# Base class for SQLAlchemy models
Base = declarative_base()

# SQLAlchemy model: represents a stored contract in the database
class ContractDoc(Base):
    __tablename__ = "contracts"

    id = Column(Integer, primary_key=True, index=True)  # Internal DB ID
    document_id = Column(String, unique=True, index=True)  # Public-facing document ID
    filename = Column(String)  # Original filename of uploaded file
    text = Column(Text)  # Full extracted text from contract
    fields = Column(JSON)  # Extracted structured fields (from LLM)
    audit = Column(JSON)  # Audit findings (from LLM)
    created_at = Column(DateTime, default=datetime.utcnow)  # Timestamp when contract was uploaded
    last_prompt_type = Column(String, default="")  # Type of last LLM query (extract / audit / ask)
    last_prompt_text = Column(Text, default="")  # The actual prompt or question sent
    last_prompt_time = Column(DateTime)  # When the last query was made
    response_time_ms = Column(Integer)  # Response time for the last LLM call in milliseconds


# Response schema returned by /extract endpoint
class ExtractFieldsResponse(BaseModel):
    parties: List[str]
    effective_date: str
    term: str
    governing_law: str
    payment_terms: str
    termination: str
    auto_renewal: str
    confidentiality: str
    indemnity: str
    liability_cap: str
    signatories: List[Dict[str, str]]  # Each signatory may have a name and role


# Citation schema for referencing parts of a document
class Citation(BaseModel):
    document_id: str
    page: int
    char_range: List[int]  # Character start and end positions


# Input schema for /ask endpoint
class AskRequest(BaseModel):
    document_id: str
    question: str  # User’s natural language question


# Output schema for /ask endpoint
class AskResponse(BaseModel):
    answer: str  # LLM-generated answer
    citations: List[Citation]  # References where the answer came from


# Input schema for /extract and /audit endpoints
class DocIdRequest(BaseModel):
    document_id: str


# Output schema for /audit endpoint
class AuditFinding(BaseModel):
    finding: str  # Description of the issue or risk
    severity: str  # Risk level (e.g., Low / Medium / High)
    evidence_span: str  # Text snippet or evidence supporting the finding
