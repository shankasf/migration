"""Staging Generator Agent - Generates SQL for staging DBT model (STG_ADD_INF)."""

from typing import Dict, Any, List
from pathlib import Path
from agents.base_agent import BaseAgent
from utils.models import AgentResponse, FieldDefinition


class StagingGeneratorAgent(BaseAgent):
    """Generates SQL code for the staging DBT model (stg_additional_info)."""

    def __init__(self, *args, staging_model_path: str = None, **kwargs):
        super().__init__("StagingGenerator", *args, **kwargs)
        self.staging_model_path = Path(staging_model_path) if staging_model_path else None

    def process(self, input_data: Dict[str, Any]) -> AgentResponse:
        """
        Generate SQL for staging model.

        Args:
            input_data: {
                "enriched_definitions": List[FieldDefinition] - Field definitions,
                "staging_model_path": str (optional) - Path to existing staging model,
                "staging_model_content": str (optional) - Existing model content
            }

        Returns:
            AgentResponse with generated SQL
        """
        self.log_start("Generating SQL for staging DBT model")

        try:
            enriched_definitions = input_data.get("enriched_definitions", [])
            staging_model_path = input_data.get("staging_model_path", self.staging_model_path)
            staging_model_content = input_data.get("staging_model_content")

            # Convert dicts to FieldDefinitions
            field_defs = [
                FieldDefinition(**fd) if isinstance(fd, dict) else fd
                for fd in enriched_definitions
            ]

            # Read existing model if path provided
            if not staging_model_content and staging_model_path and Path(staging_model_path).exists():
                with open(staging_model_path, 'r') as f:
                    staging_model_content = f.read()

            if not staging_model_content:
                return self._create_response(
                    success=False,
                    message="No staging model content provided",
                    errors=["Need either staging_model_path or staging_model_content"]
                )

            # Generate SQL for staging model
            # Staging model typically just selects from the base model (additional_info)
            generated_sql_lines = []
            for field_def in field_defs:
                sql_line = self._generate_staging_field_sql(field_def)
                if sql_line:
                    generated_sql_lines.append(sql_line)

            if not generated_sql_lines:
                return self._create_response(
                    success=False,
                    message="No SQL generated",
                    errors=["Could not generate SQL for any fields"]
                )

            # Use LLM to intelligently insert the SQL into the staging model
            updated_model = self._insert_sql_into_staging_model(
                staging_model_content,
                generated_sql_lines,
                field_defs
            )

            self.log_complete(f"Generated staging SQL for {len(field_defs)} field(s)")

            return self._create_response(
                success=True,
                message=f"Successfully generated staging SQL for {len(field_defs)} field(s)",
                data={
                    "updated_model": updated_model,
                    "generated_lines": generated_sql_lines,
                    "field_count": len(field_defs)
                }
            )

        except Exception as e:
            self.log_error(f"Failed to generate staging SQL: {str(e)}")
            return self._create_response(
                success=False,
                message=f"Staging SQL generation failed: {str(e)}",
                errors=[str(e)]
            )

    def _generate_staging_field_sql(self, field_def: FieldDefinition) -> str:
        """
        Generate SQL line for staging model.
        Staging typically references the base model (additional_info table).
        """
        # In staging, we usually just select the field from the base 'ai' alias
        # and might apply final transformations or renaming

        field_name = field_def.field_name

        # Simple reference from base model (usually aliased as 'ai')
        return f"ai.{field_name} {field_name}"

    def _insert_sql_into_staging_model(
        self,
        existing_model: str,
        new_sql_lines: List[str],
        field_defs: List[FieldDefinition]
    ) -> str:
        """Use LLM to intelligently insert SQL into staging model."""

        system_prompt = """You are an expert SQL developer working with DBT staging models.
Your task is to add new field selections to an existing SQL SELECT statement in a staging model.

Context: This is a staging model that selects from a base model (usually called 'additional_info' aliased as 'ai').

Rules:
1. Preserve ALL existing SQL exactly as-is
2. Add the new field selections at the appropriate location in the SELECT clause
3. Ensure proper comma placement
4. Maintain consistent formatting and indentation (typically 3 spaces)
5. Add fields logically near similar fields if possible
6. Keep all FROM, JOIN, WHERE clauses unchanged
7. Return ONLY the complete updated SQL, no explanations
8. Match the existing naming pattern (e.g., ai.field_name format)"""

        field_descriptions = "\n".join([
            f"- {fd.field_name}: {fd.description or 'No description'}"
            for fd in field_defs
        ])

        new_sql_block = ",\n".join(new_sql_lines)

        user_prompt = f"""Add these new field selections to the existing staging SQL model:

NEW FIELDS TO ADD:
{new_sql_block}

FIELD DESCRIPTIONS:
{field_descriptions}

EXISTING STAGING SQL MODEL:
{existing_model}

Return the complete updated SQL model with the new fields added in the appropriate location.
Ensure the formatting matches the existing style."""

        try:
            updated_model = self.call_llm(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                temperature=0.1,
                max_tokens=4000
            )

            # Clean up the response (remove markdown code blocks if present)
            updated_model = updated_model.replace('```sql', '').replace('```', '').strip()

            return updated_model

        except Exception as e:
            self.logger.error(f"LLM call failed for staging SQL insertion: {str(e)}")
            # Fallback: simple append
            return self._simple_append(existing_model, new_sql_lines)

    def _simple_append(self, existing_model: str, new_sql_lines: List[str]) -> str:
        """Fallback method to simply append fields to the SELECT clause."""

        lines = existing_model.split('\n')

        # Find the last field in SELECT before FROM
        from_index = -1
        for i, line in enumerate(lines):
            if line.strip().lower().startswith('from '):
                from_index = i
                break

        if from_index > 0:
            # Add new lines before FROM
            indent = '   '  # Match existing indentation
            new_lines = [f"{indent},{sql}" if not sql.strip().startswith(',') else f"{indent}{sql}"
                         for sql in new_sql_lines]

            # Ensure the previous line has a comma
            if from_index > 0 and not lines[from_index - 1].strip().endswith(','):
                lines[from_index - 1] = lines[from_index - 1].rstrip() + ','

            # Insert new lines
            lines[from_index:from_index] = new_lines

        return '\n'.join(lines)
