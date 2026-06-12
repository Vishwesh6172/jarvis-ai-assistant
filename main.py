#!/usr/bin/env python3

import asyncio
import argparse
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from src.core.assistant import JarvisAssistant


class JarvisCLI:
    def __init__(self, config_path=None):
        self.assistant = JarvisAssistant(config_path)

    async def run(self):
        print("=" * 60)
        print("JARVIS AI ASSISTANT")
        print("=" * 60)
        print("Type 'exit' to quit")
        print("=" * 60)

        await self.assistant.start()

        try:
            while True:
                user_input = input("\nYou: ").strip()

                if not user_input:
                    continue

                if user_input.lower() in ["exit", "quit", "bye"]:
                    break

                if user_input.lower() == "status":
                    print(self.assistant.get_status())
                    continue

                response = await self.assistant.process_message(user_input)

                print(f"\nJarvis: {response}")

        finally:
            await self.assistant.stop()


def main():
    parser = argparse.ArgumentParser(
        description="Jarvis AI Assistant"
    )

    parser.add_argument(
        "--config",
        "-c",
        help="Path to configuration file"
    )

    args = parser.parse_args()

    cli = JarvisCLI(args.config)

    asyncio.run(cli.run())


if __name__ == "__main__":
    main()