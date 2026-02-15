"""LinkedIn Reader main application."""

import argparse
import asyncio
from core.openai_client import AzureOpenAIClientFactory
from agents.jokes.jokes import JokesAgent
from agents.analyzer.news_orchestrator import main as news_main


def main():
    """Main function to demonstrate agents with command-line arguments."""
    # Parse command-line arguments
    parser = argparse.ArgumentParser(description="LinkedIn Reader - AI Agent Application")
    parser.add_argument(
        "--agent",
        type=str,
        required=True,
        choices=["jokes", "news"],
        help="The agent to use (e.g., jokes, news)"
    )
    parser.add_argument(
        "--context",
        type=str,
        default="",
        help="Context for the agent (optional free text)"
    )

    args = parser.parse_args()

    # Create the Azure OpenAI client factory
    client_factory = AzureOpenAIClientFactory.create()

    # Handle different agents
    if args.agent == "jokes":
        jokes_agent = JokesAgent(client_factory)
        whatsapp_numbers = [
            "918015623439@c.us",
            "917204381390@c.us"
        ]

        if args.context:
            print(f"Getting a joke about: {args.context}...")
            joke = jokes_agent.tell_joke(context=args.context, whatsapp_numbers=whatsapp_numbers)
        else:
            print("Getting a random joke from the AI...")
            joke = jokes_agent.tell_joke(whatsapp_numbers=whatsapp_numbers)

        print(f"\n{joke}\n")

    elif args.agent == "news":
        print("="*80)
        print("NEWS AGGREGATOR AGENT")
        print("="*80)
        print("Starting news aggregation and filtering...\n")

        # Run the async news orchestrator
        asyncio.run(news_main())

        print("\n✅ News aggregation complete!")
        print("📱 News summary has been sent to WhatsApp")
        print("💾 Articles stored in search_data.db")


if __name__ == "__main__":
    main()
