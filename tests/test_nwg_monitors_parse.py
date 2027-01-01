"""Contracts of the nwg-displays converter: one input line, one monitor state."""
from pathlib import Path
import subprocess
import tempfile
import unittest

PARSER = (
    Path(__file__).resolve().parents[1]
    / "src/usr/share/argvus/display/sh/nwg-monitors-parse.sh"
)


def parse(text):
    """Returns the state lines that the converter writes for `text`."""
    with tempfile.TemporaryDirectory() as directory:
        source = Path(directory) / "monitors.conf"
        state = Path(directory) / "state"
        source.write_text(text)
        state.touch()
        subprocess.run(
            ["sh", "-eu", "-c", '. "$1"; parse_nwg_monitors_conf "$2" "$3"', "sh",
             str(PARSER), str(source), str(state)],
            check=True,
        )
        return state.read_text().splitlines()


class NwgMonitors(unittest.TestCase):
    def test_full_line(self):
        self.assertEqual(
            parse("monitor=DP-1,2560x1440@143.91,1920x0,1.25\n"),
            [
                "DP-1.resolution=2560x1440",
                "DP-1.refresh=143.91",
                "DP-1.position=1920x0",
                "DP-1.scale=1.25",
            ],
        )

    def test_origin_is_not_written_and_hz_is_removed(self):
        self.assertEqual(
            parse("monitor = HDMI-A-1, 1920x1080@60Hz, 0x0, 1"),
            [
                "HDMI-A-1.resolution=1920x1080",
                "HDMI-A-1.refresh=60",
                "HDMI-A-1.scale=1",
            ],
        )

    def test_disabled_monitor(self):
        for word in ("disable", "disabled"):
            self.assertEqual(parse(f"monitor=DP-2,{word}\n"), ["DP-2.enabled=false"])

    def test_rotation_on_its_own_line_and_inline(self):
        for code, degrees in (("0", 0), ("1", 90), ("2", 180), ("3", 270)):
            self.assertEqual(
                parse(f"monitor=DP-1,transform,{code}\n"), [f"DP-1.rotation={degrees}"]
            )
        self.assertIn("DP-1.rotation=270", parse("monitor=DP-1,1920x1080@60,0x0,1,3\n"))

    def test_mirror_and_bitdepth(self):
        self.assertEqual(
            parse("monitor=DP-1,mirror,HDMI-A-1\nmonitor=DP-1,bitdepth,10\n"),
            ["DP-1.mirror=HDMI-A-1", "DP-1.bitdepth=10"],
        )

    def test_automatic_mode_fixes_no_resolution(self):
        """A virtual machine needs this to follow the size of its window."""
        self.assertEqual(parse("monitor=Virtual-1,preferred,auto,1\n"), ["Virtual-1.scale=1"])

    def test_comments_and_other_keywords_are_ignored(self):
        self.assertEqual(parse("# monitor=DP-1,disable\n\nworkspace=1,monitor:DP-1\n"), [])


if __name__ == "__main__":
    unittest.main()
