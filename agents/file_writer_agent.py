"""File Writer Agent - Writes updated SQL to DBT model files."""

import shutil
from pathlib import Path
from typing import Dict, Any
from datetime import datetime
from agents.base_agent import BaseAgent
from utils.models import AgentResponse


class FileWriterAgent(BaseAgent):
    """Writes updated SQL to DBT model files."""

    def __init__(self, *args, create_backup: bool = True, **kwargs):
        super().__init__("FileWriter", *args, **kwargs)
        self.create_backup = create_backup

    def process(self, input_data: Dict[str, Any]) -> AgentResponse:
        """
        Write SQL to files.

        Args:
            input_data: {
                "base_model_path": str - Path to write base model,
                "base_model_sql": str - SQL content for base model,
                "staging_model_path": str - Path to write staging model,
                "staging_model_sql": str - SQL content for staging model,
                "create_backup": bool (optional) - Whether to create backups
            }

        Returns:
            AgentResponse with write results
        """
        self.log_start("Writing updated SQL to files")

        try:
            base_path = input_data.get("base_model_path")
            base_sql = input_data.get("base_model_sql")
            staging_path = input_data.get("staging_model_path")
            staging_sql = input_data.get("staging_model_sql")
            create_backup = input_data.get("create_backup", self.create_backup)

            results = {
                "base_model": {"written": False, "path": None, "backup_path": None},
                "staging_model": {"written": False, "path": None, "backup_path": None}
            }

            # Write base model
            if base_path and base_sql:
                base_result = self._write_file(
                    Path(base_path),
                    base_sql,
                    create_backup=create_backup
                )
                results["base_model"] = base_result

            # Write staging model
            if staging_path and staging_sql:
                staging_result = self._write_file(
                    Path(staging_path),
                    staging_sql,
                    create_backup=create_backup
                )
                results["staging_model"] = staging_result

            # Check success
            success = (
                (not base_path or results["base_model"]["written"]) and
                (not staging_path or results["staging_model"]["written"])
            )

            if success:
                written_count = sum([
                    results["base_model"]["written"],
                    results["staging_model"]["written"]
                ])
                self.log_complete(f"Wrote {written_count} file(s)")
            else:
                self.log_error("Failed to write some files")

            return self._create_response(
                success=success,
                message=f"File writing {'succeeded' if success else 'failed'}",
                data=results
            )

        except Exception as e:
            self.log_error(f"File writing failed: {str(e)}")
            return self._create_response(
                success=False,
                message=f"File writing failed: {str(e)}",
                errors=[str(e)]
            )

    def _write_file(
        self,
        file_path: Path,
        content: str,
        create_backup: bool = True
    ) -> Dict[str, Any]:
        """Write content to a file, optionally creating a backup."""

        result = {
            "written": False,
            "path": str(file_path),
            "backup_path": None,
            "error": None
        }

        try:
            # Create backup if file exists
            if create_backup and file_path.exists():
                backup_path = self._create_backup(file_path)
                result["backup_path"] = str(backup_path)

            # Ensure parent directory exists
            file_path.parent.mkdir(parents=True, exist_ok=True)

            # Write the file
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)

            result["written"] = True
            self.logger.info(f"Wrote file: {file_path}")

        except Exception as e:
            result["error"] = str(e)
            self.logger.error(f"Failed to write {file_path}: {str(e)}")

        return result

    def _create_backup(self, file_path: Path) -> Path:
        """Create a backup of the file."""

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = file_path.parent / f"{file_path.stem}.{timestamp}.backup{file_path.suffix}"

        shutil.copy2(file_path, backup_path)
        self.logger.info(f"Created backup: {backup_path}")

        return backup_path
