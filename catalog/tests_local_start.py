from io import StringIO
from unittest.mock import patch

from django.conf import settings
from django.core.management import call_command
from django.test import TestCase, override_settings


class LocalStartTests(TestCase):
    def test_local_start_allows_emulator_and_preserves_configured_hosts(self):
        with patch("catalog.management.commands.start_local.call_command") as child_command:
            for hosts in (["localhost", "shop.test"], ["localhost", "10.0.2.2"]):
                with self.subTest(hosts=hosts), override_settings(DEBUG=True, ALLOWED_HOSTS=hosts):
                    call_command("start_local", stdout=StringIO())
                    self.assertEqual(settings.ALLOWED_HOSTS, list(dict.fromkeys([*hosts, "10.0.2.2"])))
            child_command.assert_any_call("runserver", "127.0.0.1:8000")
