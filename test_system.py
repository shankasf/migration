"""
Quick test script to verify the multi-agent system is working.
"""

import os
from openai import OpenAI
from utils.config_loader import ConfigLoader
from utils.logger import AgentLogger
from agents.coordinator_agent import CoordinatorAgent
from rich.console import Console


def test_system():
    """Test the multi-agent system with a sample field."""

    console = Console()

    console.print("\n[bold cyan]Testing Multi-Agent System[/bold cyan]\n")

    # Check API key
    api_key = os.getenv('OPENAI_API_KEY')
    if not api_key:
        console.print("[bold red]❌ OPENAI_API_KEY not set. Please set it in .env file.[/bold red]")
        return False

    try:
        # Load configuration
        console.print("📋 Loading configuration...")
        config = ConfigLoader("config/config.yaml")

        # Initialize logger
        logger = AgentLogger("TestSystem")

        # Initialize OpenAI client
        client = OpenAI(api_key=api_key)

        # Initialize coordinator
        console.print("🤖 Initializing coordinator agent...")
        coordinator = CoordinatorAgent(client, config, logger)

        # Test with supplier_performance_reporting field
        console.print("🧪 Testing with 'supplier_performance_reporting' field...\n")

        response = coordinator.process({
            "field_names": ["supplier_performance_reporting"],
            "output_base_path": "test_output_base.sql",
            "output_staging_path": "test_output_staging.sql"
        })

        console.print("\n")

        if response.success:
            console.print("[bold green]✅ Test PASSED![/bold green]")
            console.print(f"\n[green]{response.message}[/green]")

            # Show generated files
            if data := response.data:
                if file_writing := data.get("file_writing"):
                    console.print("\n[bold]Generated Files:[/bold]")
                    if base := file_writing.get("base_model"):
                        if base.get("written"):
                            console.print(f"  • Base: {base.get('path')}")
                    if staging := file_writing.get("staging_model"):
                        if staging.get("written"):
                            console.print(f"  • Staging: {staging.get('path')}")

            return True

        else:
            console.print("[bold red]❌ Test FAILED![/bold red]")
            console.print(f"\n[red]{response.message}[/red]")

            if response.errors:
                console.print("\n[bold red]Errors:[/bold red]")
                for error in response.errors:
                    console.print(f"  • {error}")

            return False

    except Exception as e:
        console.print(f"\n[bold red]❌ Test FAILED with exception:[/bold red]")
        console.print(f"[red]{str(e)}[/red]")
        import traceback
        console.print(traceback.format_exc())
        return False


if __name__ == "__main__":
    success = test_system()
    exit(0 if success else 1)
