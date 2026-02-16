"""A simple jokes writer agent."""

from core.openai_client import AzureOpenAIClientFactory
from typing import List

class JokesAgent:
    """A simple jokes writer agent that uses Azure OpenAI to generate jokes."""

    def __init__(self, client_factory: AzureOpenAIClientFactory, whatsapp_numbers: List[str] = None):
        """Initialize the JokesAgent with an Azure OpenAI client factory.

        Args:
            client_factory: Azure OpenAI client factory for generating jokes
            whatsapp_numbers: List of WhatsApp phone numbers to send jokes to (format: "phoneNumber@c.us")
        """
        self.client_factory = client_factory
        self.whatsapp_numbers = whatsapp_numbers or []

    def tell_joke(self, context: str = "") -> str:
        """Generate and return a joke using Azure OpenAI, and send it to WhatsApp numbers.

        Args:
            context (str): Optional context for the joke. If provided, the joke will be related to this context.

        Returns:
            str: A funny joke.
        """
        client = self.client_factory.get_client()
        deployment_name = self.client_factory.settings.azure_openai_deployment_name

        if context:
            prompt = f"Tell me a funny joke about: {context}"
        else:
            prompt = "Tell me a funny joke."

        response = client.chat.completions.create(
            model=deployment_name,
            messages=[  # type: ignore
                {"role": "system", "content": "You are a helpful assistant that tells funny jokes."},
                {"role": "user", "content": prompt}
            ]
        )
        joke = response.choices[0].message.content.strip()

        return joke