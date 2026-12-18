"""Testy rejstříku projektu (skills/rodokmen/tools/rejstrik.py) nad ukázkovými daty šablony.

Každý test si založí dočasný projekt z `template/ukazka`, doplní do deníku a kontextu záludné případy
(svislítko v buňce, řádek „2b“, 6sloupcový řádek, skloňovaná jména, vygenerované podklady) a pustí nástroj.
Jen standardní knihovna, nic nestahuje. Z kořene repozitáře: python -I -X utf8 tests/rejstrik/test_rejstrik.py
"""
import json, os, shutil, sqlite3, subprocess, sys, tempfile

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SKILL = os.path.join(REPO, "skills", "rodokmen") if os.path.isdir(os.path.join(REPO, "skills")) else os.path.join(REPO, "rodokmen")
PY = [sys.executable, "-I", "-X", "utf8"]
VYSLEDKY = []

DENIK_NAVIC = """| 3 | 2026-01-02 | ARON, O Holice 1915–1925 | sn. 10–40 | sňatek Jana Nováka (č. 8) | nalezeno: přepis „Ho-\\|lice“ zalomen svislítkem | ukazka_snatek_jan_novak_josefa_pokorna_1919 |
| 3 | 2026-01-02 | ARON, Z Holice 1940–1950 | sn. 1–5 | úmrtí | duplicitní číslo řádku | — |
| 4 | 2026-01-03 | Kramerius, Holické listy sn. 3 | kovárna Jana Nováka | zmínka o kovárně Jana Nováka v Holicích | — |
| 5 | 2026-01-04 | ARON, N Holice 1880–1900 | sn. 1–49 | sourozenci | křest sestry Josefy Pokorné, otec uveden jako Pokorný | — |
"""


def projekt():
    d = tempfile.mkdtemp(prefix="rejstrik_")
    shutil.copytree(os.path.join(SKILL, "template", "ukazka"), os.path.join(d, "data"))
    os.makedirs(os.path.join(d, "tools"))
    shutil.copy(os.path.join(SKILL, "tools", "rejstrik.py"), os.path.join(d, "tools"))
    log = os.path.join(d, "data", "research_log.md")
    with open(log, encoding="utf-8") as f:
        radky = f.readlines()
    # řádek ukázky č. 3 (sčítání) by se srážel s číslem 3 z DENIK_NAVIC; testy počítají s dvěma řádky ukázky
    radky = [r for r in radky if not r.startswith("| 3 |")]
    with open(log, "w", encoding="utf-8", newline="\n") as f:
        f.writelines(radky)
        f.write(DENIK_NAVIC)
    zapis(os.path.join(d, "kontext", "pomocnici", "holice.md"),
          "# Výstup pomocníka\n\n## Holice 1890\nKovář Jan Novák má v roce 1890 dílnu u náměstí.\n")
    zapis(os.path.join(d, "kontext", "souhrn.md"), "# Souhrn\n\n## Pozemková kniha\nUnikátníslovo123 grunt čp. 112.\n")
    zapis(os.path.join(d, "kniha", "podklady", "rod_8.md"),
          "# Podklady: rod 8\n\nVygenerováno nástrojem `tools/rejstrik.py podklady` z dat projektu.\n\n## X\nGenerovaneslovo456\n")
    return d


