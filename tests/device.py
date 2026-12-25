"""Check a freshly started sample on an ARM64 device through its accessibility tree."""

import argparse
import re
import subprocess
import time
import xml.etree.ElementTree as ET


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--serial", required=True)
    parser.add_argument("--application-id", required=True)
    parser.add_argument("--template", choices=["counter", "ui"], default="counter")
    options = parser.parse_args()
    adb = ["adb", "-s", options.serial]
    prefix = "Count " if options.template == "ui" else ""

    def observe(count):
        deadline = time.monotonic() + 40
        while time.monotonic() < deadline:
            raw = subprocess.check_output(
                [*adb, "exec-out", "uiautomator", "dump", "/dev/tty"], timeout=20
            )
            xml, end, _ = raw.partition(b"</hierarchy>")
            if not end:
                continue
            nodes = [
                node
                for node in ET.fromstring(xml + end).iter("node")
                if node.get("package") == options.application_id
            ]
            labels = {
                label: node
                for node in nodes
                for label in (node.get("text"), node.get("content-desc"))
                if label
            }
            if prefix + str(count) in labels and "Increment" in labels:
                return labels["Increment"]
        raise RuntimeError(
            f"Did not find Increment and {prefix}{count} for {options.application_id}"
        )

    def shell(*args):
        subprocess.run([*adb, "shell", *args], check=True, timeout=30)

    button = observe(0)
    x1, y1, x2, y2 = map(int, re.findall(r"-?\d+", button.get("bounds")))
    shell("input", "tap", str((x1 + x2) // 2), str((y1 + y2) // 2))
    observe(1)
    shell("input", "keyevent", "KEYCODE_HOME")
    component = options.application_id + "/org.scooplang.android.MainActivity"
    shell("am", "start", "-W", "-n", component)
    observe(1)
    shell("am", "start", "-W", "--activity-clear-top", "-n", component)
    observe(1)
    shell("am", "start", "-W", "-S", "-n", component)
    observe(0)
    print(
        options.application_id,
        "increment, resume, Activity recreation and process restart passed",
    )


if __name__ == "__main__":
    main()
