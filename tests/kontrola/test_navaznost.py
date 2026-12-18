"""Kontrola časové návaznosti v kontrola.py: nesedící data se ohlásí a pole `overeno` upozornění vypne.

Zakládá ukázkový projekt v dočasné složce a spouští jeho `tools/kontrola.py` (bez sítě)."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2] / "skills" / "rodokmen"
PY = [sys.executable, "-I", "-X", "utf8"]


def kontrola(projekt):
    r = subprocess.run(PY + [str(projekt / "tools" / "kontrola.py")], capture_output=True, text=True,
                       encoding="utf-8", cwd=projekt)
    return r.stdout + r.stderr


class NavaznostTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.projekt = Path(cls.tmp.name) / "projekt"
        r = subprocess.run(PY + [str(SKILL / "tools" / "novy_projekt.py"), str(cls.projekt), "--ukazka"],
                           capture_output=True, text=True, encoding="utf-8")
        assert r.returncode == 0, r.stderr
        cls.osoby = (cls.projekt / "data" / "osoby.py").read_text(encoding="utf-8")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def zapis(self, text):
        (self.projekt / "data" / "osoby.py").write_text(text, encoding="utf-8")

    def tearDown(self):
        self.zapis(self.osoby)

    def test_ukazka_bez_upozorneni_na_navaznost(self):
        self.assertNotIn("časová návaznost", kontrola(self.projekt))

    def test_otec_zemrely_pred_narozenim_ditete_se_ohlasi(self):
        self.zapis(self.osoby.replace("'† 1944 Holice'", "'† 1900 Holice'", 1))
        out = kontrola(self.projekt)
        self.assertIn("časová návaznost u osoby 4: Jan Novák zemřel 1900", out)
        self.assertIn('do overeno: "otec-zemrel"', out)

    def test_overeno_upozorneni_vypne(self):
        text = self.osoby.replace("'† 1944 Holice'", "'† 1900 Holice'", 1)
        text = text.replace("\n 4: {", "\n 4: {'overeno': {'otec-zemrel': 'posmrtné dítě, potvrzuje křest'}, ", 1)
        self.zapis(text)
        self.assertNotIn("časová návaznost u osoby 4", kontrola(self.projekt))

    def test_neznamy_klic_overeno_se_ohlasi(self):
        self.zapis(self.osoby.replace("\n 4: {", "\n 4: {'overeno': {'nesmysl': 'x'}, ", 1))
        self.assertIn("overeno – neznámé pravidlo 'nesmysl'", kontrola(self.projekt))


if __name__ == "__main__":
    unittest.main()
