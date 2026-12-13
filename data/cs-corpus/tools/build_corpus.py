#!/usr/bin/env python3
"""Build the CS corpus: openly licensed CS books and docs -> one JSONL per source.

Usage: python3 build_corpus.py SRC_DIR OUT_DIR
SRC_DIR holds shallow git clones named owner_repo (see SOURCES[*]["repo"]).
Each JSONL line is one document (a chapter, section page or doc page), unchunked.
Needs: pandoc, pdftotext, asciidoctor.
"""
import glob, json, os, re, subprocess, sys, tempfile
from concurrent.futures import ProcessPoolExecutor

SRC, OUT = sys.argv[1], sys.argv[2]
CHANGES = "Changes: converted to Markdown; figures, markup and site navigation removed."

# id, title, authors, license, license_url, repo, homepage, format, file globs, excludes, web-url fn
SOURCES = [
 dict(id="cn-systems-approach", title="Computer Networks: A Systems Approach", authors="Larry Peterson, Bruce Davie",
      license="CC-BY-4.0", repo="SystemsApproach/book", homepage="https://book.systemsapproach.org", fmt="rst",
      globs=["*.rst", "*/*.rst"], exclude=r"^(CLA|CONTRIBUTING|README|index|latest|print|status)\.rst$",
      web=lambda p: "https://book.systemsapproach.org/" + p[:-4] + ".html"),
 dict(id="algorithms-erickson", title="Algorithms", authors="Jeff Erickson", license="CC-BY-4.0",
      repo="jeffgerickson/algorithms", homepage="https://jeffe.cs.illinois.edu/teaching/algorithms/", fmt="pdf",
      globs=["Chapters/*.pdf"], exclude=r"(frontmatter|backmatter)"),
 dict(id="open-data-structures", title="Open Data Structures", authors="Pat Morin", license="CC-BY-2.5-CA",
      repo="patmorin/ods", homepage="https://opendatastructures.org", fmt="latex", globs=["latex/*.tex"],
      exclude=r"(ods|ack|cpp-preface)\.tex$"),
 dict(id="cs-from-the-bottom-up", title="Computer Science from the Bottom Up", authors="Ian Wienand",
      license="CC-BY-SA-3.0", repo="ianw/bottomupcs", homepage="https://www.bottomupcs.com", fmt="docbook",
      globs=["input/*.xml", "input/*/*.xml"], exclude=r"(^|/)csbu\.xml$"),
 dict(id="sicp", title="Structure and Interpretation of Computer Programs (2nd ed.)",
      authors="Harold Abelson, Gerald Jay Sussman, Julie Sussman (HTML5 edition by Andres Raba)", license="CC-BY-SA-4.0",
      repo="sarabander/sicp", homepage="https://sarabander.github.io/sicp/", fmt="html", globs=["html/*.xhtml"],
      exclude=r"(index|Index|Term-Index|Figures)"),
 dict(id="xv6-book", title="xv6: a simple, Unix-like teaching operating system", authors="Russ Cox, Frans Kaashoek, Robert Morris",
      license="MIT", repo="mit-pdos/xv6-riscv-book", homepage="https://pdos.csail.mit.edu/6.1810/xv6/book-riscv-rev5.pdf",
      fmt="latex", globs=["*.tex"], exclude=r"^(book|acks)\.tex$"),
 dict(id="opendsa", title="OpenDSA (data structures, algorithms, formal languages)", authors="OpenDSA Project contributors",
      license="MIT", repo="OpenDSA/OpenDSA", homepage="https://opendsa-server.cs.vt.edu", fmt="rst",
      globs=["RST/en/*/*.rst"], exclude=None),
 dict(id="system-design-primer", title="The System Design Primer", authors="Donne Martin", license="CC-BY-4.0",
      repo="donnemartin/system-design-primer", homepage="https://github.com/donnemartin/system-design-primer",
      fmt="md", globs=["README.md"], exclude=None),
 dict(id="riscv-isa-manual", title="The RISC-V Instruction Set Manual", authors="RISC-V International contributors",
      license="CC-BY-4.0", repo="riscv/riscv-isa-manual", homepage="https://riscv.org/specifications/", fmt="adoc",
      globs=["src/unpriv/*.adoc", "src/priv/*.adoc"], exclude=r"(examples|contributors|preface|colophon)"),
 dict(id="rust-book", title="The Rust Programming Language", authors="Steve Klabnik, Carol Nichols, Chris Krycho and the Rust community",
      license="MIT OR Apache-2.0", repo="rust-lang/book", homepage="https://doc.rust-lang.org/book/", fmt="md",
      globs=["src/*.md"], exclude=r"SUMMARY\.md$", web=lambda p: "https://doc.rust-lang.org/book/" + os.path.basename(p)[:-3] + ".html"),
 dict(id="hf-llm-course", title="Hugging Face LLM Course", authors="Hugging Face", license="Apache-2.0",
      repo="huggingface/course", homepage="https://huggingface.co/learn/llm-course", fmt="mdx",
      globs=["chapters/en/*/*.mdx"], exclude=None,
      web=lambda p: "https://huggingface.co/learn/llm-course/" + "/".join(p[:-4].split("/")[-2:])),
 dict(id="aosa", title="The Architecture of Open Source Applications (Vol. 1, Vol. 2, Performance, 500 Lines)",
      authors="Amy Brown, Greg Wilson, Tavish Armstrong, Michael DiBernardo (eds.) and chapter authors", license="CC-BY-3.0",
      repo="aosabook/aosabook", homepage="https://aosabook.org", fmt="html",
      globs=["docs/en/v1/*.html", "docs/en/v2/*.html", "docs/en/posa/*.html", "docs/en/500L/*.html"],
      exclude=r"(index|bib\d?|buy|faq|license|intro\d?)\.html$",
      web=lambda p: "https://aosabook.org/" + p[len("docs/"):]),
 dict(id="postgresql-docs", title="PostgreSQL Documentation", authors="The PostgreSQL Global Development Group",
      license="PostgreSQL", repo="postgres/postgres", homepage="https://www.postgresql.org/docs/current/", fmt="sgml",
      globs=["doc/src/sgml/*.sgml", "doc/src/sgml/ref/*.sgml"],
      exclude=r"(filelist|allfiles|postgres|ref/allfiles|legal|release-\d|stylesheet|bookindex|errcodes|biblio)"),
 dict(id="python-docs", title="Python Documentation", authors="Python Software Foundation", license="PSF-2.0",
      repo="python/cpython", homepage="https://docs.python.org/3/", fmt="rst", globs=["Doc/**/*.rst"],
      exclude=r"(whatsnew/|includes/|/license\.rst$|/copyright\.rst$|/contents\.rst$|/bugs\.rst$)",
      web=lambda p: "https://docs.python.org/3/" + p[len("Doc/"):-4] + ".html"),
 dict(id="d2l", title="Dive into Deep Learning", authors="Aston Zhang, Zachary C. Lipton, Mu Li, Alexander J. Smola",
      license="CC-BY-SA-4.0", repo="d2l-ai/d2l-en", homepage="https://d2l.ai", fmt="md", globs=["chapter_*/*.md"],
      exclude=None, web=lambda p: "https://d2l.ai/" + p[:-3] + ".html"),
 dict(id="kubernetes-docs", title="Kubernetes Documentation", authors="The Kubernetes Authors", license="CC-BY-4.0",
      repo="kubernetes/website", homepage="https://kubernetes.io/docs/", fmt="md", globs=["content/en/docs/**/*.md"],
      exclude=r"(reference/(kubectl|command-line-tools-reference|kubernetes-api|config-api|instrumentation)/|_index\.md$)",
      web=lambda p: "https://kubernetes.io/" + p[len("content/en/"):-3] + "/"),
 dict(id="mdn-web-docs", title="MDN Web Docs (JavaScript, HTTP, Learn web development, Glossary)", authors="Mozilla Contributors",
      license="CC-BY-SA-2.5", repo="mdn/content", homepage="https://developer.mozilla.org", fmt="md",
      globs=["files/en-us/web/javascript/**/index.md", "files/en-us/web/http/**/index.md",
             "files/en-us/learn_web_development/**/index.md", "files/en-us/glossary/**/index.md"], exclude=None),
]
LICENSE_URLS = {
 "CC-BY-4.0": "https://creativecommons.org/licenses/by/4.0/", "CC-BY-3.0": "https://creativecommons.org/licenses/by/3.0/",
 "CC-BY-2.5-CA": "https://creativecommons.org/licenses/by/2.5/ca/", "CC-BY-SA-3.0": "https://creativecommons.org/licenses/by-sa/3.0/",
 "CC-BY-SA-4.0": "https://creativecommons.org/licenses/by-sa/4.0/", "CC-BY-SA-2.5": "https://creativecommons.org/licenses/by-sa/2.5/",
 "MIT": "https://opensource.org/license/mit", "MIT OR Apache-2.0": "https://www.apache.org/licenses/LICENSE-2.0",
 "Apache-2.0": "https://www.apache.org/licenses/LICENSE-2.0", "PostgreSQL": "https://www.postgresql.org/about/licence/",
 "PSF-2.0": "https://docs.python.org/3/license.html",
}


