"""Run with .venv/bin/python scripts/check_inquiry_concurrency.py; uses only a temporary SQLite file."""
import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from threading import Barrier
from time import sleep


def main():
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "deco.settings")
    from django.conf import settings

    with TemporaryDirectory(prefix="deco-inquiry-concurrency-") as directory:
        # Set the file before Django can open a connection, never touch db.sqlite3.
        settings.DATABASES["default"]["NAME"] = str(Path(directory) / "test.sqlite3")
        import django
        django.setup()
        from django.core.cache import cache
        from django.core.management import call_command
        from django.db import connections
        from django.test import Client
        from catalog.models import Inquiry, SiteConfig

        call_command("migrate", verbosity=0)
        SiteConfig.get_solo()
        rounds = 10
        try:
            for existing in (False, True):
                for round_number in range(rounds):
                    Inquiry.objects.all().delete()
                    if existing:
                        Inquiry.objects.create(contact_name="首次询盘", phone="13812345678", city="杭州")
                    cache.clear()
                    start = Barrier(2)

                    def worker(index):
                        connection = connections["default"]
                        connection.ensure_connection()
                        delayed = False

                        def hold_first_read(execute, sql, params, many, context):
                            nonlocal delayed
                            result = execute(sql, params, many, context)
                            if not delayed and sql.startswith("SELECT") and 'FROM "catalog_inquiry"' in sql:
                                delayed = True
                                # Amplify real lock contention; no barrier after acquiring a transaction lock.
                                sleep(0.05)
                            return result

                        try:
                            start.wait(timeout=5)
                            with connection.execute_wrapper(hold_first_read):
                                response = Client().post("/api/inquiries/", json.dumps({
                                    "contact_name": f"并发访客{index}", "phone": "13812345678", "city": "杭州",
                                    "category_intent": "curtain", "privacy_consent": True,
                                }), content_type="application/json", REMOTE_ADDR=f"10.0.0.{index}")
                            assert response.status_code in (200, 201), response.status_code
                            assert response.json()["success"] is True, response.json()
                            return response.status_code
                        finally:
                            connection.close()

                    with ThreadPoolExecutor(max_workers=2) as executor:
                        statuses = list(executor.map(worker, (1, 2)))
                    assert Inquiry.objects.count() == 1, "Concurrent requests created multiple inquiries"
                    inquiry = Inquiry.objects.get()
                    expected_duplicates = 2 if existing else 1
                    assert inquiry.duplicate_count == expected_duplicates, inquiry.duplicate_count
                    assert sorted(statuses) == ([200, 200] if existing else [200, 201]), statuses
                    print(f"{'existing' if existing else 'new'} round {round_number + 1}: "
                          f"statuses={sorted(statuses)}, rows=1, duplicate_count={inquiry.duplicate_count}")
        finally:
            connections.close_all()
    print(f"PASS: {rounds * 2} rounds, {rounds * 4} successful concurrent requests; temporary database removed.")


if __name__ == "__main__":
    main()
