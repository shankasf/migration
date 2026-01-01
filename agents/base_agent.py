"""Base agent class for all agents in the system."""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from openai import OpenAI
from utils.models import AgentResponse
from utils.logger import AgentLogger


class BaseAgent(ABC):
    """Abstract base class for all agents."""

    def __init__(
        self,
        name: str,
        openai_client: OpenAI,
        model: str = "gpt-4-turbo-2024-04-09",
        temperature: float = 0.1,
        logger: Optional[AgentLogger] = None
    ):
        self.name = name
        self.client = openai_client
        self.model = model
        self.temperature = temperature
        self.logger = logger or AgentLogger()
        self.conversation_history = []

    @abstractmethod
    def process(self, input_data: Dict[str, Any]) -> AgentResponse:
        """
        Process input and return response.

        Args:
            input_data: Dictionary containing input data for the agent

        Returns:
            AgentResponse containing the result
        """
        pass

    def call_llm(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: Optional[float] = None,
        max_tokens: int = 4000
    ) -> str:
        """
        Call the OpenAI LLM with given prompts.

        Args:
            system_prompt: System role prompt
            user_prompt: User message prompt
            temperature: Override default temperature
            max_tokens: Maximum tokens in response

        Returns:
            LLM response text
        """
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=temperature or self.temperature,
                max_tokens=max_tokens
            )

            return response.choices[0].message.content

        except Exception as e:
            self.logger.error(f"{self.name} LLM call failed: {str(e)}")
            raise

    def _create_response(
        self,
        success: bool,
        message: str,
        data: Optional[Dict[str, Any]] = None,
        errors: Optional[list] = None
    ) -> AgentResponse:
        """Helper to create AgentResponse."""
        return AgentResponse(
            success=success,
            agent_name=self.name,
            message=message,
            data=data,
            errors=errors
        )

    def log_start(self, task: str):
        """Log agent start."""
        self.logger.agent_start(self.name, task)

    def log_complete(self, result: str):
        """Log agent completion."""
        self.logger.agent_complete(self.name, result)

    def log_error(self, error: str):
        """Log agent error."""
        self.logger.agent_error(self.name, error)
