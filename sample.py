"""Draw random links from the abstracts that were NOT used to choose the excluded names."""
import json, random, zlib

from linker import TOKEN, Linker, pairs_from

drugs = json.load(open("data/drugs.json"))
papers = json.load(open("data/papers.json"))
linker = Linker()
linker.update_dictionary(pairs_from(drugs))  # no exclusions: they are applied when scoring
linker.add_documents({k: p["title"] + ". " + p["abstract"] for k, p in papers.items() if zlib.crc32(k.encode()) % 2})
random.seed(5)
for n, (pmid, position, name, _) in enumerate(random.sample(linker.results(), 100), 1):
    words = TOKEN.findall((papers[pmid]["title"] + ". " + papers[pmid]["abstract"]).lower())
    size = len(name.split())
    print(n, pmid, f"[{name}]", " ".join(words[max(0, position - 6):position]), "*", " ".join(words[position + size:position + size + 6]))