def run(cmd, data=None):
    return subprocess.run(cmd, input=data, capture_output=True, text=True, timeout=300).stdout


def pandoc(text, fmt):
    return run(["pandoc", "-f", fmt, "-t", "gfm-raw_html", "--wrap=none"], text)


def front_matter(md):
    m = re.match(r"---\n(.*?)\n---\n", md, re.S)
    if not m:
        return {}, md
    meta = dict(re.findall(r"^(\w+):\s*\"?(.*?)\"?\s*$", m.group(1), re.M))
    return meta, md[m.end():]


def hugo_mdn_cleanup(md):
    md = re.sub(r'\{\{<\s*glossary_tooltip[^>]*text="([^"]+)"[^>]*>\}\}', r"\1", md)
    md = re.sub(r"\{\{[<%].*?[%>]\}\}", "", md, flags=re.S)          # other Hugo shortcodes
    md = re.sub(r"\{\{\s*\w*(Sidebar|Menu|Compat|Specifications|Embed|QuickLinks|Interactive|Ref)\w*\b[^}]*\}\}", "", md)
    md = re.sub(r'\{\{\s*\w+\(\s*"([^"]*)"[^}]*\}\}', r"`\1`", md)    # MDN macros with a first string arg
    return re.sub(r"\{\{[^}]*\}\}", "", md)                            # remaining MDN macros


