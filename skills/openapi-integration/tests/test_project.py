"""Exercise the public CLIs in disposable customer folders."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ProjectTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="mock customer ")
        self.addCleanup(temp.cleanup)
        self.project = Path(temp.name)
        self.env = self.project / "minigame.env"
        self.git("init", "-q")

    def git(self, *args):
        subprocess.run(["git", "-C", str(self.project), *args], check=True,
                       capture_output=True, timeout=15)

    def run_cli(self, command, *args, code=0):
        p = subprocess.run([sys.executable, "-B", str(ROOT / "scripts" / command),
                            str(self.project), *args], capture_output=True,
                           text=True, timeout=20, cwd=self.project)
        self.assertEqual(p.returncode, code)
        self.assertNotIn("do-not-echo", p.stdout + p.stderr)
        self.assertNotIn("98765432109876543210", p.stdout + p.stderr)
        return p.stdout

    def check(self, *args, code=2):
        return json.loads(self.run_cli("check_env.py", "--components", "bigCard:HOME",
                                       "bigCard:FOOT", *args, code=code))

    def populate(self, mode="test"):
        self.env.write_text("UNITE_CLIENT_ID=98765432109876543210\n"
                            "UNITE_SECRET_KEY=do-not-echo=value\n"
                            "UNITE_BIG_CARD_SLOT_ID__HOME=example-a\n"
                            "UNITE_BIG_CARD_SLOT_ID__FOOT=example-b\n"
                            f"UNITE_ENVIRONMENT={mode}\n", encoding="utf-8-sig")

    def test_missing_read_only_and_init_no_overwrite(self):
        view = self.check()
        self.assertIn("UNITE_ENVIRONMENT", view["missing"])
        self.assertFalse((self.project / ".gitignore").exists())
        sample = self.project / "minigame.env.sample"
        sample.write_text("customer sample", encoding="utf-8")
        self.populate()
        original = self.env.read_bytes()
        self.assertEqual(self.check()["git"], "not-ignored")
        for _ in range(2):
            self.assertTrue(self.check("--init", code=0)["ready"])
        self.assertEqual(sample.read_text(), "customer sample")
        self.assertEqual(original, self.env.read_bytes())
        self.assertEqual((self.project / ".gitignore").read_text().count("/minigame.env"), 1)

    def test_real_index_beats_ignore(self):
        self.populate()
        self.git("add", "-f", "--", "minigame.env")
        self.assertEqual(self.check("--init")["git"], "tracked")

    def test_readiness_and_declarative_syntax(self):
        self.check("--init")
        self.assertFalse(self.env.exists())
        for mode in ("DEV", "PROD", "test", "prod"):
            self.populate(mode)
            self.assertTrue(self.check(code=0)["ready"])
        self.populate("")
        self.assertEqual(self.check()["missing"], ["UNITE_ENVIRONMENT"])
        self.populate("staging")
        self.assertEqual(self.check()["invalid_lines"], [5])
        self.populate()
        with self.env.open("a", encoding="utf-8") as f:
            f.write("UNITE_CLIENT_ID=bad\nmalformed\n")
        self.assertEqual(self.check()["invalid_lines"], [6, 7])
        self.populate()
        self.env.write_text(self.env.read_text(encoding="utf-8-sig").replace(
            "do-not-echo=value", "$(touch marker)"), encoding="utf-8")
        self.assertFalse(self.check()["ready"])
        self.assertFalse((self.project / "marker").exists())

    def test_inventory_only_exposes_locations_and_symbols(self):
        self.populate()
        (self.project / "views").mkdir()
        (self.project / "views/Home.vue").write_text(
            "createMiniGame({apiKey:'do-not-echo'})\nfetch('/openapi/v4/game/slot')\n")
        (self.project / "AndroidManifest.xml").touch()
        (self.project / "Main.swift").write_text("import SwiftUI\n")
        (self.project / "node_modules").mkdir()
        (self.project / "node_modules/leak.js").write_text("GameSlotSdk")
        output = self.run_cli("inventory.py")
        for expected in ["views/Home.vue", "createMiniGame", "AndroidManifest.xml",
                         "SwiftUI", "slot-http", "minigame.env"]:
            self.assertIn(expected, output)
        self.assertNotIn("leak.js", output)
        self.assertNotIn("GameSlotSdk", output)

    def test_refuse_linked_env(self):
        target = self.project / "private"
        target.write_text("do-not-echo")
        try:
            self.env.symlink_to(target)
        except OSError:
            # Windows may disallow symlinks. Exercise the same guard via a hard link.
            self.env.hardlink_to(target)
        self.run_cli("check_env.py", "--init", code=1)
        self.assertFalse((self.project / ".gitignore").exists())
