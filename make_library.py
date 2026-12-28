"""Makes data/kb.sqlite, the question library that 7etah searches before it asks the AI.

    python make_library.py                 an empty library: the AI works out every question itself
    python make_library.py example.csv     a library with your own questions

The table (CSV, for example saved by Excel) needs the columns subject, question and answer.
Optional columns:
    exam, number    where the question comes from
    solution        the steps that 7etah shows at once
    topic           a code from app/los.py such as PH.2.03, for the topics in the Practice tab
    file, page      a PDF and its page, for the button "Open the page"
Write the choices into the question: "... A) 1 A  B) 2 A  C) 3 A  D) 4 A". The answer can be just the letter.
In Excel, save the table as "CSV UTF-8", otherwise signs such as Ω get lost.
"""
import collections, csv, io, os, re, sqlite3, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "app"))
from kb import content, split_options
from los import LOS, SUBJECTS

TABLES = """
create table q(id integer primary key, subject, exam, num int, lo, question, answer, letter, concept, solution, note, page int, flag int, src int, kind, fig int default 0, topic, subject_topic, pick int default 0);
create index q_topic on q(subject_topic, topic);
create index q_pick on q(subject_topic, topic) where pick = 1;
create table c(id integer primary key, subject, src int, page int, section, tier int, text);
create table src(id integer primary key, name, path, subject, kind);
create table vocab(w primary key, n int) without rowid;
create table df(w text primary key, n int) without rowid;
create table clash(id integer primary key, exam text, num text, answer text);
create table page(id integer primary key, name text, words blob, small blob);
create table spot(q integer, page integer, y0 integer, y1 integer);
create virtual table qf using fts5(question, concept, solution, content='q', content_rowid='id', tokenize='porter unicode61');
create virtual table cf using fts5(section, text, content='c', content_rowid='id', tokenize='porter unicode61');
create virtual table pf using fts5(t, content='', tokenize='unicode61');
"""


def read_table(path):
    """The rows of a CSV file as dictionaries. Excel separates them with commas, semicolons or tabs, and does not always write UTF-8."""
    if not os.path.isfile(path):
        sys.exit(f"There is no file {path}")
    data = open(path, "rb").read()
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = data.decode("mbcs", "replace")
    head = text.split("\n", 1)[0]
    table = csv.DictReader(io.StringIO(text, newline=""), delimiter=max(",;\t", key=head.count))
    table.fieldnames = [(name or "").strip().lower() for name in table.fieldnames or []]
    missing = [name for name in ("subject", "question", "answer") if name not in table.fieldnames]
    if missing:
        sys.exit(f"{path} has no column named {' or '.join(missing)}.")
    return [{k: (v or "").strip() for k, v in row.items() if k} for row in table]


def letter_of(answer, options):
    """The letter of the right choice. The answer may be "C", "C) 2 A", "C (2 A)" or only "2 A"."""
    if re.fullmatch(r"\(?[A-Ea-e][).]?", answer):
        return answer.strip("().").upper()
    plain = lambda text: " ".join(text.lower().split()).strip(" .")
    same = [L for L, text in options.items() if plain(answer) in (plain(text), plain(f"{L} {text}"))]
    if len(same) == 1:
        return same[0]
    clear = re.match(r"\(?([A-Ea-e])\)|([A-E])\s+[—–]", answer)          # "b) 16", "B — text"
    maybe = re.match(r"([A-E])(?:[.:]|\s+[(-])", answer)                # "B. text": only if there is such a choice, "E. coli" has no letter
    letter = (clear[1] or clear[2]).upper() if clear else maybe[1] if maybe else ""
    return letter if letter in options or clear and not options else ""


def checked(rows, table):
    """Every question with its letter found, or a clear message about the first row that cannot be used."""
    out = []
    for line, r in enumerate(rows, 2):                      # line 1 of the table holds the names of the columns
        subject = next((s for s in SUBJECTS if s.lower() == r["subject"].lower()), None)
        if not subject:
            sys.exit(f"Row {line}: the subject has to be one of these: {', '.join(SUBJECTS)}.")
        if not r["question"] or not r["answer"]:
            sys.exit(f"Row {line}: the question or its answer is empty.")
        topic = r.get("topic", "").upper()
        if topic and topic not in LOS:
            sys.exit(f"Row {line}: there is no topic {topic}. The codes are in app/los.py.")
        file = os.path.normpath(os.path.join(os.path.dirname(table), r["file"])) if r.get("file") else table      # without a PDF the window names this table
        if not os.path.exists(file):
            sys.exit(f"Row {line}: there is no file {file}")
        options, answer = split_options(r["question"])[1], r["answer"]
        letter = letter_of(answer, options)
        number = lambda name: int(r[name]) if r.get(name, "").isdigit() else None
        out.append(dict(subject=subject, exam=r.get("exam") or "My questions", num=number("number"), question=r["question"], answer=answer, letter=letter,
                        solution=r.get("solution", ""), page=number("page") or 1, file=file, topic=topic, pick=int(len(options) > 2 and letter in options)))
    return out


def build(questions, path):
    db = sqlite3.connect(path)
    db.executescript(TABLES)
    sources, seen_in, words = {}, collections.Counter(), collections.Counter()
    for i, r in enumerate(questions, 1):
        src = sources.setdefault((r["exam"], r["file"], r["subject"]), len(sources) + 1)
        db.execute("insert into q values(?,?,?,?,'',?,?,?,'',?,'',?,0,?,'exam',0,?,?,?)",
                   (i, r["subject"], r["exam"], r["num"], r["question"], r["answer"], r["letter"], r["solution"], r["page"], src, r["topic"], r["subject"], r["pick"]))
        seen_in.update(set(content(r["question"])))
        words.update(w for w in content(r["question"] + " " + r["solution"]) if w.isalpha() and len(w) > 2)
    db.executemany("insert into src values(?,?,?,?,'exam')", [(n, exam, file, subject) for (exam, file, subject), n in sources.items()])
    db.executemany("insert into df values(?,?)", seen_in.items())
    db.executemany("insert into vocab values(?,?)", words.items())
    db.execute("insert into qf(qf) values('rebuild')")
    db.commit()
    db.close()


def main():
    target = os.path.join(HERE, "data", "kb.sqlite")
    if os.path.exists(target):
        sys.exit(f"There is already a library: {target}\nMove it somewhere else first if you want to make a new one.")
    table = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else ""
    questions = checked(read_table(table), table) if table else []
    os.makedirs(os.path.dirname(target), exist_ok=True)
    if os.path.exists(target + ".new"):
        os.remove(target + ".new")
    build(questions, target + ".new")
    os.replace(target + ".new", target)
    print(f"Library made. Questions: {len(questions)}, for the Practice tab: {sum(q['pick'] for q in questions)}\n{target}")


if __name__ == "__main__":
    main()
