from django.test import TestCase, override_settings
from django.urls import reverse
from unittest.mock import patch
from .models import Note
from .ai import AIError, search_notes



class NoteTests(TestCase):
    def setUp(self):
        self.note = Note.objects.create(title="Python lists", body="A list keeps items in order.")

    def test_list_page_shows_the_note(self):
        response = self.client.get(reverse("note_list"))
        self.assertContains(response, "Python lists")

    def test_detail_page_shows_the_body(self):
        response = self.client.get(reverse("note_detail", args=[self.note.pk]))
        self.assertContains(response, "A list keeps items in order.")

    def test_can_create_a_note(self):
        self.client.post(reverse("note_create"), {"title": "Django", "body": "A web framework."})
        self.assertTrue(Note.objects.filter(title="Django").exists())

    def test_can_edit_a_note(self):
        response = self.client.post(
            reverse("note_edit", args=[self.note.pk]),
            {"title": "Updated title", "body": "Updated body."},
        )

        self.note.refresh_from_db()
        self.assertRedirects(response, reverse("note_detail", args=[self.note.pk]))
        self.assertEqual(self.note.title, "Updated title")
        self.assertEqual(self.note.body, "Updated body.")
        self.assertEqual(Note.objects.count(), 1)

    def test_delete_page_get_does_not_delete(self):
        response = self.client.get(reverse("note_delete", args=[self.note.pk]))
        self.assertContains(response, "Cancel")
        self.assertContains(response, "csrfmiddlewaretoken")
        self.assertTrue(Note.objects.filter(pk=self.note.pk).exists())

    def test_delete_page_post_deletes_the_note(self):
        response = self.client.post(reverse("note_delete", args=[self.note.pk]))
        self.assertRedirects(response, reverse("note_list"))
        self.assertFalse(Note.objects.filter(pk=self.note.pk).exists())

    def test_search_shows_only_matching_notes(self):
        Note.objects.create(title="Shopping", body="Milk and bread.")
        response = self.client.get(reverse("note_list"), {"q": "python"})
        self.assertContains(response, "Python lists")
        self.assertNotContains(response, "Shopping")

    def test_search_looks_in_the_body(self):
        Note.objects.create(title="Shopping", body="Milk and bread.")
        response = self.client.get(reverse("note_list"), {"q": "milk"})
        self.assertContains(response, "Shopping")
        self.assertNotContains(response, "Python lists")

    @override_settings(AI_PRACTICE_MODE=True)
    def test_summarize_saves_the_summary(self):
        response = self.client.post(reverse("note_summarize", args=[self.note.pk]))
        self.assertRedirects(response, reverse("note_detail", args=[self.note.pk]))
        self.note.refresh_from_db()
        self.assertIn("Practice mode", self.note.summary)

    def test_ai_error_shows_a_message_and_keeps_the_old_summary(self):
        self.note.summary = "Old summary"
        self.note.save()
        with patch("notes.views.ask_ai", side_effect=AIError("Try again later.")):
            response = self.client.post(
                reverse("note_summarize", args=[self.note.pk]), follow=True
            )
        self.assertContains(response, "Try again later.")
        self.assertContains(response, "Old summary")

    def test_ask_sends_the_note_and_shows_the_answer(self):
        with patch("notes.views.ask_ai", return_value="It keeps order.") as fake_ai:
            response = self.client.post(
                reverse("note_ask", args=[self.note.pk]), {"question": "What does a list do?"}
            )
        prompt = fake_ai.call_args.args[0]
        self.assertIn(self.note.body, prompt)
        self.assertIn("What does a list do?", prompt)
        self.assertContains(response, "It keeps order.")

    def test_tags_are_saved_as_text(self):
        with patch("notes.views.suggest_tags", return_value=["python", "lists"]):
            response = self.client.post(
                reverse("note_tags", args=[self.note.pk]), follow=True
            )
        self.note.refresh_from_db()
        self.assertEqual(self.note.tags, "python, lists")
        self.assertContains(response, "python, lists")



    def test_search_tool_finds_only_matching_notes(self):
        Note.objects.create(title="Shopping", body="Milk and bread.")
        self.assertIn("Milk and bread.", search_notes("milk"))
        self.assertNotIn("Python lists", search_notes("milk"))
        self.assertIn("No notes found", search_notes("zzz"))

    def test_ask_my_notes_shows_the_answer(self):
        with patch("notes.views.ask_all_notes", return_value="Sara."):
            response = self.client.post(reverse("ask_notes"), {"question": "Who?"})
        self.assertContains(response, "Sara.")


@override_settings(AI_PRACTICE_MODE=True)
class AIFeatureTests(TestCase):
    """Practice mode is on, so these tests never call the real AI."""

    def test_ask_my_notes_works_in_practice_mode(self):
        response = self.client.post(reverse("ask_notes"), {"question": "What is a list?"})
        self.assertContains(response, "Practice mode")

    def test_suggest_tags_works_in_practice_mode(self):
        note = Note.objects.create(title="Python lists", body="A list keeps items in order.")
        self.client.post(reverse("note_tags", args=[note.pk]))
        note.refresh_from_db()
        self.assertEqual(note.tags, "practice, mode")

    def test_suggest_titles_shows_ideas_and_keeps_the_title(self):
        note = Note.objects.create(title="Old title", body="A list keeps items in order.")
        response = self.client.post(reverse("note_titles", args=[note.pk]))
        self.assertContains(response, "Practice title one")
        note.refresh_from_db()
        self.assertEqual(note.title, "Old title")

    def test_choosing_a_title_saves_it(self):
        note = Note.objects.create(title="Old title", body="A list keeps items in order.")
        self.client.post(reverse("note_use_title", args=[note.pk]), {"title": "Python lists"})
        note.refresh_from_db()
        self.assertEqual(note.title, "Python lists")
