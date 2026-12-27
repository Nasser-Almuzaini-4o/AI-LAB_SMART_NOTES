import time

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from notes.ai import AIError, ask_all_notes, suggest_titles
from notes.models import Note

# (question, words that must be in the answer)
CASES = [
    ("Who will design the home page?", "Sara"),
    ("When must the first version of the website be ready?", "20 March"),
    ("Which dictionary method returns None when a key is missing?", "get"),
    ("What happens when no URL matches?", "404"),
    ("Who will write the models for the website?", "Omar"),
    ("How much does the website cost?", "do not say"),
]

# (a word that finds the note, a word that must be in one of its titles)
TITLE_CASES = [
    ("KeyError", "dictionar"),
    ("urls.py", "Django"),
    ("Sara", "website"),
]

PAUSE = 10  # seconds between questions, to stay under the free limit


class Command(BaseCommand):
    help = "Ask the AI some questions and check the answers."

    def handle(self, *args, **options):
        if settings.AI_PRACTICE_MODE:
            raise CommandError("Set AI_PRACTICE_MODE=off in .env first.")

        results = []
        for question, expected in CASES:
            results.append(self.check_case(question, expected, ask_all_notes, question))
            time.sleep(PAUSE)
        for word, expected in TITLE_CASES:
            note = Note.objects.filter(body__contains=word).first()
            if note is None:
                raise CommandError("Run: python manage.py loaddata sample_notes")
            results.append(self.check_case(f"Titles for note {note.pk}", expected, suggest_titles, note.body))
            time.sleep(PAUSE)
        self.stdout.write(f"{sum(results)} of {len(results)} passed")

    def check_case(self, name, expected, function, text):
        """Call the AI function and look for the expected words in its answer."""
        try:
            answer = str(function(text))
        except AIError as error:
            answer = f"Error: {error}"
        passed = expected.lower() in answer.lower()
        self.stdout.write(f"{'PASS' if passed else 'FAIL'}  {name}")
        if not passed:
            self.stdout.write(f"      Expected: {expected}")
            self.stdout.write(f"      Answer: {answer}")
        return passed
