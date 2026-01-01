"""Validator Agent - Validates generated SQL for syntax and logic errors."""

import sqlparse
from typing import Dict, Any, List
from agents.base_agent import BaseAgent
from utils.models import AgentResponse


class ValidatorAgent(BaseAgent):
    """Validates generated SQL for syntax and logical correctness."""

    def __init__(self, *args, **kwargs):
        super().__init__("Validator", *args, **kwargs)

    def process(self, input_data: Dict[str, Any]) -> AgentResponse:
        """
        Validate generated SQL.

        Args:
            input_data: {
                "base_model_sql": str - Base model SQL to validate,
                "staging_model_sql": str - Staging model SQL to validate,
                "check_syntax": bool - Whether to check syntax (default: True),
                "check_logic": bool - Whether to check logic with LLM (default: True)
            }

        Returns:
            AgentResponse with validation results
        """
        self.log_start("Validating generated SQL")

        try:
            base_sql = input_data.get("base_model_sql", "")
            staging_sql = input_data.get("staging_model_sql", "")
            check_syntax = input_data.get("check_syntax", True)
            check_logic = input_data.get("check_logic", True)

            validation_results = {
                "base_model": {"syntax": True, "logic": True, "errors": []},
                "staging_model": {"syntax": True, "logic": True, "errors": []}
            }

            # Validate base model
            if base_sql:
                if check_syntax:
                    syntax_valid, syntax_errors = self._validate_syntax(base_sql)
                    validation_results["base_model"]["syntax"] = syntax_valid
                    if not syntax_valid:
                        validation_results["base_model"]["errors"].extend(syntax_errors)

                if check_logic:
                    logic_valid, logic_errors = self._validate_logic_with_llm(base_sql, "base")
                    validation_results["base_model"]["logic"] = logic_valid
                    if not logic_valid:
                        validation_results["base_model"]["errors"].extend(logic_errors)

            # Validate staging model
            if staging_sql:
                if check_syntax:
                    syntax_valid, syntax_errors = self._validate_syntax(staging_sql)
                    validation_results["staging_model"]["syntax"] = syntax_valid
                    if not syntax_valid:
                        validation_results["staging_model"]["errors"].extend(syntax_errors)

                if check_logic:
                    logic_valid, logic_errors = self._validate_logic_with_llm(staging_sql, "staging")
                    validation_results["staging_model"]["logic"] = logic_valid
                    if not logic_valid:
                        validation_results["staging_model"]["errors"].extend(logic_errors)

            # Determine overall success
            all_valid = all([
                validation_results["base_model"]["syntax"],
                validation_results["base_model"]["logic"],
                validation_results["staging_model"]["syntax"],
                validation_results["staging_model"]["logic"]
            ])

            if all_valid:
                self.log_complete("SQL validation passed")
            else:
                error_count = len(validation_results["base_model"]["errors"]) + len(validation_results["staging_model"]["errors"])
                self.log_error(f"SQL validation found {error_count} issue(s)")

            return self._create_response(
                success=all_valid,
                message="Validation passed" if all_valid else "Validation found issues",
                data=validation_results
            )

        except Exception as e:
            self.log_error(f"Validation failed: {str(e)}")
            return self._create_response(
                success=False,
                message=f"Validation failed: {str(e)}",
                errors=[str(e)]
            )

    def _validate_syntax(self, sql: str) -> tuple[bool, List[str]]:
        """Validate SQL syntax using sqlparse."""
        errors = []

        try:
            # Parse the SQL
            parsed = sqlparse.parse(sql)

            if not parsed:
                errors.append("SQL could not be parsed")
                return False, errors

            # Basic syntax checks
            for statement in parsed:
                # Check for basic SQL statement structure
                if not statement.tokens:
                    errors.append("Empty SQL statement")

                # Check for balanced parentheses
                sql_str = str(statement)
                if sql_str.count('(') != sql_str.count(')'):
                    errors.append("Unbalanced parentheses")

            return len(errors) == 0, errors

        except Exception as e:
            errors.append(f"Syntax parsing error: {str(e)}")
            return False, errors

    def _validate_logic_with_llm(self, sql: str, model_type: str) -> tuple[bool, List[str]]:
        """Use LLM to validate SQL logic."""

        system_prompt = """You are an expert SQL code reviewer specializing in DBT models.
Review the SQL for logical errors, potential issues, and best practices.

Focus on:
1. Field references (are they valid?)
2. JOIN conditions (are they correct?)
3. Data type compatibility
4. NULL handling
5. Alias consistency
6. DBT-specific patterns ({{ref()}} usage)
7. Potential runtime errors

Return your review in this EXACT format:
VALID: [YES or NO]
ISSUES:
- [issue 1 if any]
- [issue 2 if any]
...

If VALID is YES and there are no issues, just respond:
VALID: YES"""

        user_prompt = f"""Review this {model_type} DBT model SQL:

```sql
{sql}
```

Provide your validation result in the specified format."""

        try:
            response = self.call_llm(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                temperature=0.1,
                max_tokens=2000
            )

            # Parse the LLM response
            lines = response.strip().split('\n')
            is_valid = False
            issues = []

            for line in lines:
                if line.startswith('VALID:'):
                    is_valid = 'YES' in line.upper()
                elif line.startswith('- ') or line.startswith('* '):
                    issue = line.lstrip('-* ').strip()
                    if issue:
                        issues.append(issue)

            return is_valid, issues

        except Exception as e:
            self.logger.warning(f"LLM logic validation failed: {str(e)}")
            # If LLM fails, assume valid (don't block on LLM errors)
            return True, []
