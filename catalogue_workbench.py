"""Create an offline catalogue workbench from two validated CSV snapshots."""
import argparse,csv,json,shutil
from collections import Counter
from decimal import Decimal
from pathlib import Path
from snapshot_audit import audit,RATINGS
from catalogue import local_url,ROOT
BASE=Path(__file__).resolve().parent

def snapshot(path):
    path=Path(path);report=audit(path)
    if report["issues"] or not report["rows"]:raise ValueError(f"Invalid snapshot {path.name}: {report['issues']}")
    rows=[]
    with path.open(encoding="utf-8-sig",newline="") as f:
        for r in csv.DictReader(f):
            price=Decimal(r["Price"])*100
            if price!=price.to_integral_value() or price>10**12:raise ValueError("Price must be representable in pennies")
            rows.append({"upc":r["UPC"].strip(),"title":r["Title"],"rating":RATINGS[r["Rating"]],
                "pence":int(price),"stock":int(r["Quantity_Available"]),"category":r["Category"],
                "url":local_url(ROOT,r["More_Info"])})
    return {"name":path.name,"audit":report,"books":rows}

def compare(a,b):
    old={r["upc"]:r for r in a["books"]};new={r["upc"]:r for r in b["books"]}
    common=old.keys()&new.keys();changes=[]
    fields=("title","rating","pence","stock","category","url")
    for key in sorted(old.keys()|new.keys()):
        x,y=old.get(key),new.get(key)
        changed=[k for k in fields if x and y and x[k]!=y[k]]
        if x is None or y is None or changed:
            changes.append({"upc":key,"kind":"Added" if x is None else "Removed" if y is None else "Changed",
                "fields":changed,"before":x,"after":y})
    counts=Counter(c["kind"] for c in changes)
    field_counts=Counter(k for c in changes for k in c["fields"])
    return {"identical_bytes":a["audit"]["git_blob"]==b["audit"]["git_blob"],
        "matched":len(common),"unchanged":len(common)-counts["Changed"],"added":counts["Added"],
        "removed":counts["Removed"],"changed":counts["Changed"],"fields":dict(field_counts),"changes":changes}

def build(first,second,out):
    a,b=snapshot(first),snapshot(second);comparison=compare(a,b)
    report={"schema":1,"snapshots":[a,b],"comparison":comparison}
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    for name in ("index.html","style.css","app.js"):shutil.copy2(BASE/"workbench"/name,out/name)
    (out/"catalogue-data.js").write_text("window.CATALOGUE="+json.dumps(report,ensure_ascii=True,separators=(",",":"))+";\n",encoding="utf-8")
    print("CATALOGUE_SUMMARY "+json.dumps({"snapshots":[{"name":x["name"],**x["audit"]} for x in [a,b]],"comparison":{k:v for k,v in comparison.items() if k!="changes"}}),flush=True)
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("first");p.add_argument("second");p.add_argument("--output",default="results/workbench");a=p.parse_args();build(a.first,a.second,a.output)
