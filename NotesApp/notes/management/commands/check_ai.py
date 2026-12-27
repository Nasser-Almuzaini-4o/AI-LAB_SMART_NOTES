import time

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from notes.ai import AIError, ask_all_notes

# (question, words that must be in the answer)
CASES = [
    ("Who will design the home page?", "Sara"),
    ("When must the first version of the website be ready?", "20 March"),
    ("Which dictionary method returns None when a key is missing?", "get"),
    ("What happens when no URL matches?", "404"),
    ("Who will write the models for the website?", "Omar"),
    ("How much does the website cost?", "do not say"),
]


class Command(BaseCommand):
    help = "Ask the AI some questions and check the answers."

    def handle(self, *args, **options):
        if settings.AI_PRACTICE_MODE:
            raise CommandError("Set AI_PRACTICE_MODE=off in .env first.")

        passed = 0
        for number, (question, expected) in enumerate(CASES):
            if number:
                time.sleep(10)  # stay under the free limit of requests per minute
            try:
                answer = ask_all_notes(question)
            except AIError as error:
                answer = f"Error: {error}"
            if expected.lower() in answer.lower():
                passed += 1
                self.stdout.write(f"PASS  {question}")
            else:
                self.stdout.write(f"FAIL  {question}")
                self.stdout.write(f"      Expected: {expected}")
                self.stdout.write(f"      Answer: {answer}")
        self.stdout.write(f"{passed} of {len(CASES)} passed")