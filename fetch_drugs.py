"""Download names and synonyms of approved drugs from the public ChEMBL API."""
import json, subprocess, time

BASE = "https://www.ebi.ac.uk/chembl/api/data/molecule.json"
drugs, offset = {}, 0
while True:
    url = f"{BASE}?max_phase=4&limit=1000&offset={offset}&only=molecule_chembl_id,pref_name,molecule_synonyms"
    out = subprocess.run(["curl", "-fsS", "--max-time", "90", "--retry", "3", "-A", "incremental-drug-linker", url],
                         capture_output=True, check=True).stdout
    page = json.loads(out)
    for m in page["molecules"]:
        names = [m.get("pref_name")] + [s.get("molecule_synonym") for s in (m.get("molecule_synonyms") or [])]
        clean = sorted({" ".join(n.lower().split()) for n in names if n and 3 <= len(n) <= 40})
        if len(clean) >= 2:
            drugs[m["molecule_chembl_id"]] = clean
    offset += 1000
    if not page["page_meta"]["next"]:
        break
    time.sleep(0.5)
json.dump(drugs, open("data/drugs.json", "w"))
print(len(drugs), "drugs,", sum(map(len, drugs.values())), "names")
