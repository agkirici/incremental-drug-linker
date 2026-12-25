"""Link every abstract, then measure what a dictionary update costs compared with starting again."""
import json, random, time
from pathlib import Path

from linker import Linker, pairs_from

HERE = Path(__file__).parent


def timed(action):
    start = time.perf_counter()
    value = action()
    return value, time.perf_counter() - start


def main():
    drugs = json.loads((HERE / "data" / "drugs.json").read_text())
    papers = json.loads((HERE / "data" / "papers.json").read_text())
    texts = {k: p["title"] + ". " + p["abstract"] for k, p in papers.items()}
    stop = frozenset((HERE / "stopnames.txt").read_text().split("\n"))
    pairs = pairs_from(drugs, stop)

    random.seed(3)
    held_back = set(random.sample(sorted(pairs), 200))  # arrives later, as a dictionary update
    mentioned = Linker()
    mentioned.update_dictionary(pairs)
    mentioned.add_documents(texts)
    seen = sorted({(r[2], d) for r in mentioned.results() for d in r[3].split(",")})
    held_back |= set(random.sample(seen, min(10, len(seen))))  # make sure the update changes something

    linker = Linker()
    linker.update_dictionary(pairs - held_back)
    _, full_seconds = timed(lambda: linker.add_documents(texts))
    relinked, update_seconds = timed(lambda: linker.update_dictionary(pairs))
    again, _ = timed(lambda: linker.add_documents(texts))
    results = linker.results()
    report = {
        "abstracts": len(texts), "dictionary_entries": len(pairs),
        "mentions": len(results), "abstracts_with_a_drug": len({r[0] for r in results}),
        "distinct_names_found": len({r[2] for r in results}),
        "ambiguous_mentions": sum("," in r[3] for r in results),
        "full_link_seconds": round(full_seconds, 2),
        "update_entries": len(held_back), "update_relinked_abstracts": relinked,
        "update_seconds": round(update_seconds, 2),
        "relinked_when_nothing_changed": again,
        "incremental_equals_full_rebuild": results == mentioned.results(),
    }
    print(json.dumps(report, indent=2))
    (HERE / "results.json").write_text(json.dumps(report, indent=2))
    return results, texts


if __name__ == "__main__":
    main()
