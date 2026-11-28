#!/usr/bin/env python3
"""PubMed helper for the manuscript bibliography.
  find  "<query>" [n]          -> PMID | year | journal | title (no date limit)
  abs   <pmid> [<pmid> ...]    -> abstract text (to check each cited claim)
  bib   <key=pmid> [...] > refs.bib   -> BibTeX entries built from PubMed metadata (authors, title, journal, year, volume, issue, pages, DOI, PMID)
Every reference in the paper is generated from PubMed metadata with this tool; nothing is typed by hand."""
import json, sys, time, urllib.parse, urllib.request, xml.etree.ElementTree as ET
E = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
def get(u, raw=False):
    time.sleep(0.36); r = urllib.request.urlopen(u, timeout=60).read()
    return r if raw else json.loads(r)
def find(q, n=6):
    ids = get(E + "esearch.fcgi?" + urllib.parse.urlencode({"db": "pubmed", "term": q, "retmax": n, "retmode": "json"}))["esearchresult"]["idlist"]
    if not ids: print("   (none)"); return
    s = get(E + "esummary.fcgi?" + urllib.parse.urlencode({"db": "pubmed", "id": ",".join(ids), "retmode": "json"}))["result"]
    for i in ids: print(f"   {i} | {s[i].get('pubdate','')[:4]} | {s[i].get('source','')[:30]} | {s[i].get('title','')[:160]}")
def fetch(ids):
    return ET.fromstring(get(E + "efetch.fcgi?" + urllib.parse.urlencode({"db": "pubmed", "id": ",".join(ids), "retmode": "xml"}), raw=True))
def absx(ids):
    for a in fetch(ids).findall(".//PubmedArticle"):
        pm = a.findtext(".//PMID"); t = "".join(a.find(".//ArticleTitle").itertext())
        ab = " ".join((("[" + x.get("Label") + "] ") if x.get("Label") else "") + "".join(x.itertext()) for x in a.findall(".//AbstractText"))
        print(f"== {pm} | {t}\n{ab}\n")
def esc(s): return s.replace("&", r"\&").replace("%", r"\%").replace("#", r"\#").replace("_", r"\_").replace("≥", r"$\geq$").replace("≤", r"$\leq$")
def bib(pairs):
    keys = dict(p.split("=") for p in pairs); inv = {v: k for k, v in keys.items()}
    for a in fetch(list(keys.values())).findall(".//PubmedArticle"):
        pm = a.findtext(".//MedlineCitation/PMID"); art = a.find(".//Article")
        au = []
        for x in art.findall(".//AuthorList/Author"):
            if x.find("CollectiveName") is not None: au.append("{" + esc(x.findtext("CollectiveName")) + "}")
            else: au.append(f"{x.findtext('LastName')}, {x.findtext('Initials') or ''}")
        if len(au) > 6: au = au[:6] + ["others"]
        title = esc("".join(art.find("ArticleTitle").itertext()).rstrip("."))
        j = art.findtext(".//Journal/ISOAbbreviation") or art.findtext(".//Journal/Title")
        yr = art.findtext(".//JournalIssue/PubDate/Year") or (art.findtext(".//JournalIssue/PubDate/MedlineDate") or "")[:4]
        if not yr:
            yr = a.findtext(".//ArticleDate/Year") or ""
        vol = art.findtext(".//JournalIssue/Volume") or ""; iss = art.findtext(".//JournalIssue/Issue") or ""
        pg = art.findtext(".//Pagination/MedlinePgn") or (art.findtext(".//ELocationID[@EIdType='pii']") or "")
        doi = next((x.text for x in a.findall(".//ArticleIdList/ArticleId") if x.get("IdType") == "doi"), "")
        f = {"author": " and ".join(au), "title": "{" + title + "}", "journal": j.replace(".", ""), "year": yr, "volume": vol, "number": iss,
             "pages": pg.replace("-", "--"), "doi": doi, "pmid": pm}
        print("@article{" + inv[pm] + ",\n" + ",\n".join(f"  {k} = {{{v}}}" for k, v in f.items() if v) + "\n}\n")
if __name__ == "__main__":
    c = sys.argv[1]
    if c == "find": find(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 6)
    elif c == "abs": absx(sys.argv[2:])
    elif c == "bib": bib(sys.argv[2:])
