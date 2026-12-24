"""Exercise the optional CLI catalog offline with a simulated stdio peer."""
from io import StringIO
import json
from pathlib import Path
from types import SimpleNamespace
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "mailpilot" / "scripts"))
from catalog import list_local
from install import VERSION


class CatalogTest(unittest.TestCase):
    def peer(self, *pages):
        responses = [json.dumps({"id": index + 1, "result": page})
                     for index, page in enumerate([{}, *pages])]
        return SimpleNamespace(stdin=StringIO(), stdout=StringIO("\n".join(responses)))

    def test_catalog_reads_all_pages_and_excludes_hidden(self):
        def row(name):
            return {"id": name, "supportedReasoningEfforts": [{"reasoningEffort": "low"}]}
        cli = self.peer({"data": [row("m1")], "nextCursor": "next"},
                        {"data": [{**row("m2"), "hidden": True}, row("m3")]})
        self.assertEqual(list_local(cli, "models"), {"m1": ["low"], "m3": ["low"]})
        sent = [json.loads(line) for line in cli.stdin.getvalue().splitlines()]
        self.assertEqual(sent[0]["params"]["clientInfo"]["version"], VERSION)
        self.assertEqual(sent[-1]["params"]["cursor"], "next")
        self.assertEqual([r["method"] for r in sent],
                         ["initialize", "initialized", "model/list", "model/list"])

    def test_only_mailpilot_discovery(self):
        cli = self.peer({"data": [{"skills": [{"name": "other"}, {"name": "mailpilot", "enabled": True}]}]})
        result = list_local(cli, "discovery")
        self.assertEqual([s["name"] for s in result], ["mailpilot"])
        self.assertTrue(result[0]["enabled"])
