"""Logging utility with rich console output."""

import logging
from rich.console import Console
from rich.logging import RichHandler
from rich.panel import Panel
from rich.text import Text


class AgentLogger:
    """Custom logger with rich formatting."""

    def __init__(self, name: str = "MultiAgentSystem"):
        self.console = Console()
        self.logger = logging.getLogger(name)

        if not self.logger.handlers:
            self.logger.setLevel(logging.INFO)
            handler = RichHandler(
                console=self.console,
                rich_tracebacks=True,
                show_time=True,
                show_path=False
            )
            handler.setFormatter(logging.Formatter("%(message)s"))
            self.logger.addHandler(handler)

    def agent_start(self, agent_name: str, task: str):
        """Log agent start."""
        text = Text()
        text.append(f"🤖 {agent_name}", style="bold cyan")
        text.append(f" starting: {task}", style="white")
        self.console.print(Panel(text, border_style="cyan"))

    def agent_complete(self, agent_name: str, result: str):
        """Log agent completion."""
        text = Text()
        text.append(f"✅ {agent_name}", style="bold green")
        text.append(f" completed: {result}", style="white")
        self.console.print(Panel(text, border_style="green"))

    def agent_error(self, agent_name: str, error: str):
        """Log agent error."""
        text = Text()
        text.append(f"❌ {agent_name}", style="bold red")
        text.append(f" error: {error}", style="white")
        self.console.print(Panel(text, border_style="red"))

    def info(self, message: str):
        """Log info message."""
        self.logger.info(message)

    def warning(self, message: str):
        """Log warning message."""
        self.logger.warning(message)

    def error(self, message: str):
        """Log error message."""
        self.logger.error(message)

    def success(self, message: str):
        """Log success message."""
        self.console.print(f"✅ {message}", style="bold green")

    def step(self, message: str):
        """Log a processing step."""
        self.console.print(f"▶️  {message}", style="bold blue")
