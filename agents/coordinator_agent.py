"""Coordinator Agent - Orchestrates the multi-agent workflow."""

from typing import Dict, Any, List
from openai import OpenAI
from agents.base_agent import BaseAgent
from agents.template_parser_agent import TemplateParserAgent
from agents.mapping_analyzer_agent import MappingAnalyzerAgent
from agents.sql_generator_agent import SQLGeneratorAgent
from agents.staging_generator_agent import StagingGeneratorAgent
from agents.validator_agent import ValidatorAgent
from agents.file_writer_agent import FileWriterAgent
from utils.models import AgentResponse, MigrationTask
from utils.logger import AgentLogger
from utils.config_loader import ConfigLoader


class CoordinatorAgent(BaseAgent):
    """Coordinates the workflow across all agents."""

    def __init__(
        self,
        openai_client: OpenAI,
        config: ConfigLoader,
        logger: AgentLogger
    ):
        super().__init__(
            "Coordinator",
            openai_client,
            model=config.get_openai_config().get('model'),
            temperature=config.get_openai_config().get('temperature', 0.1),
            logger=logger
        )

        self.config = config

        # Initialize all agents
        self.template_parser = TemplateParserAgent(
            openai_client=openai_client,
            template_path=str(config.get_path('template_file')),
            sheet_name=config.get_agent_config('template_parser').get('excel_sheet'),
            logger=logger
        )

        self.mapping_analyzer = MappingAnalyzerAgent(
            openai_client=openai_client,
            mapping_path=str(config.get_path('mapping_file')),
            sheet_name=config.get_agent_config('mapping_analyzer').get('excel_sheet'),
            logger=logger
        )

        self.sql_generator = SQLGeneratorAgent(
            openai_client=openai_client,
            base_model_path=str(config.get_path('base_model_input')),
            logger=logger
        )

        self.staging_generator = StagingGeneratorAgent(
            openai_client=openai_client,
            staging_model_path=str(config.get_path('staging_model_input')),
            logger=logger
        )

        self.validator = ValidatorAgent(
            openai_client=openai_client,
            logger=logger
        )

        self.file_writer = FileWriterAgent(
            openai_client=openai_client,
            create_backup=config.get_agent_config('file_writer').get('backup', True),
            logger=logger
        )

    def process(self, input_data: Dict[str, Any]) -> AgentResponse:
        """
        Coordinate the entire migration workflow.

        Args:
            input_data: {
                "field_names": List[str] - Fields to add to migration,
                "output_base_path": str (optional) - Where to write base model,
                "output_staging_path": str (optional) - Where to write staging model
            }

        Returns:
            AgentResponse with complete workflow results
        """
        self.log_start("Coordinating multi-agent migration workflow")

        try:
            field_names = input_data.get("field_names", [])

            if not field_names:
                return self._create_response(
                    success=False,
                    message="No field names provided",
                    errors=["Must provide at least one field name"]
                )

            self.logger.step(f"Processing {len(field_names)} field(s): {', '.join(field_names)}")

            # Step 1: Parse template
            self.logger.step("Step 1: Parsing template file")
            template_response = self.template_parser.process({
                "field_names": field_names
            })

            if not template_response.success:
                return self._create_response(
                    success=False,
                    message="Template parsing failed",
                    errors=template_response.errors
                )

            field_definitions = template_response.data.get("field_definitions", [])

            # Step 2: Analyze mapping
            self.logger.step("Step 2: Analyzing mapping document")
            mapping_response = self.mapping_analyzer.process({
                "field_definitions": field_definitions
            })

            if not mapping_response.success:
                return self._create_response(
                    success=False,
                    message="Mapping analysis failed",
                    errors=mapping_response.errors
                )

            enriched_definitions = mapping_response.data.get("enriched_definitions", [])

            # Step 3: Generate base model SQL
            self.logger.step("Step 3: Generating base model SQL")
            sql_response = self.sql_generator.process({
                "enriched_definitions": enriched_definitions
            })

            if not sql_response.success:
                return self._create_response(
                    success=False,
                    message="SQL generation failed",
                    errors=sql_response.errors
                )

            base_model_sql = sql_response.data.get("updated_model")

            # Step 4: Generate staging model SQL
            self.logger.step("Step 4: Generating staging model SQL")
            staging_response = self.staging_generator.process({
                "enriched_definitions": enriched_definitions
            })

            if not staging_response.success:
                return self._create_response(
                    success=False,
                    message="Staging SQL generation failed",
                    errors=staging_response.errors
                )

            staging_model_sql = staging_response.data.get("updated_model")

            # Step 5: Validate SQL
            self.logger.step("Step 5: Validating generated SQL")
            validation_response = self.validator.process({
                "base_model_sql": base_model_sql,
                "staging_model_sql": staging_model_sql,
                "check_syntax": True,
                "check_logic": True
            })

            # Continue even if validation has warnings
            validation_data = validation_response.data

            # Step 6: Write files
            self.logger.step("Step 6: Writing SQL to files")

            # Determine output paths
            output_base_path = input_data.get(
                "output_base_path",
                "AMS_AI_DBT_ADD_INFO-output.txt"
            )
            output_staging_path = input_data.get(
                "output_staging_path",
                "AMS_AI_DBT_STG_ADD_INF-output.txt"
            )

            write_response = self.file_writer.process({
                "base_model_path": output_base_path,
                "base_model_sql": base_model_sql,
                "staging_model_path": output_staging_path,
                "staging_model_sql": staging_model_sql,
                "create_backup": True
            })

            if not write_response.success:
                return self._create_response(
                    success=False,
                    message="File writing failed",
                    errors=write_response.errors
                )

            # Compile final results
            final_results = {
                "fields_processed": len(field_names),
                "field_names": field_names,
                "template_parsing": template_response.data,
                "mapping_analysis": mapping_response.data,
                "sql_generation": sql_response.data,
                "staging_generation": staging_response.data,
                "validation": validation_data,
                "file_writing": write_response.data
            }

            self.log_complete(f"Successfully processed {len(field_names)} field(s)")

            return self._create_response(
                success=True,
                message=f"Migration workflow completed successfully for {len(field_names)} field(s)",
                data=final_results
            )

        except Exception as e:
            self.log_error(f"Coordination failed: {str(e)}")
            import traceback
            return self._create_response(
                success=False,
                message=f"Coordination failed: {str(e)}",
                errors=[str(e), traceback.format_exc()]
            )
