"""Exercise Gradle and adb process boundaries with the built command and the real Scoop PM."""

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1] / "target/scoop-android"

CHILD = r"""
import json
import os
import sys
from pathlib import Path

args = sys.argv[1:]
name = Path(sys.argv[0]).name
root = Path(os.environ["WORK"])
with (root / "calls").open("a", encoding="utf-8") as log:
    print(json.dumps([name, args, str(Path.cwd())]), file=log)
fail = os.getenv("FAIL")
if name == "gradle.py":
    assert Path(os.environ["SCOOP_ANDROID_EXECUTABLE"]).is_file()
    assert Path("scoop.generated.gradle").is_file()
    if fail == "gradle":
        print("Scoop compilation failed", file=sys.stderr)
        sys.exit(17)
    product = root / ("demo file.aab" if ":app:scoopReleaseBundle" in args else "demo file.apk")
    if fail != "missing":
        product.touch()
    print("Gradle log")
    if fail != "report":
        print("SCOOP_ANDROID_PRODUCT=" + json.dumps({
            "file": str(product), "adb": str(root / "adb"), "applicationId": "demo.actual"
        }))
elif args == ["devices"]:
    print("List of devices attached\nfirst\tdevice\nsecond\tdevice\nthird\toffline")
elif args[2] == "install":
    print("Failure [INSTALL_FAILED]" if fail == "install" else "Success")
elif args[2:6] == ["shell", "cmd", "package", "resolve-activity"]:
    print("No activity found" if fail == "resolve" else "demo.actual/demo.Launch$Alias")
elif args[2:5] == ["shell", "am", "start"]:
    print("Error: cannot start" if fail == "start" else "Status: ok")
else:
    raise AssertionError(args)
"""


@unittest.skipUnless(os.name == "posix", "stand-ins use a POSIX wrapper")
class CliTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name).resolve()
        self.project = self.root / "Counter 示例"
        self.host = self.project / "android"
        self.call("new", "--group", "dev.example", "--name", "counter")
        (self.host / "gradlew").write_text('exec python3 "$WORK/gradle.py" "$@"\n')
        for name in ("gradle.py", "adb"):
            path = self.root / name
            path.write_text("#!/usr/bin/env python3\n" + CHILD, encoding="utf-8")
            path.chmod(0o755)

    def call(self, command, *args, fail="", code=0):
        result = subprocess.run(
            [TOOL, command, self.project, *args],
            check=False,
            capture_output=True,
            env=dict(os.environ, WORK=str(self.root), FAIL=fail),
            text=True,
            timeout=45,
        )
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return result

    def calls(self):
        return [
            json.loads(line) for line in (self.root / "calls").read_text().splitlines()
        ]

    def test_installs_the_reported_apk_and_launches_the_resolved_activity(self):
        result = self.call("run", "--device", "second", "--release", "--offline")
        self.assertIn("Started demo.actual on second", result.stdout)
        self.assertNotIn("SCOOP_ANDROID_PRODUCT=", result.stdout)
        build, devices, install, resolve, launch = self.calls()
        self.assertEqual(build[2], str(self.host))
        self.assertEqual(
            build[1],
            [
                "--console=plain",
                ":app:scoopReleaseApk",
                "--offline",
                "-Pscoop.run=true",
            ],
        )
        self.assertEqual(devices[1], ["devices"])
        self.assertEqual(
            install[1],
            [
                "-s",
                "second",
                "install",
                "--no-incremental",
                "-r",
                str(self.root / "demo file.apk"),
            ],
        )
        self.assertEqual(resolve[1][-2:], ["-p", "demo.actual"])
        self.assertEqual(
            launch[1],
            [
                "-s",
                "second",
                "shell",
                "am",
                "start",
                "-W",
                "-S",
                "-n",
                "'demo.actual/demo.Launch$Alias'",
            ],
        )

    def test_bundle_does_not_touch_adb(self):
        result = self.call("build", "--profile", "release", "--bundle", "--no-sign")
        self.assertEqual(
            result.stdout.splitlines()[-1], str(self.root / "demo file.aab")
        )
        (build,) = self.calls()
        self.assertEqual(
            build[1],
            ["--console=plain", ":app:scoopReleaseBundle", "-Pscoop.unsigned=true"],
        )

    def test_failed_build_never_installs_a_stale_apk(self):
        self.call("build")
        failed = self.call("run", "--device", "first", fail="gradle", code=1)
        self.assertIn("exit status: 17", failed.stderr)
        self.assertIn("Scoop compilation failed", failed.stderr)
        self.call("run", "--device", "first", fail="report", code=1)
        self.assertEqual([call[0] for call in self.calls()], ["gradle.py"] * 3)

    def test_missing_product_stops_before_adb(self):
        self.call("run", fail="missing", code=1)
        self.assertEqual(len(self.calls()), 1)

    def test_ambiguous_and_offline_devices_are_not_installed(self):
        self.call("run", code=1)
        self.call("run", "--device", "third", code=1)
        self.assertEqual(
            [call[1] for call in self.calls() if call[0] == "adb"], [["devices"]] * 2
        )

    def test_each_device_failure_stops_immediately(self):
        for phase, count in (("install", 3), ("resolve", 4), ("start", 5)):
            with self.subTest(phase=phase):
                self.call("run", "--device", "first", fail=phase, code=1)
                self.assertEqual(len(self.calls()), count)
                (self.root / "calls").write_text("")

    def test_invalid_modes_are_usage_errors(self):
        self.call("build", "--profile", "debug", "--release", code=2)
        self.call("run", "--no-sign", code=2)
        self.assertFalse((self.root / "calls").exists())


if __name__ == "__main__":
    unittest.main()
