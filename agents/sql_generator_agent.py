"""SQL Generator Agent - Generates SQL for base DBT model (ADD_INFO)."""

from typing import Dict, Any, List
from pathlib import Path
from agents.base_agent import BaseAgent
from utils.models import AgentResponse, FieldDefinition, SQLGenerationResult


class SQLGeneratorAgent(BaseAgent):
    """Generates SQL code for the base DBT model (additional_info)."""

    def __init__(self, *args, base_model_path: str = None, **kwargs):
        super().__init__("SQLGenerator", *args, **kwargs)
        self.base_model_path = Path(base_model_path) if base_model_path else None

    def process(self, input_data: Dict[str, Any]) -> AgentResponse:
        """
        Generate SQL for base model.

        Args:
            input_data: {
                "enriched_definitions": List[FieldDefinition] - Field definitions with mapping,
                "base_model_path": str (optional) - Path to existing base model,
                "base_model_content": str (optional) - Existing model content
            }

        Returns:
            AgentResponse with generated SQL
        """
        self.log_start("Generating SQL for base DBT model")

        try:
            enriched_definitions = input_data.get("enriched_definitions", [])
            base_model_path = input_data.get("base_model_path", self.base_model_path)
            base_model_content = input_data.get("base_model_content")

            # Convert dicts to FieldDefinitions
            field_defs = [
                FieldDefinition(**fd) if isinstance(fd, dict) else fd
                for fd in enriched_definitions
            ]

            # Read existing model if path provided
            if not base_model_content and base_model_path and Path(base_model_path).exists():
                with open(base_model_path, 'r') as f:
                    base_model_content = f.read()

            if not base_model_content:
                return self._create_response(
                    success=False,
                    message="No base model content provided",
                    errors=["Need either base_model_path or base_model_content"]
                )

            # Generate SQL for each field
            generated_sql_lines = []
            for field_def in field_defs:
                sql_line = self._generate_field_sql(field_def)
                if sql_line:
                    generated_sql_lines.append(sql_line)

            if not generated_sql_lines:
                return self._create_response(
                    success=False,
                    message="No SQL generated",
                    errors=["Could not generate SQL for any fields"]
                )

            # Use LLM to intelligently insert the SQL into the existing model
            updated_model = self._insert_sql_into_model(
                base_model_content,
                generated_sql_lines,
                field_defs
            )

            self.log_complete(f"Generated SQL for {len(field_defs)} field(s)")

            return self._create_response(
                success=True,
                message=f"Successfully generated SQL for {len(field_defs)} field(s)",
                data={
                    "updated_model": updated_model,
                    "generated_lines": generated_sql_lines,
                    "field_count": len(field_defs)
                }
            )

        except Exception as e:
            self.log_error(f"Failed to generate SQL: {str(e)}")
            return self._create_response(
                success=False,
                message=f"SQL generation failed: {str(e)}",
                errors=[str(e)]
            )

    def _generate_field_sql(self, field_def: FieldDefinition) -> str:
        """Generate SQL line for a single field."""

        # If we have selection logic, use it directly
        if field_def.selection_logic:
            # Clean up the selection logic
            logic = field_def.selection_logic.strip()

            # Check if it already includes an alias
            if ' as ' in logic.lower() or field_def.field_name.lower() in logic.lower().split()[-1]:
                return logic
            else:
                # Add the field name as alias
                return f"{logic} as {field_def.field_name}"

        # If we have source information, build basic SQL
        elif field_def.source_column and field_def.source_table:
            source_ref = f"{field_def.source_table}.{field_def.source_column}"
            return f"{source_ref} as {field_def.field_name}"

        # Otherwise, return null
        else:
            return f"null as {field_def.field_name}"

    def _insert_sql_into_model(
        self,
        existing_model: str,
        new_sql_lines: List[str],
        field_defs: List[FieldDefinition]
    ) -> str:
        """Use LLM to intelligently insert SQL into existing model."""

        system_prompt = """You are an expert SQL developer working with DBT models.
Your task is to add new field selections to an existing SQL SELECT statement.

Rules:
1. Preserve ALL existing SQL exactly as-is
2. Add the new field selections at the appropriate location in the SELECT clause
3. Ensure proper comma placement
4. Maintain consistent formatting and indentation
5. Add fields logically near similar fields if possible
6. Keep all JOINs, WHERE clauses, and other parts unchanged
7. Return ONLY the complete updated SQL, no explanations"""

        field_descriptions = "\n".join([
            f"- {fd.field_name}: {fd.description or 'No description'}"
            for fd in field_defs
        ])

        new_sql_block = ",\n".join(new_sql_lines)

        user_prompt = f"""Add these new field selections to the existing SQL model:

NEW FIELDS TO ADD:
{new_sql_block}

FIELD DESCRIPTIONS:
{field_descriptions}

EXISTING SQL MODEL:
{existing_model}

Return the complete updated SQL model with the new fields added in the appropriate location."""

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
            self.logger.error(f"LLM call failed for SQL insertion: {str(e)}")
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