def to_markdown(path, s):
    fmt = s["fmt"]
    raw = open(path, encoding="utf-8", errors="replace").read() if fmt != "pdf" else ""
    meta = {}
    if fmt == "pdf":
        return {}, run(["pdftotext", "-enc", "UTF-8", path, "-"])
    if fmt == "rst":
        raw = re.sub(r"^\.\. (inlineav|avembed|extrtoolembed|odsalink|odsascript|showhidecontent|slideshow|index)::.*?(?=^\S)", "", raw, flags=re.M | re.S)
        raw = re.sub(r"^(\s*)\.\. (?:py:|c:)?(function|method|class|data|attribute|exception|macro|type|member|var|decorator|classmethod|staticmethod|opcode|cmdoption|envvar|describe)::\s*(.+)$",
                     lambda m: f"{m.group(1)}``{m.group(3).strip()}``\n", raw, flags=re.M)
        raw = re.sub(r":numref:`(?:[^`<]*<)?([^`>]+)>?`", r"\1", raw)
        return {}, pandoc(raw, "rst")
    if fmt == "latex":
        return {}, pandoc(raw, "latex")
    if fmt == "docbook":
        return {}, pandoc(raw, "docbook")
    if fmt == "html":
        raw = re.sub(r'<div class="(titlebox|footer|nav)".*?</div>', lambda m: m.group(0) if "titlebox" in m.group(1) else "", raw, flags=re.S)
        return {}, pandoc(raw, "html")
    if fmt == "sgml":
        raw = re.sub(r"<!--.*?-->", "", raw, flags=re.S)
        raw = re.sub(r"<indexterm.*?</indexterm>", "", raw, flags=re.S)
        ents = {"mdash": "\u2014", "ndash": "\u2013", "nbsp": " ", "hellip": "\u2026", "version": "(current)", "majorversion": "(current)"}
        raw = re.sub(r"&(?!(amp|lt|gt|quot|apos|#\d+|#x[0-9a-fA-F]+);)([\w.-]+);", lambda m: ents.get(m.group(2), m.group(2)), raw)  # unknown SGML entities
        raw = re.sub(r"<refmeta>.*?</refmeta>", "", raw, flags=re.S)                     # SQL reference pages
        raw = re.sub(r"<synopsis>(.*?)</synopsis>", lambda m: "<programlisting>" + re.sub(r"<[^>]+>", "", m.group(1)) + "</programlisting>", raw, flags=re.S)
        for x, y in [(r"<refentry[^>]*>", "<section>"), (r"</refentry>", "</section>"), (r"<refnamediv>\s*<refname>(.*?)</refname>", r"<title>\1</title>"),
                     (r"<refpurpose>(.*?)</refpurpose>\s*</refnamediv>", r"<para>\1</para>"), (r"<refsynopsisdiv>", "<section><title>Synopsis</title>"),
                     (r"</refsynopsisdiv>", "</section>"), (r"<refsect\d[^>]*>", "<section>"), (r"</refsect\d>", "</section>")]:
            raw = re.sub(x, y, raw, flags=re.S)
        return {}, pandoc("<article>" + raw + "</article>", "docbook")
    if fmt == "adoc":
        dbk = run(["asciidoctor", "-b", "docbook5", "-a", "allow-uri-read!", "-o", "-", path])
        return {}, pandoc(dbk, "docbook")
    # Markdown-family sources
    meta, md = front_matter(raw)
    if fmt == "mdx":
        md = re.sub(r"^\s*</?[A-Z][\w.]*[^>]*/?>\s*$", "", md, flags=re.M)        # JSX component lines
    if s["id"] == "rust-book":
        def incl(m):
            f = os.path.normpath(os.path.join(os.path.dirname(path), m.group(1).split(":")[0]))
            return "".join(l for l in open(f, errors="replace") if "ANCHOR" not in l) if os.path.exists(f) else ""
        md = re.sub(r"\{\{#(?:rustdoc_)?include\s+([^}\s]+)\s*\}\}", incl, md)
    if s["id"] == "d2l":
        md = re.sub(r"```\{\.python \.input\}\n%load_ext d2lbook.*?```", "", md, flags=re.S)
        md = re.sub(r"```\{\.python \.input\}\n%%tab (mxnet|tensorflow|jax).*?```", "", md, flags=re.S)
        md = re.sub(r"^:(label|begin_tab|end_tab|width|bibliography).*$", "", md, flags=re.M)
        md = re.sub(r":(numref|eqref|cite|ref):`([^`]+)`", r"\2", md)
    md = hugo_mdn_cleanup(md)
    if meta.get("title") and not md.lstrip().startswith("#"):
        md = f"# {meta['title']}\n\n" + md
    return meta, md


