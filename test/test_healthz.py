"""/healthz 探针测试：存活返回＋不被 SPA 兜底路由吞掉。"""

import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from src.api.app import create_app
from src.graph.checkpointing import build_checkpoint_bundle
from src.llm.config import CheckpointSettings
from src.repositories.sessions.sqlite import SQLiteSessionRepository
from src.repositories.settings.json import SettingsRepository


class HealthzTest(unittest.TestCase):
    def test_healthz_ok_and_not_swallowed_by_spa(self):
        with tempfile.TemporaryDirectory() as tmp:
            app = create_app(
                settings_repo=SettingsRepository(initial={}),
                sessions_repo=SQLiteSessionRepository(storage_root=Path(tmp)),
                checkpoint_bundle=build_checkpoint_bundle(CheckpointSettings(backend="memory")),
            )
            client = TestClient(app)
            response = client.get("/healthz")
            self.assertEqual(response.status_code, 200)
            body = response.json()
            self.assertEqual(body["status"], "ok")
            self.assertIn("version", body)
            self.assertIn("commit", body)


if __name__ == "__main__":
    unittest.main()
