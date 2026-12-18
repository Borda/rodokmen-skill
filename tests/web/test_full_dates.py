"""Test výběru celých dat narození a úmrtí pro stránky Předci a Rod (full_dates v tools/export_web.py).

Z kořene repozitáře, testovaný export je argument:
  python3 -I tests/web/test_full_dates.py skills/rodokmen/tools/export_web.py
  (Windows: python -I -X utf8 …)
Funkci vytáhne ze zdrojového kódu a pustí na vymyšlených údajích (pole f = fakta osoby, y = roky). Jen standardní knihovna.
"""
import ast, re, sys

src = open(sys.argv[1], encoding="utf-8").read()
fn = next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == "full_dates")
ns = {"re": re}
exec(compile(ast.Module(body=[fn], type_ignores=[]), "full_dates", "exec"), ns)
full_dates = ns["full_dates"]

# (název, fakta, pole y, očekávaný výsledek)
PRIPADY = [
    ('přesná data narození i úmrtí', ['* 16. 7. 1903 Holice', '† 10. 4. 1989'], '1903–1989', '* 16. 7. 1903 – † 10. 4. 1989'),
    ('měsíc a přibližný rok', ['† 9/1855', '* asi 1820'], '', '* asi 1820 – † 9/1855'),
    ('samotný rok narození', ['* 1810'], '1810', '* 1810'),
    ('bez narození datum křtu', ['pokřtěn 2. 7. 1777', '† 3. 4. 1800'], '', 'pokř. 2. 7. 1777 – † 3. 4. 1800'),
    ('křest z importu GEDCOM', ['* (křest) 5. 6. 1700'], '', 'pokř. 5. 6. 1700'),
    ('narozen a pokřtěn', ['* a pokřtěn 5. 6. 1700 Holice', '† před 9/1855'], '', '* 5. 6. 1700 – † před 9/1855'),
    ('otazník uvnitř data', ['* 16. (?) 4. 1882'], '', '* 16. 4. 1882 (?)'),
    ('otazník za datem', ['* 3. 5. 1900 (?)'], '', '* 3. 5. 1900 (?)'),
    ('pravděpodobně', ['pravděpodobně * 1850'], '', '* 1850 (?)'),
    ('nepotvrzeno', ['* 3. 5. 1900 nepotvrzeno'], '', '* 3. 5. 1900 (?)'),
    ('kolem a cca', ['* kolem 1750', '† cca 1810'], '', '* kolem 1750 – † cca 1810'),
    ('fakta mají přednost před polem y', ['* 12. 12. 1900', '× 1925 Holice', '† 1. 2. 1999'], '1900–1999', '* 12. 12. 1900 – † 1. 2. 1999'),
    ('chybějící úmrtí z pole y', ['* 3. 5. 1921 Holice'], '1921–1990', '* 3. 5. 1921 – † 1990'),
    ('chybějící narození z pole y', ['† 12. 5. 1750'], '1700–1750', '* 1700 – † 12. 5. 1750'),
    ('jen y: přibližný rok', [], 'asi 1764', '* asi 1764'),
    ('jen y: rozmezí', [], '1752–1786', '* 1752 – † 1786'),
    ('jen y: neznámé narození', [], '? – před 1743', '† před 1743'),
    ('jen y: žil ještě po roce', [], '– po 1921', 'žil 1921'),
    ('prázdné y i fakta', [], '', ''),
    ('chybí y', [], None, ''),
]

chyby = 0
for nazev, fakta, y, cekam in PRIPADY:
    vysl = full_dates({"f": fakta, "y": y})
    ok = vysl == cekam
    chyby += not ok
    print(("OK   " if ok else "CHYBA"), nazev, "" if ok else f"\n  čekám {cekam!r}\n  dostal {vysl!r}")
print(f"{len(PRIPADY) - chyby}/{len(PRIPADY)} prošlo")
sys.exit(1 if chyby else 0)
