"""Mapping Analyzer Agent - Analyzes mapping documents to extract transformation rules."""

import pandas as pd
from typing import Dict, Any, List
from pathlib import Path
from agents.base_agent import BaseAgent
from utils.models import AgentResponse, FieldDefinition


class MappingAnalyzerAgent(BaseAgent):
    """Analyzes mapping documents to understand source-to-target transformations."""

    def __init__(self, *args, mapping_path: str = None, sheet_name: str = None, **kwargs):
        super().__init__("MappingAnalyzer", *args, **kwargs)
        self.mapping_path = Path(mapping_path) if mapping_path else None
        self.sheet_name = sheet_name or "Additional information-1July24"

    def process(self, input_data: Dict[str, Any]) -> AgentResponse:
        """
        Analyze mapping document and extract transformation rules.

        Args:
            input_data: {
                "field_definitions": List[FieldDefinition] - Field definitions to enrich,
                "mapping_path": str (optional) - Override mapping path
            }

        Returns:
            AgentResponse with enriched field definitions including mapping info
        """
        self.log_start("Analyzing mapping document for transformation rules")

        try:
            field_definitions = input_data.get("field_definitions", [])
            mapping_path = input_data.get("mapping_path", self.mapping_path)

            if not mapping_path or not Path(mapping_path).exists():
                return self._create_response(
                    success=False,
                    message="Mapping file not found",
                    errors=[f"Mapping path does not exist: {mapping_path}"]
                )

            # Read the Excel file - try multiple sheets
            try:
                df = pd.read_excel(mapping_path, sheet_name=self.sheet_name)
            except:
                # Try alternative sheet name
                df = pd.read_excel(mapping_path, sheet_name="Additionalinfo_22072025")

            # Enrich each field definition with mapping information
            enriched_definitions = []
            for field_def_dict in field_definitions:
                # Convert dict to FieldDefinition if needed
                if isinstance(field_def_dict, dict):
                    field_def = FieldDefinition(**field_def_dict)
                else:
                    field_def = field_def_dict

                enriched_def = self._enrich_with_mapping(df, field_def)
                enriched_definitions.append(enriched_def)

            self.log_complete(f"Enriched {len(enriched_definitions)} field(s) with mapping data")

            return self._create_response(
                success=True,
                message=f"Successfully analyzed mapping for {len(enriched_definitions)} field(s)",
                data={
                    "enriched_definitions": [ed.model_dump() for ed in enriched_definitions],
                    "source_file": str(mapping_path)
                }
            )

        except Exception as e:
            self.log_error(f"Failed to analyze mapping: {str(e)}")
            return self._create_response(
                success=False,
                message=f"Mapping analysis failed: {str(e)}",
                errors=[str(e)]
            )

    def _enrich_with_mapping(
        self,
        df: pd.DataFrame,
        field_def: FieldDefinition
    ) -> FieldDefinition:
        """Enrich a field definition with mapping information."""

        # Find column with field names
        possible_field_columns = ['field_name', 'field name', 'fieldname', 'Field Name']
        field_col = None
        for col in df.columns:
            if col in possible_field_columns or 'field' in col.lower():
                field_col = col
                break

        if not field_col:
            self.logger.warning("Could not find field name column in mapping")
            return field_def

        # Find the row for this field (case-insensitive, try various formats)
        field_name_lower = field_def.field_name.lower()

        # Try exact match
        mask = df[field_col].astype(str).str.lower() == field_name_lower
        rows = df[mask]

        # Try with underscores replaced with spaces
        if rows.empty:
            alt_name = field_name_lower.replace('_', ' ')
            mask = df[field_col].astype(str).str.lower() == alt_name
            rows = df[mask]

        # Try partial match
        if rows.empty:
            mask = df[field_col].astype(str).str.lower().str.contains(field_name_lower.replace('_', ''), na=False)
            rows = df[mask]

        if rows.empty:
            self.logger.warning(f"Field '{field_def.field_name}' not found in mapping")
            return field_def

        row = rows.iloc[0]

        # Extract mapping information
        source_db_cols = ['Source Data Base', 'source_database', 'Source Database']
        source_schema_cols = ['Source Schema', 'source_schema']
        source_table_cols = [' Source Table Name', 'Source Table Name', 'source_table', 'Source Table']
        source_column_cols = [' Source Column', 'Source Column', 'source_column', 'Source Columns']
        selection_cols = ['Selection', 'selection', 'Transformation', 'transformation']
        mapping_rules_cols = ['Mapping Rules', 'mapping_rules']
        notes_cols = ['Notes', 'notes']

        def get_col_value(row, possible_cols):
            """Get value from first matching column."""
            for col in possible_cols:
                if col in row.index and pd.notna(row[col]):
                    val = str(row[col]).strip()
                    if val and val.lower() not in ('nan', 'none', ''):
                        return val
            return None

        # Update field definition
        if source_db := get_col_value(row, source_db_cols):
            field_def.source_database = source_db

        if source_schema := get_col_value(row, source_schema_cols):
            field_def.source_schema = source_schema

        if source_table := get_col_value(row, source_table_cols):
            field_def.source_table = source_table

        if source_column := get_col_value(row, source_column_cols):
            field_def.source_column = source_column

        if selection := get_col_value(row, selection_cols):
            field_def.selection_logic = selection

        if mapping_rules := get_col_value(row, mapping_rules_cols):
            field_def.mapping_rules = mapping_rules

        if notes := get_col_value(row, notes_cols):
            field_def.notes = notes

        return field_def
