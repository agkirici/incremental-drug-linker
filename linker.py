"""Link drug mentions in abstracts to ChEMBL IDs, and re-link only what a dictionary change can affect."""
import hashlib, re, sqlite3

TOKEN = re.compile(r"[a-z0-9]+")
MAX_WORDS = 6

SCHEMA = """
CREATE TABLE IF NOT EXISTS docs (id INTEGER PRIMARY KEY, pmid TEXT UNIQUE, hash TEXT, tokens TEXT);
CREATE VIRTUAL TABLE IF NOT EXISTS search USING fts5(tokens);
CREATE TABLE IF NOT EXISTS names (name TEXT, drug TEXT, PRIMARY KEY (name, drug));
CREATE TABLE IF NOT EXISTS mentions (doc INTEGER, position INTEGER, name TEXT, drugs TEXT);
CREATE INDEX IF NOT EXISTS mentions_doc ON mentions (doc);
CREATE INDEX IF NOT EXISTS mentions_name ON mentions (name);
"""


def normalise(text):
    return " ".join(TOKEN.findall(text.lower()))


def pairs_from(drugs, stop=frozenset()):
    """{drug id: [names]} -> set of (normalised name, drug id), without names too short or too common."""
    pairs = set()
    for drug, names in drugs.items():
        for raw in names:
            name = normalise(raw)
            if len(name) >= 4 and not name.isdigit() and len(name.split()) <= MAX_WORDS and name not in stop:
                pairs.add((name, drug))
    return pairs


class Linker:
    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path)
        self.db.executescript(SCHEMA)
        self.dictionary = {}
        for name, drug in self.db.execute("SELECT name, drug FROM names"):
            self.dictionary.setdefault(name, set()).add(drug)

    def link_doc(self, doc, tokens):
        """Longest match first, left to right."""
        words, found, i = tokens.split(), [], 0
        while i < len(words):
            for size in range(min(MAX_WORDS, len(words) - i), 0, -1):
                name = " ".join(words[i:i + size])
                if name in self.dictionary:
                    found.append((doc, i, name, ",".join(sorted(self.dictionary[name]))))
                    i += size
                    break
            else:
                i += 1
        self.db.execute("DELETE FROM mentions WHERE doc = ?", (doc,))
        self.db.executemany("INSERT INTO mentions VALUES (?, ?, ?, ?)", found)

    def add_documents(self, texts):
        """{pmid: text}. Unchanged documents are skipped. Returns how many were linked."""
        linked = 0
        with self.db:
            for pmid, text in texts.items():
                digest = hashlib.sha256(text.encode()).hexdigest()
                row = self.db.execute("SELECT id, hash FROM docs WHERE pmid = ?", (pmid,)).fetchone()
                if row and row[1] == digest:
                    continue
                tokens = normalise(text)
                if row:
                    doc = row[0]
                    self.db.execute("UPDATE docs SET hash = ?, tokens = ? WHERE id = ?", (digest, tokens, doc))
                    self.db.execute("DELETE FROM search WHERE rowid = ?", (doc,))
                else:
                    doc = self.db.execute("INSERT INTO docs (pmid, hash, tokens) VALUES (?, ?, ?)",
                                          (pmid, digest, tokens)).lastrowid
                self.db.execute("INSERT INTO search (rowid, tokens) VALUES (?, ?)", (doc, tokens))
                self.link_doc(doc, tokens)
                linked += 1
        return linked

    def update_dictionary(self, pairs):
        """Replace the dictionary with `pairs`. Returns how many documents had to be re-linked."""
        old = {(n, d) for n, drugs in self.dictionary.items() for d in drugs}
        added, removed = pairs - old, old - pairs
        changed = {name for name, _ in added | removed}
        self.dictionary = {}
        for name, drug in pairs:
            self.dictionary.setdefault(name, set()).add(drug)
        with self.db:
            self.db.executemany("DELETE FROM names WHERE name = ? AND drug = ?", removed)
            self.db.executemany("INSERT INTO names VALUES (?, ?)", added)
            affected = set()
            if self.db.execute("SELECT 1 FROM docs LIMIT 1").fetchone():
                for name in changed:  # only a document containing a changed name can get a different result
                    affected.update(r[0] for r in self.db.execute(
                        "SELECT rowid FROM search WHERE search MATCH ?", (f'"{name}"',)))
            for doc in affected:
                tokens = self.db.execute("SELECT tokens FROM docs WHERE id = ?", (doc,)).fetchone()[0]
                self.link_doc(doc, tokens)
        return len(affected)

    def results(self):
        return self.db.execute("""SELECT pmid, position, name, drugs FROM mentions
                                  JOIN docs ON docs.id = mentions.doc ORDER BY pmid, position""").fetchall()