def clean(md):
    md = re.sub(r"^\[\u21e1\]\(#pagetop\)\s*$|^Next: \[.*$|^Previous: \[.*$", "", md, flags=re.M)   # SICP nav
    md = re.sub(r"\[\[[\w-]+\]\]", "", md)                      # HF course anchors
    md = re.sub(r"\[\?\?\?\]\([^)]*\)", "", md)                # unresolved asciidoc xrefs
    md = re.sub(r"\b(ext|sec|insns?):[\w-]+\\\[\\\]\s*", "", md)  # asciidoc anchor macros
    md = re.sub(r"!\[([^\]]*)\]\([^)]*\)", lambda m: f"[Figure: {m.group(1)}]" if m.group(1).strip() else "", md)
    md = re.sub(r"<!--.*?-->", "", md, flags=re.S)
    md = re.sub(r"[ \t]+\n", "\n", md)
    return re.sub(r"\n{3,}", "\n\n", md).strip()


def build_doc(args):
    path, i, sha = args
    s = SOURCES[i]
    rel = os.path.relpath(path, os.path.join(SRC, s["repo"].replace("/", "_")))
    try:
        meta, md = to_markdown(path, s)
    except Exception as e:  # one bad file must not stop the build
        return None, f"{s['id']}:{rel}: {e}"
    text = clean(md)
    words = len(text.split())
    if words < 50:
        return None, None
    heads = re.findall(r"^(#{1,6})\s+(.+)$", text, re.M)
    if s["fmt"] == "pdf":
        meta = {"title": re.sub(r"^\d+-", "", os.path.basename(rel)[:-4]).replace("-", " ").title()}
    title = meta.get("title") or (heads[0][1].strip() if heads else os.path.splitext(os.path.basename(rel))[0])
    if s["id"] == "mdn-web-docs" and meta.get("slug"):
        web = "https://developer.mozilla.org/en-US/docs/" + meta["slug"]
    else:
        web = s["web"](rel) if "web" in s else None
    parts = [p for p in os.path.dirname(rel).split("/") if p and p not in ("content", "en", "docs", "files", "en-us", "Doc", "src", "chapters", "input", "html", "latex", "Chapters", "RST", "doc", "sgml")]
    return dict(
        id=f"{s['id']}/{rel}", source_id=s["id"], title=title.strip(),
        section_path=[s["title"]] + parts + [title.strip()],
        url=f"https://github.com/{s['repo']}/blob/{sha}/{rel}", web_url=web,
        license=s["license"], license_url=LICENSE_URLS[s["license"]],
        attribution=f"“{s['title']}” by {s['authors']}, {s['license']}, {s['homepage']}. {CHANGES}",
        format="markdown", word_count=words, outline=[f"{'#' * len(h)} {t.strip()}" for h, t in heads][:200], text=text,
    ), None


