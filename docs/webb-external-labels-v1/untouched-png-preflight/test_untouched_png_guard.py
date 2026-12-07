import hashlib,json,os,subprocess,sys,tempfile,unittest
from pathlib import Path
from untouched_png_guard import audit,registry
A="a"*64
B="b"*64
R={A:{("receipt","historical.png")}}
def row(s="test",digest=A,id="a"):
    return {"image_id":id,"split":s,"sha256":digest,"filename":"renamed.png"}
class Guard(unittest.TestCase):
    def test_digest_not_filename(self):
        self.assertEqual(len(audit([row()],R)["exact_exposure_collisions"]),1)
    def test_other_splits_not_used_as_untouched(self):
        self.assertTrue(audit([row(s="train"),row(digest=B,id="b")],R)["exact_registry_screen_clear"])
    def test_same_filename_different_digest_does_not_certify(self):
        x=audit([{**row(digest=B),"filename":"historical.png"}],R)
        self.assertTrue(x["exact_registry_screen_clear"])
        self.assertFalse(x["test_independence_certified"])
        self.assertFalse(x["scientific_fit_authorized"])
    def test_missing_digest(self):
        self.assertFalse(audit([row(digest=None)],R)["exact_registry_screen_clear"])
    def test_duplicate_row_ids(self):
        self.assertFalse(audit([row(digest=B),row(digest=B)],R)["exact_registry_screen_clear"])
    def test_invalid_split(self):
        self.assertFalse(audit([row(s="blind")],R)["exact_registry_screen_clear"])
    def test_empty_test(self):
        self.assertFalse(audit([row(s="validation")],R)["exact_registry_screen_clear"])
    def test_digest_pin_mismatch(self):
        with self.assertRaises(ValueError):
            registry(b"{}",A)
    def test_duplicate_json_registry_keys(self):
        bad=b'{"matches":[],"matches":[]}'
        with self.assertRaisesRegex(ValueError,"duplicate"):
            registry(bad,hashlib.sha256(bad).hexdigest())
    def test_empty_registry_does_not_pass(self):
        bad=b'{"matches":[],"identical_pool_sha256":0}'
        with self.assertRaisesRegex(ValueError,"empty"):
            registry(bad,hashlib.sha256(bad).hexdigest())
    def test_public_exact_exposures_cli(self):
        path=Path(os.environ["FROZEN_EXPOSURE"])
        data=path.read_bytes()
        sha=hashlib.sha256(data).hexdigest()
        r=registry(data,sha)
        self.assertEqual(len(r),5)
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/"rows.jsonl"
            f.write_text("".join(json.dumps(row(digest=d,id=f"f{i}"))+"\n" for i,d in enumerate(sorted(r))))
            cli=[sys.executable,str(Path(__file__).with_name("untouched_png_guard.py")),str(f),"--registry",str(path),"--registry-sha256",sha]
            x=subprocess.run(cli,capture_output=True,text=True,check=False)
            body=json.loads(x.stdout)
            self.assertEqual(x.returncode,3)
            self.assertEqual(len(body["exact_exposure_collisions"]),5)
            self.assertFalse(body["test_independence_certified"])
            print("KNOWN_EXPOSURES "+json.dumps(body,sort_keys=True),flush=True)
            f.write_text('{"split":"test","split":"train"}\n')
            self.assertEqual(subprocess.run(cli,capture_output=True,text=True).returncode,2)
if __name__=="__main__":unittest.main()
