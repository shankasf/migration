"""Template Parser Agent - Parses Excel template files to extract field requirements."""

import pandas as pd
from typing import Dict, Any, List
from pathlib import Path
from agents.base_agent import BaseAgent
from utils.models import AgentResponse, FieldDefinition


class TemplateParserAgent(BaseAgent):
    """Parses template Excel files to understand field requirements."""

    def __init__(self, *args, template_path: str = None, sheet_name: str = None, **kwargs):
        super().__init__("TemplateParser", *args, **kwargs)
        self.template_path = Path(template_path) if template_path else None
        self.sheet_name = sheet_name or "Additionalinfo_22072025"

    def process(self, input_data: Dict[str, Any]) -> AgentResponse:
        """
        Parse template file and extract field definitions.

        Args:
            input_data: {
                "field_names": List[str] - List of field names to parse,
                "template_path": str (optional) - Override template path
            }

        Returns:
            AgentResponse with parsed field definitions
        """
        self.log_start("Parsing template file for field definitions")

        try:
            field_names = input_data.get("field_names", [])
            template_path = input_data.get("template_path", self.template_path)

            if not template_path or not Path(template_path).exists():
                return self._create_response(
                    success=False,
                    message="Template file not found",
                    errors=[f"Template path does not exist: {template_path}"]
                )

            # Read the Excel file
            df = pd.read_excel(template_path, sheet_name=self.sheet_name)

            # Parse field definitions
            field_definitions = []
            for field_name in field_names:
                field_def = self._parse_field_from_template(df, field_name)
                if field_def:
                    field_definitions.append(field_def)

            if not field_definitions:
                return self._create_response(
                    success=False,
                    message="No field definitions found in template",
                    errors=[f"Fields not found: {field_names}"]
                )

            self.log_complete(f"Parsed {len(field_definitions)} field(s) from template")

            return self._create_response(
                success=True,
                message=f"Successfully parsed {len(field_definitions)} field definition(s)",
                data={
                    "field_definitions": [fd.model_dump() for fd in field_definitions],
                    "source_file": str(template_path)
                }
            )

        except Exception as e:
            self.log_error(f"Failed to parse template: {str(e)}")
            return self._create_response(
                success=False,
                message=f"Template parsing failed: {str(e)}",
                errors=[str(e)]
            )

    def _parse_field_from_template(
        self,
        df: pd.DataFrame,
        field_name: str
    ) -> FieldDefinition:
        """Parse a single field definition from the template DataFrame."""

        # Try different column name variations
        possible_field_columns = ['field name', 'field_name', 'fieldname', 'Field Name']

        field_col = None
        for col in possible_field_columns:
            if col in df.columns:
                field_col = col
                break

        if not field_col:
            self.logger.warning(f"Could not find field name column in template")
            return None

        # Find the row for this field (case-insensitive)
        mask = df[field_col].astype(str).str.lower() == field_name.lower()
        rows = df[mask]

        if rows.empty:
            # Try partial match
            mask = df[field_col].astype(str).str.lower().str.contains(field_name.lower(), na=False)
            rows = df[mask]

        if rows.empty:
            self.logger.warning(f"Field '{field_name}' not found in template")
            return None

        row = rows.iloc[0]

        # Extract field information
        return FieldDefinition(
            field_name=str(row.get(field_col, field_name)),
            ui_name=str(row.get('ui name', row.get('ui_name', ''))),
            field_type=str(row.get('field type', row.get('field_type', 'varchar(100)'))),
            description=str(row.get('description', '')),
            is_nullable=self._parse_nullable(row.get('Is_nullable', row.get('is_nullable', True))),
            is_unique=self._parse_boolean(row.get('is unique', row.get('is_unique', False)))
        )

    def _parse_boolean(self, value: Any) -> bool:
        """Parse various boolean representations."""
        if pd.isna(value):
            return False
        if isinstance(value, bool):
            return value
        if isinstance(value, (int, float)):
            return bool(value)
        if isinstance(value, str):
            return value.lower() in ('true', 'yes', '1', 't', 'y')
        return False

    def _parse_nullable(self, value: Any) -> bool:
        """Parse nullable field (True/False or variations)."""
        if pd.isna(value):
            return True  # Default to nullable
        return self._parse_boolean(value)
