import json
import types
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from django.urls import reverse

from app.views import _load_inline_images, send_email


class SendEmailTests(TestCase):
    @override_settings(RESEND_API_KEY="re_test_123", BREVO_API_KEY="", SENDGRID_API_KEY="", EMAIL_USE_SMTP=False)
    def test_send_email_via_resend_with_inline_images(self):
        captured = {}

        class FakeResponse:
            status = 200

            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc, tb):
                return False

        def fake_urlopen(req, timeout=None):
            captured["url"] = req.full_url
            captured["timeout"] = timeout
            captured["headers"] = dict(req.header_items())
            captured["body"] = json.loads(req.data.decode("utf-8"))
            return FakeResponse()

        with patch("urllib.request.urlopen", side_effect=fake_urlopen):
            ok = send_email(
                text_html="<p>Verify</p>",
                receiver_email="user@example.com",
                subject="Email Verification",
                image_paths=["static/img/logo_connecty.jpg"],
            )

        self.assertTrue(ok)
        self.assertEqual(captured["url"], "https://api.resend.com/emails")
        self.assertEqual(captured["body"]["to"], ["user@example.com"])
        self.assertEqual(captured["body"]["subject"], "Email Verification")
        self.assertEqual(len(captured["body"]["attachments"]), 1)
        self.assertEqual(captured["body"]["attachments"][0]["content_id"], "image1")

    @override_settings(RESEND_API_KEY="", BREVO_API_KEY="", SENDGRID_API_KEY="", EMAIL_USE_SMTP=False)
    def test_send_email_without_provider_returns_false(self):
        ok = send_email(text_html="<p>Hello</p>", receiver_email="user@example.com")
        self.assertFalse(ok)

    @override_settings(RESEND_API_KEY="re_test_123", BREVO_API_KEY="", SENDGRID_API_KEY="", EMAIL_USE_SMTP=False)
    def test_send_email_handles_network_error_gracefully(self):
        with patch("urllib.request.urlopen", side_effect=urllib.error.URLError("timeout")):
            ok = send_email(text_html="<p>Hello</p>", receiver_email="user@example.com")
        self.assertFalse(ok)


class SignupTests(TestCase):
    @override_settings(RESEND_API_KEY="", BREVO_API_KEY="", SENDGRID_API_KEY="", EMAIL_USE_SMTP=False)
    def test_signup_student_succeeds_without_email_provider(self):
        resp = self.client.post(
            reverse("signup"),
            {
                "username": "testuser1",
                "fname": "Test",
                "lname": "User",
                "email": "testuser1@example.com",
                "pass1": "StrongPass123",
                "pass2": "StrongPass123",
                "statut": "student",
                "birthDateStudent": "",
                "num_inscri": "12345",
                "InscriDate": "",
                "filiere": "licence",
                "classe": "1rt",
                "group": "G1",
            },
        )
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(resp.url, reverse("signin"))
        self.assertTrue(User.objects.filter(username="testuser1").exists())
