"""Test stránek míst: export_web.py přidá k místům „slug“ a „timeline“, k osobám „places“.

Založí ukázkový projekt v dočasné složce, přidá obce s vymyšlenými názvy a spustí export (bez sítě).
Z kořene repozitáře:
  python3 -I tests/web/test_misto.py skills/rodokmen
  (Windows: python -I -X utf8 …)
"""
import json, os, shutil, subprocess, sys, tempfile

SKILL = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "skills/rodokmen")
vysledky = []


def check(nazev, ok, detail=""):
    vysledky.append(bool(ok))
    print(f"[{'OK ' if ok else 'CHYBA'}] {nazev}{'' if ok else '  ' + str(detail)[:800]}", flush=True)


tmp = tempfile.mkdtemp()
try:
    projekt = os.path.join(tmp, "projekt")
    r = subprocess.run([sys.executable, "-I", "-X", "utf8", os.path.join(SKILL, "tools", "novy_projekt.py"), projekt, "--ukazka"],
                       capture_output=True, text=True)
    check("ukázkový projekt založen", r.returncode == 0, r.stderr)

    cesta = os.path.join(projekt, "data", "mista.json")
    mista = json.load(open(cesta, encoding="utf-8"))
    # názvy lišící se jen diakritikou mají stejný základ adresy; hypotéza nemá osu
    mista["Řepy"] = {"re": "Řep", "lat": 50.1, "lon": 15.9, "hypoteza": True, "rod": 8}
    mista["Repy"] = {"re": "Rep", "lat": 50.2, "lon": 15.8, "hypoteza": True, "rod": 9}
    json.dump(mista, open(cesta, "w", encoding="utf-8"), ensure_ascii=False)

    r = subprocess.run([sys.executable, "-I", "-X", "utf8", os.path.join(projekt, "tools", "export_web.py")],
                       capture_output=True, encoding="utf-8", errors="replace", cwd=projekt)
    check("export proběhl", r.returncode == 0, r.stderr)
    site = json.load(open(os.path.join(projekt, "web", "src", "data", "site.json"), encoding="utf-8"))
    places = {p["name"]: p for p in site["places"]}
    slugy = [p["slug"] for p in site["places"]]
    check("každé místo má neprázdný slug", all(slugy), slugy)
    check("slugy jsou jedinečné i při stejném základu", len(set(slugy)) == len(slugy), slugy)
    check("Řepy a Repy mají různé stránky", "Řepy" in places and "Repy" in places and places["Řepy"]["slug"] != places["Repy"]["slug"],
          [(n, places[n]["slug"]) for n in ("Řepy", "Repy") if n in places])
    check("hypotéza nemá časovou osu", places["Řepy"]["timeline"] == [], places["Řepy"]["timeline"])
    holice = places["Holice"]
    check("Holice mají na ose lidi s roky a událostmi",
          holice["timeline"] and all(set(t) == {"slug", "line", "life", "events"} for t in holice["timeline"]), holice["timeline"][:1])
    ev = [e for t in holice["timeline"] for e in t["events"]]
    check("značky událostí jsou jen * × † ·", ev and {e["sign"] for e in ev} <= set("*×†·"), {e["sign"] for e in ev})
    check("události mají rok nebo None a text", all(e["text"] and (e["year"] is None or isinstance(e["year"], int)) for e in ev), ev[:2])
    osoby_s_misty = [p for p in site["people"].values() if p.get("places")]
    check("osoba má odkazy na místa se slugem a názvem",
          osoby_s_misty and all(set(m) == {"slug", "name"} for p in osoby_s_misty for m in p["places"]), osoby_s_misty[:1])
    check("odkazy osob vedou na existující místa",
          all(m["slug"] in slugy for p in osoby_s_misty for m in p["places"]))
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print(f"\n{sum(vysledky)} z {len(vysledky)} v pořádku")
sys.exit(0 if all(vysledky) else 1)
