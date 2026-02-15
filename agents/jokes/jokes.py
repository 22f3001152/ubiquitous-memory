"""A simple jokes writer agent."""

from core.openai_client import AzureOpenAIClientFactory
from typing import List
from utilities.whatsapp_messenger import send_whatsapp_message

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

    def tell_joke(self, context: str = "", whatsapp_numbers: List[str] = None) -> str:
        """Generate and return a joke using Azure OpenAI, and send it to WhatsApp numbers.

        Args:
            context (str): Optional context for the joke. If provided, the joke will be related to this context.
            whatsapp_numbers (List[str]): Optional list of WhatsApp numbers to send the joke to.
                                          If not provided, uses the numbers from __init__.
                                          Format: "phoneNumber@c.us"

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

        # Send joke to WhatsApp numbers
        numbers_to_send = whatsapp_numbers if whatsapp_numbers is not None else self.whatsapp_numbers
        if numbers_to_send:
            print(f"\n📱 Sending joke to {len(numbers_to_send)} WhatsApp number(s)...")
            for phone_number in numbers_to_send:
                try:
                    send_whatsapp_message(phone_number, joke)
                    print(f"   ✓ Sent to {phone_number}")
                except Exception as e:
                    print(f"   ✗ Failed to send to {phone_number}: {e}")

        return joke