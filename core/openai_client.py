"""Azure OpenAI client factory for creating and managing Azure OpenAI API clients."""

from abc import ABC, abstractmethod
from typing import Any, Optional

from openai import AzureOpenAI

from .settings import Settings


class AzureOpenAIClientFactory(ABC):
    """Abstract factory for creating and managing Azure OpenAI API clients."""

    def __init__(self, settings: Settings):
        """Initialize the Azure OpenAI client factory.

        Args:
            settings (Settings): The settings configuration for Azure OpenAI.
        """
        self.settings = settings
        self._client = None

    @staticmethod
    def create(settings: Optional[Settings] = None) -> "DefaultAzureOpenAIClient":
        """Factory method to create a DefaultAzureOpenAIClient instance.

        Args:
            settings (Optional[Settings]): The settings configuration.
                If not provided, will load from environment variables or .env file.

        Returns:
            DefaultAzureOpenAIClient: A configured Azure OpenAI client factory instance.

        Raises:
            ValueError: If required settings are missing.
        """
        if settings is None:
            settings = Settings()

        return DefaultAzureOpenAIClient(settings=settings)

    @abstractmethod
    def create_client(self) -> AzureOpenAI:
        """Create and return an Azure OpenAI client instance.

        This method must be implemented by subclasses to create specific client types.

        Returns:
            AzureOpenAI: A configured Azure OpenAI client instance.
        """
        pass

    @abstractmethod
    def __call__(self, *args, **kwargs) -> Any:
        """Execute an API call using the client.

        This method must be implemented by subclasses to define specific API call behavior.

        Args:
            *args: Positional arguments for the API call.
            **kwargs: Keyword arguments for the API call.

        Returns:
            Any: The response from the API call.
        """
        pass

    def get_client(self) -> AzureOpenAI:
        """Get or create the Azure OpenAI client instance (lazy loading).

        Returns:
            AzureOpenAI: A configured Azure OpenAI client instance.
        """
        if self._client is None:
            self._client = self.create_client()
        return self._client

    def close(self) -> None:
        """Close the client connection."""
        if self._client is not None:
            self._client = None


class DefaultAzureOpenAIClient(AzureOpenAIClientFactory):
    """Default implementation of Azure OpenAI client factory."""

    def create_client(self) -> AzureOpenAI:
        """Create and return a standard Azure OpenAI client instance.

        Returns:
            AzureOpenAI: A configured Azure OpenAI client instance.
        """
        return AzureOpenAI(
            api_key=self.settings.azure_openai_api_key,
            api_version=self.settings.azure_openai_api_version,
            azure_endpoint=self.settings.azure_openai_endpoint,
            timeout=self.settings.azure_openai_timeout,
            max_retries=self.settings.azure_openai_max_retries,
        )

    def __call__(self, *args, **kwargs) -> AzureOpenAI:
        """Return the Azure OpenAI client instance.

        Args:
            *args: Positional arguments (unused).
            **kwargs: Keyword arguments (unused).

        Returns:
            AzureOpenAI: The Azure OpenAI client instance.
        """
        return self.get_client()

