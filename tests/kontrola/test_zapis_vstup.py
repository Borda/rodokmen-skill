"""tools/zapis.py: vstup s více položkami se odmítne, vnořené pole `pricina_umrti` projde.

Z kořene repozitáře: python3 -I tests/kontrola/test_zapis_vstup.py
Pracuje na dočasné kopii nástroje s vymyšlenými daty, nic se nestahuje.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ZAPIS = os.path.join(ROOT, "skills", "rodokmen", "tools", "zapis.py")


class ZapisVstup(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.tmp, "tools"))
        os.makedirs(os.path.join(self.tmp, "data"))
        shutil.copy(ZAPIS, os.path.join(self.tmp, "tools", "zapis.py"))
        self.zaznamy = os.path.join(self.tmp, "data", "zaznamy.json")
        with open(self.zaznamy, "w", encoding="utf-8", newline="\n") as f:
            json.dump([{"klic": "a_umrti_1850", "svazek": "s", "snimek": 1, "druh": "Z", "datum": "1850",
                        "nazev": "Úmrtí", "shrnuti": "x", "odkaz": "https://example.org"}], f, ensure_ascii=False, indent=1)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def spust(self, obsah, *args):
        vstup = os.path.join(self.tmp, "vstup.json")
        with open(vstup, "w", encoding="utf-8") as f:
            json.dump(obsah, f, ensure_ascii=False)
        return subprocess.run([sys.executable, "-I", "-X", "utf8", os.path.join(self.tmp, "tools", "zapis.py"),
                               "zaznamy", "a_umrti_1850", vstup, *args], cwd=self.tmp, capture_output=True,
                              text=True, encoding="utf-8")

    def vse(self):
        with open(self.zaznamy, encoding="utf-8") as f:
            return json.load(f)

    def zapsano(self):
        return self.vse()[0]

    def test_pricina_umrti_se_slouci(self):
        pricina = {"stav": "uvedena", "puvodni": "Altersschwäche", "cesky": "stařecká slabost", "jistota": "doc"}
        r = self.spust({"pricina_umrti": pricina}, "--sloucit")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(self.zapsano()["pricina_umrti"], pricina)
        self.assertEqual(self.zapsano()["druh"], "Z")

    def test_vice_polozek_najednou_se_odmitne(self):
        r = self.spust({"b_umrti_1851": {"klic": "b_umrti_1851"}, "c_umrti_1852": {"klic": "c_umrti_1852"}})
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("víc položek", r.stdout + r.stderr)
        self.assertEqual([z["klic"] for z in self.vse()], ["a_umrti_1850"])

    def test_jedina_polozka_pod_klicem_se_rozbali(self):
        r = self.spust({"a_umrti_1850": {"klic": "a_umrti_1850", "svazek": "s", "snimek": 2, "druh": "Z",
                                          "datum": "1850", "nazev": "Úmrtí", "shrnuti": "y", "odkaz": "https://example.org"}})
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(self.zapsano()["snimek"], 2)


if __name__ == "__main__":
    unittest.main()