def main():
    os.makedirs(os.path.join(OUT, "docs"), exist_ok=True)
    manifest, errors = [], []
    for i, s in enumerate(SOURCES):
        d = os.path.join(SRC, s["repo"].replace("/", "_"))
        sha = run(["git", "-C", d, "rev-parse", "HEAD"]).strip()
        files = sorted({f for g in s["globs"] for f in glob.glob(os.path.join(d, g), recursive=True)})
        if s.get("exclude"):
            files = [f for f in files if not re.search(s["exclude"], os.path.relpath(f, d))]
        with ProcessPoolExecutor() as ex:
            results = list(ex.map(build_doc, [(f, i, sha) for f in files]))
        docs = [r for r, _ in results if r]
        errors += [e for _, e in results if e]
        with open(os.path.join(OUT, "docs", s["id"] + ".jsonl"), "w") as fh:
            for doc in docs:
                fh.write(json.dumps(doc, ensure_ascii=False) + "\n")
        entry = {k: v for k, v in s.items() if k not in ("globs", "exclude", "web", "fmt")}
        entry.update(license_url=LICENSE_URLS[s["license"]], repo_url=f"https://github.com/{s['repo']}", commit=sha,
                     source_format=s["fmt"], documents=len(docs), words=sum(x["word_count"] for x in docs),
                     file=f"docs/{s['id']}.jsonl")
        manifest.append(entry)
        print(f"{s['id']:24} docs={len(docs):5} words={entry['words']:>9,}", flush=True)
    # self-check: every record is complete, ids are unique, licenses are known
    ids = set()
    for m in manifest:
        for line in open(os.path.join(OUT, m["file"])):
            r = json.loads(line)
            assert r["text"].strip() and r["title"] and r["url"].startswith("https://github.com/") and r["license_url"], r["id"]
            assert r["id"] not in ids, r["id"]
            ids.add(r["id"])
    total = sum(m["words"] for m in manifest)
    json.dump({"total_words": total, "total_documents": sum(m["documents"] for m in manifest), "sources": manifest},
              open(os.path.join(OUT, "manifest.json"), "w"), indent=2)
    print(f"TOTAL words={total:,}; errors={len(errors)}")
    for e in errors[:20]:
        print("ERR", e)


if __name__ == "__main__":
    main()
