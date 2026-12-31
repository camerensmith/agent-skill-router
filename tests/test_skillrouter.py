import importlib.util
import pathlib
import tempfile
import unittest

p = pathlib.Path(__file__).resolve().parents[1] / "skills/skillrouter/scripts/skillrouter.py"
spec = importlib.util.spec_from_file_location("router", p)
router = importlib.util.module_from_spec(spec)
spec.loader.exec_module(router)

class Tests(unittest.TestCase):
    def test_injection(self):
        original = "# Project\n\nExisting content\n"
        new = router.inject_text(original)
        self.assertIn("Existing content", new)
        self.assertEqual(new, router.inject_text(new))
        self.assertTrue(new.startswith("# Project"))
    def test_bad_markers(self):
        with self.assertRaises(ValueError):
            router.inject_text(router.BEGIN)
    def test_route(self):
        items = [
            dict(name="animation", description="horse locomotion", path="a", dependencies=["rigging"]),
            dict(name="rigging", description="bones", path="b", dependencies=["animation"]),
            dict(name="database", description="SQL tables", path="c", dependencies=[])]
        self.assertEqual([x["name"] for x in router.route(items,"horse",1)["candidates"]], ["animation","rigging"])
        self.assertEqual(router.route(items,"unrelated")["candidates"], [])
    def test_registry(self):
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            for name in ("a","b"):
                f = root/name/"SKILL.md"
                f.parent.mkdir()
                f.write_text("---\nname: test\ndescription: example\n---\n")
            self.assertEqual(len(router.registry([root])),1)

if __name__ == "__main__":
    unittest.main()
