import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from backend.config import settings as settings_module


class SettingsEnvFileTests(unittest.TestCase):
    def setUp(self) -> None:
        settings_module.get_settings.cache_clear()

    def tearDown(self) -> None:
        settings_module.get_settings.cache_clear()

    def test_env_file_location_is_the_backend_directory(self) -> None:
        self.assertEqual(
            settings_module.BACKEND_ENV_FILE,
            Path(__file__).resolve().parent / ".env",
        )

    def test_loads_backend_env_file_by_absolute_path(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            env_file = Path(directory) / ".env"
            env_file.write_text(
                "MONGODB_URI=mongodb://from-file\nGEMINI_API_KEY=file-key\n",
                encoding="utf-8",
            )
            with (
                patch.dict(os.environ, {}, clear=True),
                patch.object(settings_module, "BACKEND_ENV_FILE", env_file),
            ):
                settings = settings_module.get_settings()

                self.assertEqual(settings.mongodb_uri, "mongodb://from-file")
                self.assertEqual(settings.gemini_api_key, "file-key")
                self.assertEqual(settings.google_api_key, "file-key")
                self.assertEqual(os.environ["GOOGLE_API_KEY"], "file-key")

    def test_process_environment_takes_precedence_over_env_file(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            env_file = Path(directory) / ".env"
            env_file.write_text(
                "MONGODB_URI=mongodb://from-file\nGEMINI_API_KEY=file-key\n",
                encoding="utf-8",
            )
            with (
                patch.dict(
                    os.environ,
                    {
                        "MONGODB_URI": "mongodb://from-process",
                        "GEMINI_API_KEY": "process-key",
                        "GOOGLE_API_KEY": "older-google-key",
                    },
                    clear=True,
                ),
                patch.object(settings_module, "BACKEND_ENV_FILE", env_file),
            ):
                settings = settings_module.get_settings()

                self.assertEqual(settings.mongodb_uri, "mongodb://from-process")
                self.assertEqual(settings.gemini_api_key, "process-key")
                self.assertEqual(settings.google_api_key, "process-key")


if __name__ == "__main__":
    unittest.main()
