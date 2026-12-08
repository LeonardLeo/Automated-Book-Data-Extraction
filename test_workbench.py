import tempfile,unittest
from pathlib import Path
from unittest.mock import Mock
import requests
from catalogue import ROOT
from test_catalogue import BOOK,LIST
from resumable_catalogue import open_checkpoint,collect_checkpoint,status,publish,retry_fetch
from catalogue_workbench import snapshot,compare,BASE

class WorkbenchTests(unittest.TestCase):
    def test_resume(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"state.db";db=open_checkpoint(path)
            listing=LIST+LIST.replace("book/index.html","other/index.html")
            calls=[]
            def fetch(url):
                calls.append(url)
                if url==ROOT:return listing
                if "other/" in url:raise requests.Timeout()
                return BOOK
            with self.assertRaises(requests.Timeout):collect_checkpoint(db,fetch)
            self.assertEqual(status(db)["books_completed"],1);db.close()
            db=open_checkpoint(path);calls=[]
            def resume(url):
                calls.append(url);return BOOK.replace("abc123","def456")
            rows=collect_checkpoint(db,resume)
            self.assertEqual(calls,[ROOT+"other/index.html"]);self.assertEqual(len(rows),2)
            output=Path(d)/"books.csv"
            with self.assertRaises(ValueError):publish(rows,output,3)
            self.assertFalse(output.exists())
            publish(rows,output,2)
            with self.assertRaises(FileExistsError):publish(rows,output,2)
            self.assertEqual(snapshot(output)["audit"]["rows"],2);db.close()
    def test_retries(self):
        s=Mock();s.get.side_effect=[requests.Timeout(),Mock(status_code=503,headers={}),Mock(status_code=200,content=b"ok")]
        self.assertEqual(retry_fetch(s,ROOT,sleep=lambda _:None),"ok");self.assertEqual(s.get.call_count,3)
        s.get.reset_mock(side_effect=True);s.get.return_value=Mock(status_code=404)
        with self.assertRaises(RuntimeError):retry_fetch(s,ROOT,sleep=lambda _:None)
        self.assertEqual(s.get.call_count,1)
    def test_retry_after(self):
        s=Mock();s.get.return_value=Mock(status_code=429,headers={"Retry-After":"120"})
        with self.assertRaisesRegex(RuntimeError,"resume later"):retry_fetch(s,ROOT,sleep=lambda _:None)
        self.assertEqual(s.get.call_count,1)
    def test_duplicate_upc_checkpoint(self):
        with tempfile.TemporaryDirectory() as d:
            db=open_checkpoint(Path(d)/"db")
            listing=LIST+LIST.replace("book/index.html","other/index.html")
            with self.assertRaisesRegex(ValueError,"Duplicate UPC"):collect_checkpoint(db,lambda u:listing if u==ROOT else BOOK)
            self.assertEqual(status(db)["books_completed"],1);db.close()
    def test_comparison(self):
        a=snapshot(BASE/"generated_data/scraped_books_data_2024-02-11.csv")
        b=snapshot(BASE/"generated_data/scraped_books_data_2024-02-21.csv")
        c=compare(a,b);self.assertTrue(c["identical_bytes"]);self.assertEqual(c["unchanged"],1000)
        self.assertEqual(c["changes"],[])
        b["audit"]["git_blob"]="fixture";b["books"][0]["pence"]+=100;b["books"].pop()
        b["books"].append({**b["books"][0],"upc":"fixture-new"})
        c=compare(a,b)
        self.assertEqual((c["added"],c["removed"],c["changed"],c["unchanged"]),(1,1,1,998))
        self.assertEqual(c["fields"],{"pence":1})
    def test_loop_rollback(self):
        with tempfile.TemporaryDirectory() as d:
            db=open_checkpoint(Path(d)/"db")
            with self.assertRaises(ValueError):collect_checkpoint(db,lambda _:LIST+'<li class="next"><a href="/">Next</a></li>')
            self.assertEqual(status(db)["pages_completed"],0);self.assertEqual(status(db)["books_discovered"],0);db.close()
if __name__=="__main__":unittest.main()