def zapis(cesta, text):
    os.makedirs(os.path.dirname(cesta), exist_ok=True)
    with open(cesta, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def spust(d, *args):
    r = subprocess.run(PY + [os.path.join(d, "tools", "rejstrik.py"), *args], cwd=d, capture_output=True,
                       text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    return r.stdout


def db(d):
    return sqlite3.connect(os.path.join(d, "pracovni", "rejstrik.sqlite"))


def test(nazev):
    def obal(fn):
        d = projekt()
        try:
            fn(d)
            VYSLEDKY.append((nazev, None))
        except AssertionError as e:
            VYSLEDKY.append((nazev, str(e) or "assert"))
        finally:
            shutil.rmtree(d, ignore_errors=True)
        return fn
    return obal


@test("postaví rejstřík a vypíše počty")
def _(d):
    out = spust(d)
    assert "osoby:" in out and "denik: 6" in out, out


@test("svislítko \\| v buňce deníku neposune sloupce")
def _(d):
    spust(d)
    vys, cit = db(d).execute("SELECT vysledek, citace FROM denik WHERE radek=3").fetchone()
    assert "Ho-|lice" in vys and cit == "ukazka_snatek_jan_novak_josefa_pokorna_1919", (vys, cit)


@test("duplicitní číslo řádku se neztratí (3b)")
def _(d):
    spust(d)
    assert db(d).execute("SELECT count(*) FROM denik WHERE radek='3b'").fetchone()[0] == 1


@test("6sloupcový řádek (bez rozsahu) se srovná na 7 sloupců")
def _(d):
    spust(d)
    r = db(d).execute("SELECT rozsah, hledano, citace FROM denik WHERE radek=4").fetchone()
    assert r[0] == "" and r[1] == "kovárna Jana Nováka" and r[2] == "—", r


@test("citace klíče zápisu propojí řádek deníku s osobou (jistě)")
def _(d):
    spust(d)
    jak = {r[0] for r in db(d).execute("SELECT jak FROM zminky WHERE druh='denik' AND ref='3' AND cislo=8")}
    assert "citace" in jak, jak


@test("jméno v jiném pádě (Josefy Pokorné) najde osobu jako vodítko")
def _(d):
    spust(d)
    jak = {r[0] for r in db(d).execute("SELECT jak FROM zminky WHERE druh='denik' AND ref='5' AND cislo=9")}
    assert jak & {"jmeno", "jmeno_rok", "jmeno_vice"}, jak


@test("osoba 8: fakta, zápisy i řádky deníku")
def _(d):
    out = spust(d, "osoba", "8")
    assert "Jan Novák" in out and "ukazka_krest_jan_novak_1890" in out and "ř. 3" in out, out[:2000]


@test("hledej bez diakritiky najde kontext; pomocníci až na konci")
def _(d):
    out = spust(d, "hledej", "kovar novak")
    assert "pomocni" in out.lower(), out[:1500]
    assert "unikatnislovo123" in spust(d, "hledej", "Unikátníslovo123").lower().replace("í", "i").replace("á", "a")


@test("vygenerované podklady se neindexují")
def _(d):
    spust(d)
    assert "Generovaneslovo456" not in spust(d, "hledej", "Generovaneslovo456")
    n = db(d).execute("SELECT count(*) FROM texty WHERE text LIKE '%Generovaneslovo456%'").fetchone()[0]
    assert n == 0, n


@test("denik --posledni 2 vypíše jen konec")
def _(d):
    out = spust(d, "denik", "--posledni", "2")
    assert "ř. 4" in out and "ř. 5" in out and "ř. 1 " not in out, out


@test("zapis podle klíče: svazek, přepis, osoby, deník")
def _(d):
    out = spust(d, "zapis", "ukazka_krest_jan_novak_1890")
    assert "Jan Novák" in out and "ř. 1" in out, out[:1500]


@test("podklady jdou do pracovni/podklady, --do jinam")
def _(d):
    spust(d, "podklady", "osoba", "8")
    assert os.path.exists(os.path.join(d, "pracovni", "podklady", "osoba_8.md"))
    spust(d, "podklady", "osoba", "8", "--do", "kniha/podklady/rejstrik")
    assert os.path.exists(os.path.join(d, "kniha", "podklady", "rejstrik", "osoba_8.md"))
    out = spust(d, "hledej", "Podklady osoba")  # ani podklady z --do se neindexují
    assert "rejstrik/osoba_8" not in out, out


@test("změna zdroje rejstřík sám přestaví")
def _(d):
    spust(d)
    zapis(os.path.join(d, "kontext", "novy.md"), "## Nové\nNovéslovo789\n")
    assert "kontext/novy.md" in spust(d, "hledej", "Noveslovo789")


@test("data/*.md mimo výchozí seznam se indexují (ukoly.md)")
def _(d):
    zapis(os.path.join(d, "data", "ukoly.md"), "# Úkoly\n\n## Zajít do archivu\nSlovoukolu42\n")
    out = spust(d, "hledej", "Slovoukolu42")
    assert "ukoly" in out, out


BLOK = """
## 6. 1. 2026 – Holice: sňatek Jana Nováka v knize oddaných
Prošel jsem O Holice 1900–1925 (UKÁZKA) sn. 12–30. Zápis `ukazka_snatek_jan_novak_josefa_pokorna_1919` sedí.
- Unikatniblok789: poznámka v odrážce.

| 6 | 2026-01-07 | ARON, Z Holice 1940–1950 | sn. 6–9 | úmrtí | tabulka za blokem | — |
"""


def pridej_blok(d):
    with open(os.path.join(d, "data", "research_log.md"), "a", encoding="utf-8", newline="\n") as f:
        f.write(BLOK)


@test("oddíl deníku ## se indexuje: hledej, citace, osoba")
def _(d):
    pridej_blok(d)
    out = spust(d, "hledej", "Unikatniblok789")
    assert "deník §" in out, out
    jak = {r[0] for r in db(d).execute("SELECT jak FROM zminky WHERE druh='denik' AND ref LIKE '§%' AND cislo=8")}
    assert "citace" in jak, jak
    assert "§1" in spust(d, "osoba", "8")


@test("tabulka za oddílem zůstane řádkem, oddíl ji neobsahuje")
def _(d):
    pridej_blok(d)
    spust(d)
    c = db(d)
    assert c.execute("SELECT count(*) FROM denik WHERE radek=6").fetchone()[0] == 1
    r = c.execute("SELECT vysledek FROM denik WHERE radek='§1'").fetchone()
    assert r, "oddíl §1 v tabulce denik chybí"
    vys = r[0]
    assert "Unikatniblok789" in vys and "tabulka za blokem" not in vys, vys


@test("řádky deníku s textovým ID (BA-1) se indexují a jdou vypsat")
def _(d):
    with open(os.path.join(d, "data", "research_log.md"), "a", encoding="utf-8", newline="\n") as f:
        f.write("\n## Oddíl B\n\n| # | datum | zdroj | rozsah | hledáno | výsledek | citace |\n|---|---|---|---|---|---|---|\n"
                "| BA-1 | 2026-02-01 | ARON | sn. 1 | textove ID | Textoveidslovo77 | — |\n"
                "| 440 | 2026-02-02 | ARON | sn. 2 | cislo | pokracuje | — |\n")
    out = spust(d, "hledej", "Textoveidslovo77")
    assert "BA-1" in out, out
    assert "Textoveidslovo77" in spust(d, "denik", "BA-1")
    assert "ř. 440 " in spust(d, "denik", "440") and "BA-1" not in spust(d, "denik", "440")
    assert "BA-1" in spust(d, "denik", "--posledni", "2")
    assert "Žádné" not in spust(d, "denik", "1-500") and "BA-1" not in spust(d, "denik", "1-500")


@test("denik --posledni bere pořadí v souboru, i oddíly")
def _(d):
    pridej_blok(d)
    out = spust(d, "denik", "--posledni", "2")
    assert "§1 (6. 1. 2026)" in out and "ř. 6 " in out and "ř. 5 " not in out, out
    assert out.index("§1 (") < out.index("ř. 6 "), "oddíl začíná před tabulkou, která je v něm"
    assert spust(d, "denik", "--posledni", "1").startswith("ř. 6 "), "poslední v souboru je řádek 6"
    assert "§1" in spust(d, "denik", "§1") and "ř. 6 " not in spust(d, "denik", "§1")


@test("svazek najde snímky i v oddílu deníku")
def _(d):
    pridej_blok(d)
    out = spust(d, "svazek", "ukazka02")
    assert "§1" in out and "sn. 12–30" in out, out


@test("svazek pozná snímek z „kniha/snímek“ i z odkazu ?pg=, kořen portálu ne")
def _(d):
    p = os.path.join(d, "data", "svazky.json")
    with open(p, encoding="utf-8") as f:
        sv = json.load(f)
    sv["trebon_5585"] = {"archiv": "SOA Třeboň", "portal": "DigiArchiv", "svazek": "Mirotice 5 1727-1769",
                         "url": "https://digi.ceskearchivy.cz/5585"}
    sv["matricula_gmuend_01-04"] = {"archiv": "St. Pölten", "portal": "Matricula", "svazek": "Taufbuch 01-04",
                                    "url": "https://data.matricula-online.eu/de/oesterreich/st-poelten/gmuend/01-04/"}
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        json.dump(sv, f, ensure_ascii=False)
    with open(os.path.join(d, "data", "research_log.md"), "a", encoding="utf-8", newline="\n") as f:
        f.write("\n## 8. 1. 2026 – Mirotice a Gmünd\n- 5585/47 (Mirotice 5): křest z Bud.\n"
                "- https://data.matricula-online.eu/de/oesterreich/st-poelten/gmuend/01-04/?pg=51 Taufbuch.\n"
                "- 55851/3 jiná kniha.\n\n## 9. 1. 2026 – odkaz na knihu bez snímku\n"
                "- https://digi.ceskearchivy.cz/5585 jen kniha; https://digi.ceskearchivy.cz/5585/130 snímek.\n")
    out = spust(d, "svazek", "trebon_5585")
    assert "§1" in out and "sn. 47" in out and "sn. 3" not in out, out
    assert "§2" in out and "sn. 130" in out and "sn. 5585" not in out, out
    out = spust(d, "svazek", "matricula_gmuend_01-04")
    assert "§1" in out and "sn. 51" in out, out
    assert "nic – svazek" in spust(d, "svazek", "ukazka01"), "kořen portálu v url nesmí sedět na každý řádek"


@test("svazek: svazek jen v nadpisu oddílu; snímky jiné odrážky se nepřičtou")
def _(d):
    with open(os.path.join(d, "data", "research_log.md"), "a", encoding="utf-8", newline="\n") as f:
        f.write("\n## 8. 1. 2026 – ukazka01 rejstřík\n- prošel jsem rejstřík, bez výsledku.\n"
                "\n## 9. 1. 2026 – kontrola matrik\n- ukazka01: křest ověřen.\n- ukazka02 sn. 12–30: bez výsledku.\n")
    out = spust(d, "svazek", "ukazka01")
    assert "§1 (8. 1. 2026)" in out, out
    radek = [x for x in out.splitlines() if x.strip().startswith("§2 ")]
    assert radek and "sn. 12" not in radek[0].split(" – oddíl")[0], out  # snímky před „– oddíl“, za ním je jen okolí


@test("chybi a rod proběhnou")
def _(d):
    spust(d, "chybi")
    assert "Novák" in spust(d, "rod", "8")


if __name__ == "__main__":
    for nazev, chyba in VYSLEDKY:
        print(f"  [{'OK' if not chyba else 'CHYBA'}] {nazev}" + (f"\n      {chyba[:600]}" if chyba else ""))
    ok = sum(1 for _, c in VYSLEDKY if not c)
    print(f"== rejstrik: {ok} z {len(VYSLEDKY)} správně")
    sys.exit(0 if ok == len(VYSLEDKY) else 1)
