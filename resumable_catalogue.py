"""Resumable, sequential collection from the Books to Scrape practice site."""
import argparse
import csv
import json
import os
import sqlite3
import tempfile
import time
from email.utils import parsedate_to_datetime
from datetime import datetime,timezone
from pathlib import Path
from urllib.parse import urldefrag
import requests
from bs4 import BeautifulSoup
from catalogue import ROOT,FIELDS,local_url,parse_book
from snapshot_audit import audit

def link(base,href):
    return urldefrag(local_url(base,href))[0]

def retry_fetch(session,url,attempts=3,delay=1,sleep=time.sleep):
    for attempt in range(attempts):
        sleep(delay)
        try:
            response=session.get(link(ROOT,url),timeout=20,allow_redirects=False)
        except (requests.ConnectionError,requests.Timeout):
            if attempt+1==attempts:raise
        else:
            if response.status_code==200:return response.content.decode("utf-8")
            if response.status_code not in (429,500,502,503,504) or attempt+1==attempts:
                raise RuntimeError(f"HTTP {response.status_code}: {url}")
            wait=response.headers.get("Retry-After","")
            seconds=0
            if wait.isdigit():seconds=int(wait)
            elif wait:
                try:seconds=max(0,(parsedate_to_datetime(wait)-datetime.now(timezone.utc)).total_seconds())
                except (TypeError,ValueError,OverflowError):raise RuntimeError("Unrecognised Retry-After; resume later")
            if seconds>60:raise RuntimeError("Retry-After exceeds 60 seconds; resume later")
            if seconds:sleep(seconds)
        sleep(min(8,2**attempt))
    raise RuntimeError("Retry limit reached")

def open_checkpoint(path):
    db=sqlite3.connect(path)
    db.execute("PRAGMA foreign_keys=ON")
    with db:
        db.execute("CREATE TABLE IF NOT EXISTS pages (url TEXT PRIMARY KEY, done INTEGER NOT NULL DEFAULT 0)")
        db.execute("CREATE TABLE IF NOT EXISTS books (url TEXT PRIMARY KEY, upc TEXT UNIQUE, payload TEXT)")
        db.execute("INSERT OR IGNORE INTO pages(url) VALUES (?)",(ROOT,))
    return db

def collect_checkpoint(db,fetch,max_pages=100,progress=lambda _:None):
    if max_pages<1:raise ValueError("max_pages must be positive")
    if db.execute("SELECT count(*) FROM pages").fetchone()[0]>max_pages:raise ValueError("Checkpoint exceeds page limit")
    while True:
        page=db.execute("SELECT url FROM pages WHERE done=0 ORDER BY rowid LIMIT 1").fetchone()
        if page is None:break
        url=page[0];soup=BeautifulSoup(fetch(url),"html.parser")
        links=soup.select("article.product_pod h3 a")
        if not links:raise ValueError("No books on catalogue page")
        nxt=soup.select_one("li.next a")
        with db:
            for item in links:db.execute("INSERT OR IGNORE INTO books(url) VALUES (?)",(link(url,item["href"]),))
            if nxt:
                target=link(url,nxt["href"])
                if db.execute("SELECT 1 FROM pages WHERE url=?",(target,)).fetchone():raise ValueError("Pagination loop")
                if db.execute("SELECT count(*) FROM pages").fetchone()[0]>=max_pages:raise ValueError("Page limit reached")
                db.execute("INSERT INTO pages(url) VALUES (?)",(target,))
            db.execute("UPDATE pages SET done=1 WHERE url=?",(url,))
        progress(status(db))
    while True:
        book=db.execute("SELECT url FROM books WHERE payload IS NULL ORDER BY rowid LIMIT 1").fetchone()
        if book is None:break
        url=book[0];row=parse_book(fetch(url),url)
        if not row["UPC"].strip() or not row["Title"].strip() or not row["Category"].strip():raise ValueError("Missing required book field")
        try:
            with db:db.execute("UPDATE books SET upc=?,payload=? WHERE url=?",(row["UPC"].strip(),json.dumps(row,ensure_ascii=False),url))
        except sqlite3.IntegrityError as exc:raise ValueError("Duplicate UPC: "+row["UPC"]) from exc
        progress(status(db))
    return [json.loads(r[0]) for r in db.execute("SELECT payload FROM books ORDER BY rowid")]

def status(db):
    pages,done=db.execute("SELECT count(*),coalesce(sum(done),0) FROM pages").fetchone()
    books,complete=db.execute("SELECT count(*),count(payload) FROM books").fetchone()
    return {"pages_discovered":pages,"pages_completed":done,"books_discovered":books,"books_completed":complete}

def publish(rows,path,expected):
    path=Path(path)
    if len(rows)!=expected:raise ValueError(f"Expected {expected}, collected {len(rows)}")
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():raise FileExistsError(path)
    fd,name=tempfile.mkstemp(dir=path.parent,suffix=".csv")
    try:
        with os.fdopen(fd,"w",encoding="utf-8",newline="") as stream:
            writer=csv.DictWriter(stream,fieldnames=FIELDS);writer.writeheader();writer.writerows(rows)
        result=audit(name)
        if result["issues"] or result["rows"]!=expected:raise ValueError("Final snapshot audit failed")
        # Atomic, non-overwriting publication on the same filesystem.
        os.link(name,path)
        return result
    finally:Path(name).unlink(missing_ok=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--checkpoint",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--expected-count",type=int,default=1000)
    p.add_argument("--max-pages",type=int,default=100)
    p.add_argument("--attempts",type=int,default=3,choices=range(1,6))
    p.add_argument("--delay",type=float,default=1)
    a=p.parse_args()
    if a.expected_count<1 or not 1<=a.delay<=60 or a.output.exists() or a.output.resolve()==a.checkpoint.resolve():p.error("Choose a new output, separate checkpoint, positive expected count and delay of 1–60 seconds")
    a.checkpoint.parent.mkdir(parents=True,exist_ok=True)
    db=open_checkpoint(a.checkpoint)
    try:
        with requests.Session() as session:
            session.headers["User-Agent"]="BookCatalogueLearningProject/2.0"
            rows=collect_checkpoint(db,lambda u:retry_fetch(session,u,a.attempts,a.delay),a.max_pages,lambda s:print(json.dumps(s),flush=True))
        print(json.dumps(publish(rows,a.output,a.expected_count),indent=2))
    finally:db.close()
if __name__=="__main__":main()
