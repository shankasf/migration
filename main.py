"""
Multi-Agent System for DBT Migration Code Generation

This system uses OpenAI's Response API with GPT-4 to automatically generate
SQL code for data migration tasks by analyzing templates and mapping documents.
"""

import os
import sys
import argparse
from pathlib import Path
from openai import OpenAI
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt, Confirm
from rich.table import Table

from utils.config_loader import ConfigLoader
from utils.logger import AgentLogger
from agents.coordinator_agent import CoordinatorAgent


def main():
    """Main entry point for the multi-agent system."""

    console = Console()

    # Display banner
    console.print("\n")
    console.print(Panel.fit(
        "[bold cyan]Multi-Agent DBT Migration System[/bold cyan]\n"
        "[white]Powered by OpenAI GPT-4[/white]",
        border_style="cyan"
    ))
    console.print("\n")

    # Parse arguments
    parser = argparse.ArgumentParser(
        description="Multi-agent system for DBT migration code generation"
    )
    parser.add_argument(
        '--fields',
        nargs='+',
        help='Field names to add (space-separated)'
    )
    parser.add_argument(
        '--config',
        default='config/config.yaml',
        help='Path to configuration file'
    )
    parser.add_argument(
        '--batch-file',
        help='Path to file containing field names (one per line)'
    )
    parser.add_argument(
        '--output-base',
        help='Output path for base model'
    )
    parser.add_argument(
        '--output-staging',
        help='Output path for staging model'
    )
    parser.add_argument(
        '--interactive',
        action='store_true',
        help='Run in interactive mode'
    )

    args = parser.parse_args()

    try:
        # Load configuration
        console.print("📋 Loading configuration...", style="bold blue")
        config = ConfigLoader(args.config)

        # Initialize logger
        logger = AgentLogger("MigrationSystem")

        # Check for API key
        api_key = os.getenv('OPENAI_API_KEY') or config.get_openai_config().get('api_key')
        if not api_key:
            console.print(
                "[bold red]❌ Error:[/bold red] OPENAI_API_KEY not set. "
                "Please set it in .env file or environment variable.",
                style="red"
            )
            sys.exit(1)

        # Initialize OpenAI client
        client = OpenAI(api_key=api_key)

        # Initialize coordinator
        console.print("🤖 Initializing multi-agent system...", style="bold blue")
        coordinator = CoordinatorAgent(client, config, logger)

        # Get field names
        field_names = []

        if args.interactive:
            field_names = interactive_mode(console)
        elif args.fields:
            field_names = args.fields
        elif args.batch_file:
            field_names = load_fields_from_file(args.batch_file)
        else:
            console.print(
                "[bold yellow]⚠️  No fields specified. Use --fields, --batch-file, or --interactive[/bold yellow]"
            )
            if Confirm.ask("Would you like to enter fields interactively?"):
                field_names = interactive_mode(console)
            else:
                console.print("[bold red]No fields provided. Exiting.[/bold red]")
                sys.exit(1)

        if not field_names:
            console.print("[bold red]❌ No fields to process. Exiting.[/bold red]")
            sys.exit(1)

        # Show summary
        display_summary(console, field_names)

        # Confirm before proceeding
        if not Confirm.ask("\n[bold yellow]Proceed with migration?[/bold yellow]"):
            console.print("[yellow]Migration cancelled by user.[/yellow]")
            sys.exit(0)

        # Prepare input
        coordinator_input = {
            "field_names": field_names
        }

        if args.output_base:
            coordinator_input["output_base_path"] = args.output_base
        if args.output_staging:
            coordinator_input["output_staging_path"] = args.output_staging

        # Execute workflow
        console.print("\n[bold green]🚀 Starting migration workflow...[/bold green]\n")

        response = coordinator.process(coordinator_input)

        # Display results
        console.print("\n")
        if response.success:
            console.print(Panel(
                f"[bold green]✅ Migration completed successfully![/bold green]\n\n"
                f"Processed {len(field_names)} field(s)",
                border_style="green"
            ))

            # Display details
            if response.data:
                display_results(console, response.data)

        else:
            console.print(Panel(
                f"[bold red]❌ Migration failed[/bold red]\n\n"
                f"{response.message}",
                border_style="red"
            ))

            if response.errors:
                console.print("\n[bold red]Errors:[/bold red]")
                for error in response.errors:
                    console.print(f"  • {error}", style="red")

    except KeyboardInterrupt:
        console.print("\n[yellow]Migration cancelled by user.[/yellow]")
        sys.exit(0)

    except Exception as e:
        console.print(f"\n[bold red]❌ Error: {str(e)}[/bold red]")
        import traceback
        console.print(traceback.format_exc(), style="red")
        sys.exit(1)


def interactive_mode(console: Console) -> list:
    """Run in interactive mode to collect field names."""

    console.print("\n[bold cyan]Interactive Mode[/bold cyan]")
    console.print("Enter field names to add (one at a time). Press Ctrl+C or enter blank to finish.\n")

    field_names = []

    while True:
        try:
            field_name = Prompt.ask(
                f"[cyan]Field #{len(field_names) + 1}[/cyan] (or press Enter to finish)"
            )

            if not field_name.strip():
                break

            field_names.append(field_name.strip())

        except KeyboardInterrupt:
            break

    return field_names


def load_fields_from_file(file_path: str) -> list:
    """Load field names from a file."""

    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Batch file not found: {file_path}")

    with open(path, 'r') as f:
        field_names = [line.strip() for line in f if line.strip()]

    return field_names


def display_summary(console: Console, field_names: list):
    """Display summary of fields to process."""

    table = Table(title="Fields to Process", show_header=True, header_style="bold cyan")
    table.add_column("#", style="dim", width=6)
    table.add_column("Field Name", style="cyan")

    for i, field_name in enumerate(field_names, 1):
        table.add_row(str(i), field_name)

    console.print("\n")
    console.print(table)


def display_results(console: Console, data: dict):
    """Display detailed results."""

    console.print("\n[bold cyan]📊 Detailed Results:[/bold cyan]\n")

    # File writing results
    if file_writing := data.get("file_writing"):
        console.print("[bold]Files Written:[/bold]")

        if base_model := file_writing.get("base_model"):
            if base_model.get("written"):
                console.print(f"  ✅ Base Model: {base_model.get('path')}")
                if backup := base_model.get("backup_path"):
                    console.print(f"     💾 Backup: {backup}", style="dim")

        if staging_model := file_writing.get("staging_model"):
            if staging_model.get("written"):
                console.print(f"  ✅ Staging Model: {staging_model.get('path')}")
                if backup := staging_model.get("backup_path"):
                    console.print(f"     💾 Backup: {backup}", style="dim")

    # Validation results
    if validation := data.get("validation"):
        console.print("\n[bold]Validation:[/bold]")

        for model_type, results in validation.items():
            syntax = "✅" if results.get("syntax") else "❌"
            logic = "✅" if results.get("logic") else "❌"
            console.print(f"  {model_type}: Syntax {syntax} | Logic {logic}")

            if errors := results.get("errors"):
                for error in errors:
                    console.print(f"    ⚠️  {error}", style="yellow")

    console.print("")


if __name__ == "__main__":
    main()
