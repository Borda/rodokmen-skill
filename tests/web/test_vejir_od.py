"""Test vějíře od libovolné osoby (template/web/src/lib/fan.js) proti předgenerovanému vějíři (tools/fan_chart.py --web).

Vějíř od osoby se kreslí v prohlížeči přepisem fan_chart.py do JavaScriptu. Aby se oba neroztekly (prstence, barvy, tloušťky
čar, písmo), založí test ukázkový projekt, přidá do něj předky až do 13. generace, spustí export_web.py a pro vějíř od
výchozí osoby porovná sektory a texty z fan.js se souborem generated/fan.svg. Pak zkusí vějíř od otce, od hluboko ležící
osoby a jméno s nebezpečnými znaky. Prohlížeč se nespouští, jen Node.
Z kořene repozitáře:
  python3 -I tests/web/test_vejir_od.py skills/rodokmen
"""
import json, os, re, shutil, subprocess, sys, tempfile

SKILL = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "skills/rodokmen")
vysledky = []
EMPTY = "#ECE8E0"


def check(nazev, ok, detail=""):
    vysledky.append(bool(ok))
    print(f"[{'OK ' if ok else 'CHYBA'}] {nazev}{'' if ok else '  ' + str(detail)[:900]}", flush=True)


HARNESS = r"""
import { readFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
const [, , fanjs, site, svgfile] = process.argv;
const { renderFan } = await import(pathToFileURL(fanjs).href);
const s = JSON.parse(readFileSync(site, 'utf8'));
// stejné složení dat jako template/web/src/pages/vejir.astro (byK včetně zrcadlených čísel)
const byK = Object.fromEntries([...Object.values(s.people).map((p) => [p.k, p]),
  ...Object.entries(s.aliases ?? {}).map(([k, slug]) => [Number(k), s.people[slug]])]);
const data = Object.fromEntries(Object.entries(byK).map(([k, p]) => [k, { name: p.name, years: p.years || '', st: p.st, href: `/osoba/${p.slug}/`, slug: p.slug }]));
const lineNames = Object.fromEntries(Object.values(s.lines).map((l) => [l.k, l.name]));
const sectors = (x) => [...x.matchAll(/<(?:path|circle)[^>]*\sfill="(#[0-9A-Fa-f]{6})"[^>]*stroke[^>]*>/g)].map((m) => m[0].replace(/\s+/g, ' '));
const texts = (x) => [...x.matchAll(/<text[^>]*>(.*?)<\/text>/g)].map((m) => m[1].replace(/<[^>]+>/g, ''));
const stat = readFileSync(svgfile, 'utf8');
const full = renderFan(data, 1, lineNames);
const father = renderFan(data, 2, lineNames);
const deep = renderFan(data, 4096 + 5 >> 3, lineNames);   // osoba ve 10. generaci
const evil = renderFan({ 1: { name: '<img src=x onerror=1>&"\'', years: '', st: 'fam', href: '/osoba/x"y/', slug: 'x' } }, 1, {});
console.log(JSON.stringify({
  staticSectors: sectors(stat), fullSectors: sectors(full), staticTexts: texts(stat), fullTexts: texts(full),
  fatherSectors: sectors(father).length, fatherTexts: texts(father), fatherBad: /NaN|undefined/.test(father),
  deepSectors: sectors(deep).length, deepBad: /NaN|undefined/.test(deep), fullBad: /NaN|undefined/.test(full),
  evil, viewBox: full.match(/viewBox="([^"]+)"/)[1],
}));
"""


def main():
    if not shutil.which("node"):
        sys.exit("Test potřebuje Node (stejně jako web).")
    tmp = tempfile.mkdtemp(prefix="vejir-od-")
    projekt = os.path.join(tmp, "p")
    py = [sys.executable, "-I", "-X", "utf8"]
    r = subprocess.run(py + [os.path.join(SKILL, "tools", "novy_projekt.py"), projekt, "--ukazka"], capture_output=True, text=True)
    check("ukázkový projekt založen", r.returncode == 0, r.stderr)
    # předci až do 13. generace (řetěz od jedné osoby v každé hluboké generaci)
    with open(os.path.join(projekt, "data", "osoby.py"), "a", encoding="utf-8") as f:
        f.write("\nfor _g in (11, 12, 13):\n    _k = (1 << _g) + 5\n    while _k > 1:\n"
                "        if _k not in P:\n            P[_k] = {'n': f'Předek {_k}', 'y': '1700–1760', 'st': 'fam', 'f': ['* 1700 Holice']}\n"
                "        _k >>= 1\n")
    r = subprocess.run(py + [os.path.join(projekt, "tools", "export_web.py")], capture_output=True, text=True, cwd=projekt)
    check("export_web.py proběhl i s 13 generacemi", r.returncode == 0, r.stdout + r.stderr)
    site = os.path.join(projekt, "web", "src", "data", "site.json")
    svg = os.path.join(projekt, "web", "src", "generated", "fan.svg")
    check("vznikl site.json a fan.svg", os.path.exists(site) and os.path.exists(svg))
    harness = os.path.join(tmp, "harness.mjs")
    open(harness, "w", encoding="utf-8").write(HARNESS)
    r = subprocess.run(["node", harness, os.path.join(SKILL, "template", "web", "src", "lib", "fan.js"), site, svg],
                       capture_output=True, text=True, cwd=tmp)
    check("fan.js se spustí v Node", r.returncode == 0, r.stderr)
    if r.returncode != 0:
        return
    o = json.loads(r.stdout)
    sa, sb = o["staticSectors"], o["fullSectors"]
    check("vějíř od výchozí osoby není prázdný", len(sb) > 100, len(sb))
    chybi = [x for x in sb if x not in sa]
    check("každý sektor z fan.js je i v předgenerovaném vějíři (prstence, barvy, čáry)", not chybi, chybi[:2])
    navic = [x for x in sa if x not in sb and EMPTY not in x]
    check("v předgenerovaném vějíři chybí jen prázdné sektory (nezveřejněný předek „neuveden“)", not navic, navic[:2])
    check("sektory 11.–13. generace mají tenkou čáru 0.4", any('stroke-width="0.4"' in x for x in sb))
    tb = o["fullTexts"]
    chybi_t = [t for t in tb if t not in o["staticTexts"]]
    check("každý text z fan.js je i v předgenerovaném vějíři", not chybi_t, chybi_t[:3])
    check("vějíř od výchozí osoby bez NaN a undefined", not o["fullBad"])
    check("vějíř od otce má sektory a bez NaN", o["fatherSectors"] > 10 and not o["fatherBad"], o["fatherSectors"])
    check("střed vějíře od otce nese jeho jméno", "Josef Novák" in o["fatherTexts"], o["fatherTexts"][:3])
    check("vějíř od hluboko ležící osoby bez NaN", o["deepSectors"] > 0 and not o["deepBad"], o["deepSectors"])
    ev = o["evil"]
    check("jméno a odkaz s nebezpečnými znaky jsou v SVG zakódované",
          "<img" not in ev and "onerror=1>" not in ev and 'href="/osoba/x"y/"' not in ev, ev[:400])
    shutil.rmtree(tmp, ignore_errors=True)


main()
print(f"\n{sum(vysledky)} z {len(vysledky)} v pořádku")
sys.exit(0 if all(vysledky) else 1)
