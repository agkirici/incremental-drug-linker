# Incremental drug linker

Finds drug names in PubMed abstracts and links them to ChEMBL IDs. When the drug dictionary changes, it
re-links only the abstracts the change can affect instead of processing everything again.

## How
- The dictionary is every name and synonym of approved drugs in ChEMBL; longest match wins.
- A full-text index (SQLite FTS5) finds the abstracts that contain an added or removed name.
- Unchanged abstracts are skipped by content hash.
- A test checks that an incremental update gives exactly the same links as a full rebuild.

## Results on 1,999 abstracts
| | |
|---|---|
| Dictionary entries | 36,092 |
| Links found | 689 in 305 abstracts |
| Update of 210 dictionary entries | 14 abstracts re-linked instead of 1,999 |

## Accuracy
100 random links from one half of the abstracts were checked. Without exclusions 51 of 100 were correct
(product names such as "Murine" and "Success" are also ordinary words). With the excluded names
(stopnames.txt), 51 of the 52 remaining were correct. I picked the exclusions by hand from the most frequent
names across all abstracts, so this check is not fully independent.

## Limits
- The checks were made by a large language model (Claude), not an expert, and the list of exclusions is
  hand-picked. Recall (drugs that were missed) is not measured.
- Tested on about 2,000 abstracts about T-cell receptors, not on millions of documents.
- Exact dictionary matching only: misspellings and unlisted names are missed.

## Run
Python 3.9 or newer, standard library only.

    python3 fetch_drugs.py && python3 fetch_papers.py
    python3 run.py
    python3 score.py      # the accuracy check (matches only if the downloaded data has not changed)
    python3 -m unittest

Data: ChEMBL (CC BY-SA 3.0) and PubMed, not stored here. Built with an AI assistant.
