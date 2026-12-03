import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from project_profile import MAX_BYTES, ProfileError, compare_profiles, normalize_profile, read_profile


EXAMPLE = ROOT / "examples" / "site.json"


class ProfilesTest(unittest.TestCase):
    def setUp(self):
        self.raw = json.loads(EXAMPLE.read_text(encoding="utf-8"))

    def test_normalizes_github_and_domain(self):
        self.raw["domain"] = "WWW.EXAMPLE.ORG"
        profile = normalize_profile(self.raw)
        self.assertEqual(profile["repository"], "https://github.com/example-owner/example-site")
        self.assertEqual(profile["domain"], "www.example.org")
        self.raw["repository"] += "/"
        self.assertEqual(normalize_profile(self.raw), profile)

    def test_requires_branch_and_known_type(self):
        for key in ("name", "type", "repository", "branch"):
            with self.subTest(key=key), self.assertRaises(ProfileError):
                normalize_profile({k: v for k, v in self.raw.items() if k != key})
        with self.assertRaises(ProfileError):
            normalize_profile({**self.raw, "type": "unknown"})

    def test_rejects_extra_nested_and_non_text_input(self):
        for data in ([], {**self.raw, "apiKey": "do-not-echo"},
                     {**self.raw, "registrar": {"token": "do-not-echo"}},
                     {**self.raw, "branch": 42}, {**self.raw, "name": " spaces"}):
            with self.subTest(data=data), self.assertRaises(ProfileError) as error:
                normalize_profile(data)
            self.assertNotIn("do-not-echo", str(error.exception))

    def test_rejects_unsafe_repository_and_branch_syntax(self):
        for repository in ("https://sample@github.com/o/r", "https://github.com/o/r?key=x",
                           "https://github.com/o/r/#fragment", "https://github.com.evil.example/o/r",
                           "http://github.com/o/r", "o/..", "o/r.git"):
            with self.subTest(repository=repository), self.assertRaises(ProfileError):
                normalize_profile({**self.raw, "repository": repository})
        for branch in ("main..other", "main//deploy", "feature/.hidden", "foo.lock/bar",
                       "-flag", "refs/heads/main", "main."):
            with self.subTest(branch=branch), self.assertRaises(ProfileError):
                normalize_profile({**self.raw, "branch": branch})

    def test_rejects_non_domain_input(self):
        for domain in ("localhost", "host.local", "https://example.org", "example.org:44",
                       "example.org/test", "192.0.2.1", "x..example.org", "a" * 64 + ".org"):
            with self.subTest(domain=domain), self.assertRaises(ProfileError):
                normalize_profile({**self.raw, "domain": domain})

    def test_comparison_reports_changes_and_omissions_only(self):
        before = normalize_profile(self.raw)
        changed = {**self.raw, "branch": "feature/site", "hosting": "New Hosting"}
        del changed["dns"]
        self.assertEqual(compare_profiles(before, normalize_profile(changed)), [
            {"field": "branch", "before": "main", "after": "feature/site"},
            {"field": "dns", "before": "Example DNS", "after": None},
            {"field": "hosting", "before": "Example Hosting", "after": "New Hosting"},
        ])
        self.assertEqual(compare_profiles(before, before), [])

    def test_rejects_oversized_duplicate_and_non_utf8_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "profile.json"
            for payload in (b"x" * (MAX_BYTES + 1), b'{"name": "a", "name": "b"}', b"\xff",
                            b"[" * 2500 + b"]" * 2500):
                with self.subTest(size=len(payload)):
                    path.write_bytes(payload)
                    with self.assertRaises(ProfileError):
                        read_profile(path)

    def test_cli_validation_preview_compare_and_errors(self):
        def run(*args):
            return subprocess.run([sys.executable, str(ROOT / "project_profile.py"), *map(str, args)],
                                  text=True, capture_output=True)
        self.assertEqual(run("validate", EXAMPLE).stdout.strip(), "Valid project profile.")
        self.assertEqual(json.loads(run("preview", EXAMPLE).stdout)["domain"], "example.org")
        self.assertEqual(json.loads(run("compare", EXAMPLE, EXAMPLE).stdout), {"changes": []})
        with tempfile.TemporaryDirectory() as tmp:
            invalid = Path(tmp) / "profile.json"
            invalid.write_text(json.dumps({**self.raw, "token": "do-not-echo"}), encoding="utf-8")
            process = run("preview", invalid)
            self.assertEqual(process.returncode, 2)
            self.assertEqual(process.stdout, "")
            self.assertNotIn("do-not-echo", process.stderr)
            self.assertNotIn("Traceback", process.stderr)


if __name__ == "__main__":
    unittest.main()
