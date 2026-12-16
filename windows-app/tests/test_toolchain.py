"""Static toolchain fixtures. No real Android SDK or Java installation needed."""
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from adha_pro.diagnostics import toolchain as tc


class ToolchainTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.home = self.root / "home"
        self.home.mkdir()

    def make(self, rel, contents=""):
        path = self.root / rel
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_text(contents, encoding="utf-8")
        return path

    def executable(self, rel):
        path = self.make(rel, "# Do not execute this fixture.")
        path.chmod(0o755)
        return path

    def inventory(self, path=(), windows=False, config=None, **kwargs):
        sep = ";" if windows else ":"
        env = {"PATH": sep.join(map(str, path)), **(config or {})}
        with patch("subprocess.Popen", side_effect=AssertionError("Inventory must not run a process")):
            return tc.inspect_toolchain(env=env, home=self.home, windows=windows, **kwargs)

    def test_windows_managed_bundled_path_order(self):
        a = self.executable("managed/adb.exe")
        f = self.executable("bundled/fastboot.exe")
        p = self.executable("path/adb.exe")
        p2 = self.executable("another/adb.exe")
        self.make("managed/source.properties", "Pkg.Revision=35.0.2")
        self.make("bundled/source.properties", "Pkg.Revision=36.0.0")
        self.make("path/source.properties", "Pkg.Revision=34.0.5")
        result = self.inventory([p.parent, p2.parent], True, platform_tools=a.parent,
                                bundled_platform_tools=f.parent)
        adb, fastboot = result.tools
        self.assertEqual(adb.effective.path, a)
        self.assertEqual(adb.path_first.path, p)
        self.assertEqual(adb.path_first.package_revision, "34.0.5")
        self.assertEqual([cand.path for cand in adb.shadows], [p, p2])
        self.assertEqual(fastboot.effective.path, f)
        self.assertTrue(any("different package revisions" in item for item in result.issues))
        self.assertTrue(any("ADHA and PATH select different adb" in item for item in result.issues))

    def test_windows_pathext_and_case_insensitive_env_keys(self):
        bat = self.executable("path/adb.cmd")
        exe = self.executable("path/adb.exe")
        result = self.inventory([exe.parent], True, {"pathext": ".CMD;.EXE"})
        self.assertEqual([cand.path for cand in result.tools[0].path_candidates], [bat, exe])

    @unittest.skipIf(os.name == "nt", "POSIX execute permission only")
    def test_linux_does_not_prefer_managed_or_nonexecutable_file(self):
        a = self.make("ordinary/adb")
        p = self.executable("path/adb")
        f = self.executable("managed/adb")
        result = self.inventory([a.parent, p.parent], platform_tools=f.parent)
        self.assertEqual([cand.path for cand in result.tools[0].path_candidates], [p])
        self.assertEqual(result.tools[0].effective.path, p)
        self.assertFalse(result.tools[0].shadows)

    def test_symlink_alias_is_not_another_executable(self):
        windows = os.name == "nt"
        name = "adb.exe" if windows else "adb"
        target = self.executable("sdk-tools/" + name)
        self.make("sdk-tools/source.properties", "Pkg.Revision=35.0.2")
        alias = self.root / "system-bin" / name
        alias.parent.mkdir()
        try:
            alias.symlink_to(target)
        except OSError:
            self.skipTest("Symlink creation unavailable")
        tool = self.inventory([alias.parent, target.parent], windows).tools[0]
        self.assertEqual(tool.effective.path, alias)
        self.assertEqual(tool.effective.resolved_path, target)
        self.assertEqual(tool.effective.package_revision, "35.0.2")
        self.assertFalse(tool.shadows)

    def test_ignores_relative_and_unc_path_entries(self):
        result = self.inventory(["relative", "//server/share", ""])
        self.assertTrue(any("not inspected" in note for note in result.issues))
        self.assertTrue(all(tool.effective is None for tool in result.tools))

    def test_sdk_package_evidence_and_android_home_precedence(self):
        self.make("sdk/platforms/android-35/android.jar")
        self.make("sdk/platforms/android-35/source.properties", "Pkg.Revision=2")
        self.make("sdk/platforms/android-34/source.properties", "Pkg.Revision=3")
        self.make("sdk/build-tools/35.0.0/aapt2.exe")
        self.make("sdk/cmdline-tools/latest/bin/sdkmanager.bat")
        self.make("other/platform-tools/adb.exe")
        settings = {"ANDROID_HOME": str(self.root / "sdk"), "ANDROID_SDK_ROOT": str(self.root / "other")}
        result = self.inventory(windows=True, config=settings, required_sdk_platform=35)
        self.assertTrue(result.sdk.platform_ready)
        self.assertEqual(result.sdk.source, "ANDROID_HOME")
        self.assertEqual({p.name: p.revision for p in result.sdk.packages},
                         {"platforms;android-35": "2", "build-tools;35.0.0": None, "cmdline-tools;latest": None})
        self.assertTrue(any("point to different SDKs" in note for note in result.issues))
        missed = self.inventory(windows=True, config=settings, required_sdk_platform="android-34")
        self.assertFalse(missed.sdk.platform_ready)

    @unittest.skipUnless(sys.platform.startswith("linux"), "Linux SDK default only")
    def test_sdk_defaults_and_invalid_env(self):
        self.make("home/Android/Sdk/platform-tools/adb")
        self.make("home/Android/Sdk/platform-tools/fastboot")
        result = self.inventory(config={"ANDROID_HOME": "relative"})
        self.assertEqual(result.sdk.root, self.home / "Android" / "Sdk")
        self.assertTrue(any("does not point" in note for note in result.issues))

    def test_jdk_and_path_mismatch(self):
        j = self.executable("jdk/bin/java.exe")
        self.executable("jdk/bin/javac.exe")
        self.make("jdk/release", 'JAVA_VERSION="17.0.12"\n')
        alt = self.executable("other-jdk/bin/java.exe")
        result = self.inventory([alt.parent], True, {"JAVA_HOME": str(j.parent.parent)}, required_java=17)
        self.assertTrue(result.java.has_compiler)
        self.assertEqual(result.java.major, 17)
        self.assertEqual(result.java.path_first.path, alt)
        self.assertEqual(result.java.source, "JAVA_HOME")
        self.assertIn("meets the requested minimum", result.java.status)
        self.assertTrue(any("different Java executables" in note for note in result.issues))

    def test_jre_is_not_a_jdk_and_legacy_major_is_parsed(self):
        j = self.executable("jre/bin/java.exe")
        self.make("jre/release", 'JAVA_VERSION="1.8.0_382"\n')
        settings = {"JAVA_HOME": str(j.parent.parent)}
        result = self.inventory(windows=True, config=settings, required_java=17)
        self.assertFalse(result.java.has_compiler)
        self.assertEqual(result.java.major, 8)
        self.assertIn("compiler not found", result.java.status)
        self.executable("jre/bin/javac.exe")
        old = self.inventory(windows=True, config=settings, required_java=17)
        self.assertIn("JDK 17+", old.java.status)

    def test_no_guesses_from_oversized_or_duplicate_metadata(self):
        a = self.executable("tools/adb.exe")
        j = self.executable("jdk/bin/java.exe")
        self.executable("jdk/bin/javac.exe")
        self.make("tools/source.properties", "Pkg.Revision=36.0.0\nPkg.Revision=1.0.0")
        self.make("jdk/release", 'JAVA_VERSION="17.0.12"\n' + "x" * 65536)
        result = self.inventory([a.parent, j.parent], True, required_java=17)
        self.assertIsNone(result.tools[0].effective.package_revision)
        self.assertIsNone(result.java.major)
        self.assertIn("unverified", result.java.status)

    def test_untrusted_strings_are_not_displayed_and_paths_are_optional(self):
        a = self.executable("tools-private/adb.exe")
        self.make("tools-private/source.properties", "Pkg.Revision=private-placeholder")
        result = self.inventory([a.parent], True)
        self.assertIn(str(a), tc.format_inventory(result))
        report = tc.format_inventory(result, include_paths=False)
        self.assertNotIn(str(self.root), report)
        self.assertNotIn("tools-private", report)
        self.assertNotIn("private-placeholder", report)
        self.assertIn("Versions come from local metadata", report)

    def test_symlinked_metadata_is_not_read(self):
        binary = self.executable("tools/adb.exe")
        metadata = self.make("external.properties", "Pkg.Revision=42.0.0")
        try:
            (binary.parent / "source.properties").symlink_to(metadata)
        except OSError:
            self.skipTest("Symlink creation unavailable")
        result = self.inventory([binary.parent], True)
        self.assertIsNone(result.tools[0].effective.package_revision)

    def test_bad_task_requirements_are_rejected(self):
        with self.assertRaises(ValueError):
            self.inventory(required_sdk_platform="../../private")
        with self.assertRaises(ValueError):
            self.inventory(required_java=True)
