"""Accuracy of 100 random links from held-out abstracts, with and without the excluded names."""
import contextlib, csv, io, json, zlib

with contextlib.redirect_stdout(io.StringIO()):
    import sample  # rebuilds the same sample; it prints it for checking

with open("data/link_checks.csv", newline="") as f:
    checks = list(csv.DictReader(f))
stop = set(open("stopnames.txt").read().split("\n"))
kept = [c for c in checks if c["name"] not in stop]
report = {"sampled": len(checks), "correct_without_exclusions": sum(int(c["correct"]) for c in checks),
          "links_kept_with_exclusions": len(kept), "correct_with_exclusions": sum(int(c["correct"]) for c in kept)}
print(json.dumps(report))
