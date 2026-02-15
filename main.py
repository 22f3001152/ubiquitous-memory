"""LinkedIn Reader main application."""

import argparse
from core.openai_client import AzureOpenAIClientFactory
from agents.jokes.jokes import JokesAgent


def main():
    """Main function to demonstrate agents with command-line arguments."""
    # Parse command-line arguments
    parser = argparse.ArgumentParser(description="LinkedIn Reader - AI Agent Application")
    parser.add_argument(
        "--agent",
        type=str,
        required=True,
        choices=["jokes"],
        help="The agent to use (e.g., jokes)"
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

        if args.context:
            print(f"Getting a joke about: {args.context}...")
            joke = jokes_agent.tell_joke(context=args.context)
        else:
            print("Getting a random joke from the AI...")
            joke = jokes_agent.tell_joke()

        print(f"\n{joke}\n")


if __name__ == "__main__":
    main()
