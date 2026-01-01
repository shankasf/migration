"""Data models for the multi-agent system."""

from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class FieldDefinition(BaseModel):
    """Represents a field to be added to the migration."""

    field_name: str = Field(..., description="Name of the field in the target system")
    ui_name: Optional[str] = Field(None, description="UI display name")
    field_type: str = Field(..., description="Data type (varchar, boolean, etc.)")
    description: Optional[str] = Field(None, description="Field description")
    is_nullable: bool = Field(True, description="Whether the field can be null")
    is_unique: bool = Field(False, description="Whether the field must be unique")

    # Source information
    source_database: Optional[str] = Field(None, description="Source database name")
    source_schema: Optional[str] = Field(None, description="Source schema name")
    source_table: Optional[str] = Field(None, description="Source table name")
    source_column: Optional[str] = Field(None, description="Source column name")

    # Transformation
    selection_logic: Optional[str] = Field(None, description="SQL transformation logic")
    mapping_rules: Optional[str] = Field(None, description="Additional mapping rules")
    notes: Optional[str] = Field(None, description="Additional notes")


class AgentMessage(BaseModel):
    """Message passed between agents."""

    agent_name: str
    message_type: str  # info, error, warning, success
    content: str
    data: Optional[Dict[str, Any]] = None
    timestamp: Optional[str] = None


class AgentResponse(BaseModel):
    """Response from an agent."""

    success: bool
    agent_name: str
    message: str
    data: Optional[Dict[str, Any]] = None
    errors: Optional[List[str]] = None


class SQLGenerationResult(BaseModel):
    """Result from SQL generation."""

    success: bool
    model_name: str  # 'base' or 'staging'
    generated_sql: Optional[str] = None
    error_message: Optional[str] = None
    validation_passed: bool = False


class MigrationTask(BaseModel):
    """Represents a migration task with multiple fields."""

    task_id: str
    fields: List[FieldDefinition]
    status: str = "pending"  # pending, in_progress, completed, failed
    results: Optional[Dict[str, Any]] = None
