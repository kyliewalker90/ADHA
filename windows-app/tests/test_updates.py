import json
import unittest
from urllib.error import HTTPError
from adha_pro.core.updates import check, RELEASES, PROJECT

class UpdateTests(unittest.TestCase):
    def result(self, tags, source="1.4.4", windows=True):
        return check(lambda url: json.dumps([dict(tag_name=t,assets=[dict(name="Setup.exe",state="uploaded")],**flags) for t,flags in tags]) if url==RELEASES else f'__version__ = "{source}"',"1.4.4",windows)
    def test_numeric(self):
        self.assertEqual(self.result([("v1.4.9",{}),("1.4.10",{})])[1], PROJECT+"/releases/tag/1.4.10")
    def test_skip(self):
        self.assertIsNone(self.result([("1.4.4",{}),("2.0.0",{"draft":True}),("3.0.0",{"prerelease":True}),("bad",{})])[1])
    def test_source(self):
        self.assertIn("Source version",self.result([],"1.5.0")[0])
    def test_empty(self):
        self.assertIn("No stable",self.result([])[0])
    def test_platform(self):
        self.assertIsNone(self.result([("2.0.0",{})],windows=False)[1])
    def test_offline(self):
        def offline(url):
            raise TimeoutError()
        self.assertIn("connection",check(offline)[0])
    def test_limit(self):
        def limited(url):
            raise HTTPError(url,429,"",{},None)
        self.assertIn("limited",check(limited)[0])
    def test_malformed(self):
        self.assertIn("verify",check(lambda url:"garbage")[0])
