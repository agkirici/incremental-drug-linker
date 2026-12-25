"""Download PubMed records about T-cell receptors and antigens with NCBI's public E-utilities."""
import json, subprocess, sys, time, xml.etree.ElementTree as ET
from pathlib import Path

BASE = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
QUERY = '"T-cell receptor"[tiab] AND (epitope[tiab] OR antigen-specific[tiab]) AND hasabstract AND english[lang]'
OUT = Path(__file__).parent / "data" / "papers.json"


def get(script, **params):
    args = ["curl", "-fsS", "--max-time", "90", "--retry", "3", "-G", BASE + script]
    for key, value in {**params, "db": "pubmed", "tool": "incremental-drug-linker"}.items():
        args += ["--data-urlencode", f"{key}={value}"]
    return subprocess.run(args, capture_output=True, check=True).stdout


def parse(xml):
    for article in ET.fromstring(xml).iter("PubmedArticle"):
        pmid = article.findtext(".//MedlineCitation/PMID")
        title = article.find(".//ArticleTitle")
        parts = article.findall(".//Abstract/AbstractText")
        if pmid and title is not None and parts:
            yield pmid, {"title": "".join(title.itertext()).strip(),
                         "abstract": " ".join("".join(p.itertext()).strip() for p in parts)}


def main(total=2000):
    ids = json.loads(get("esearch.fcgi", term=QUERY, retmax=total, retmode="json", sort="pub_date"))["esearchresult"]["idlist"]
    papers = {}
    for start in range(0, len(ids), 200):
        papers.update(parse(get("efetch.fcgi", id=",".join(ids[start:start + 200]), retmode="xml")))
        time.sleep(0.5)  # stay well under NCBI's rate limit
    OUT.write_text(json.dumps(papers))
    print(len(papers), "papers saved")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 2000)
