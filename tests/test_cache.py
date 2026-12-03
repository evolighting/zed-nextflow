"""Exercise the cache manager with real archives and a fake GitHub transport."""

import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/nextflow-lsp-cache"
JAR = b"PK\x03\x04test-jar"


class CacheTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="nextflow-cache-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.cache = self.root / "cache with spaces"
        self.remote = self.root / "remote"
        self.remote.mkdir()
        self.calls = self.root / "calls"
        bindir = self.root / "bin"
        bindir.mkdir()
        self.env = os.environ.copy()
        for key in ["NEXTFLOW_LANGUAGE_VERSION", "GITHUB_TOKEN"]:
            self.env.pop(key, None)
        self.env.update(
            PATH=f"{bindir}{os.pathsep}{self.env['PATH']}",
            NEXTFLOW_LSP_CACHE_DIR=str(self.cache),
            TEST_REMOTE=str(self.remote),
            TEST_CALLS=str(self.calls),
            TEST_SYSTEM="Linux",
            TEST_ARCH="x86_64",
        )
        programs = {
            "uname": 'import os, sys; print(os.environ["TEST_SYSTEM" if sys.argv[1] == "-s" else "TEST_ARCH"])',
            "sysctl": 'import os; print(os.environ.get("TEST_ROSETTA", "0"))',
            "curl": '''import os, pathlib, sys
args = sys.argv[1:]
url = args[-1]
with open(os.environ["TEST_CALLS"], "a") as calls:
    calls.write(url + "\\n")
if os.environ.get("TEST_OFFLINE"):
    sys.exit(22)
root = pathlib.Path(os.environ["TEST_REMOTE"])
if "releases?" in url:
    source = root / "releases.json"
elif "/releases/tags/" in url:
    source = root / (url.rsplit("/", 1)[1] + ".json")
else:
    source = root / url.rsplit("/", 1)[1]
if not source.exists():
    sys.exit(22)
if "--output" in args:
    pathlib.Path(args[args.index("--output") + 1]).write_bytes(source.read_bytes())
else:
    sys.stdout.buffer.write(source.read_bytes())
''',
        }
        for name, source in programs.items():
            path = bindir / name
            path.write_text(f"#!{sys.executable}\n{source}\n")
            path.chmod(0o755)

    def run_cache(self, *args, success=True):
        result = subprocess.run(
            ["bash", str(SCRIPT), *args], env=self.env,
            capture_output=True, text=True, timeout=15,
        )
        if success:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0)
        return result

    def jar(self, version):
        path = self.cache / ("v" + version.rsplit(".", 1)[0]) / f"v{version}.jar"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(JAR)
        return path

    def bundle(self, version, platform="linux-x64"):
        name = f"nextflow-language-server-{version}-{platform}"
        launcher = self.cache / ("v" + version.rsplit(".", 1)[0]) / name / "bin/nextflow-lsp"
        launcher.parent.mkdir(parents=True, exist_ok=True)
        launcher.write_text("#!/bin/sh\nprintf 'bundle works\\n'\n")
        launcher.chmod(0o755)
        return launcher

    def release(self, version="26.10.2", platform="linux-x64", bad_checksum=False, unsafe=False):
        tag = "v" + version
        assets = ["language-server-all.jar"]
        (self.remote / assets[0]).write_bytes(JAR)
        if platform:
            name = f"nextflow-language-server-{version}-{platform}"
            archive = self.remote / f"{name}.tar.gz"
            content = b"#!/bin/sh\nprintf 'bundle works\\n'\n"
            with tarfile.open(archive, "w:gz") as tar:
                item = tarfile.TarInfo(f"{name}/{'../outside' if unsafe else 'bin/nextflow-lsp'}")
                item.mode = 0o755
                item.size = len(content)
                tar.addfile(item, io.BytesIO(content))
            digest = "0" * 64 if bad_checksum else hashlib.sha256(archive.read_bytes()).hexdigest()
            checksum = self.remote / f"{name}.tar.gz.sha256"
            checksum.write_text(f"{digest}  {archive.name}\n")
            assets += [archive.name, checksum.name]
        (self.remote / "releases.json").write_text(json.dumps([{"tag_name": tag}], indent=2))
        (self.remote / f"{tag}.json").write_text(json.dumps({"assets": [{"name": a} for a in assets]}, indent=2))

    def test_default_version_reuses_cached_jar_without_network(self):
        path = self.jar("26.10.2")
        self.assertEqual(self.run_cache("resolve").stdout.strip(), str(path))
        self.assertFalse(self.calls.exists())

    def test_version_argument_overrides_environment_and_preserves_older_versions(self):
        self.env["NEXTFLOW_LANGUAGE_VERSION"] = "25.10"
        path = self.jar("26.04.5")
        self.assertEqual(self.run_cache("resolve", "26.04").stdout.strip(), str(path))
        self.assertFalse(self.calls.exists())

    def test_environment_can_select_older_version(self):
        self.env["NEXTFLOW_LANGUAGE_VERSION"] = "25.10"
        path = self.jar("25.10.4")
        self.assertEqual(self.run_cache("resolve").stdout.strip(), str(path))

    def test_numeric_order_and_bundle_preference(self):
        self.jar("26.10.2")
        self.jar("26.10.10")
        path = self.bundle("26.10.10")
        self.assertEqual(self.run_cache("resolve").stdout.strip(), str(path))

    def test_newer_jar_wins_over_older_bundle(self):
        self.bundle("26.10.2")
        path = self.jar("26.10.10")
        self.assertEqual(self.run_cache("resolve").stdout.strip(), str(path))

    def test_foreign_and_broken_bundles_are_ignored(self):
        self.bundle("26.10.3", "macos-arm64")
        self.bundle("26.10.4").chmod(0o644)
        path = self.jar("26.10.2")
        self.assertEqual(self.run_cache("resolve").stdout.strip(), str(path))

    def test_downloads_verified_bundle_and_can_launch_it(self):
        self.release()
        launcher = self.run_cache("resolve").stdout.strip()
        result = subprocess.run([launcher], capture_output=True, text=True, check=True)
        self.assertEqual(result.stdout, "bundle works\n")
        self.assertFalse(list(self.cache.rglob(".download-*")))

    def test_old_release_falls_back_to_jar(self):
        self.release("26.04.5", platform=None)
        path = self.run_cache("resolve", "26.04").stdout.strip()
        self.assertTrue(path.endswith("v26.04.5.jar"))
        self.assertEqual(Path(path).read_bytes(), JAR)

    def test_unsupported_platform_falls_back_to_jar(self):
        self.env["TEST_ARCH"] = "ppc64le"
        self.release()
        self.assertTrue(self.run_cache("resolve").stdout.strip().endswith(".jar"))

    def test_update_upgrades_jar_to_bundle_without_deleting_cached_versions(self):
        old = self.jar("26.10.1")
        same_version = self.jar("26.10.2")
        self.release()
        self.assertIn("bin/nextflow-lsp", self.run_cache("update").stdout)
        self.assertTrue(old.exists())
        self.assertTrue(same_version.exists())

    def test_checksum_failure_keeps_existing_cache_and_cleans_temporary_files(self):
        old = self.jar("26.10.1")
        self.release(bad_checksum=True)
        result = self.run_cache("update", success=False)
        self.assertIn("Checksum mismatch", result.stderr)
        self.assertTrue(old.exists())
        self.assertFalse(list(self.cache.rglob(".download-*")))
        self.assertFalse(list(self.cache.rglob("nextflow-lsp")))

    def test_archive_path_traversal_is_rejected(self):
        self.release(unsafe=True)
        self.assertIn("Unsafe bundle path", self.run_cache("resolve", success=False).stderr)
        self.assertFalse(list(self.cache.rglob("outside")))

    def test_invalid_jar_is_rejected(self):
        self.release(platform=None)
        (self.remote / "language-server-all.jar").write_bytes(b"not a jar")
        self.assertIn("not a valid JAR", self.run_cache("resolve", success=False).stderr)
        self.assertFalse(list(self.cache.rglob("*.jar")))

    def test_remote_patch_versions_are_sorted_numerically(self):
        self.release("26.10.10", platform=None)
        (self.remote / "releases.json").write_text(json.dumps([
            {"tag_name": tag} for tag in ["v26.10.2", "v26.10.10", "v26.10.11-PREVIEW", "v26.04.99"]
        ], indent=2))
        self.assertTrue(self.run_cache("resolve").stdout.strip().endswith("v26.10.10.jar"))

    def test_check_recognizes_bundle_version(self):
        self.bundle("26.10.2")
        self.release()
        self.assertIn("up to date", self.run_cache("check").stdout)

    def test_offline_check_reports_cached_server(self):
        self.bundle("26.10.2")
        self.env["TEST_OFFLINE"] = "1"
        self.assertIn("using local cache", self.run_cache("check").stdout)
        self.run_cache("update", success=False)

    def test_arm_linux_and_apple_silicon_caches(self):
        for system, architecture, translated, platform in [
            ("Linux", "aarch64", "0", "linux-arm64"),
            ("Darwin", "arm64", "0", "macos-arm64"),
            ("Darwin", "x86_64", "1", "macos-arm64"),
        ]:
            with self.subTest(platform=platform, architecture=architecture):
                self.env.update(TEST_SYSTEM=system, TEST_ARCH=architecture, TEST_ROSETTA=translated)
                path = self.bundle("26.10.2", platform)
                self.assertEqual(self.run_cache("resolve").stdout.strip(), str(path))

    def test_invalid_version_is_rejected_before_network_access(self):
        self.run_cache("resolve", "../../other", success=False)
        self.assertFalse(self.calls.exists())


if __name__ == "__main__":
    unittest.main()
