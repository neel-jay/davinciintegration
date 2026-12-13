"""Tests for NaturalLanguageParser.

Run with:  python -m unittest test_natural_language_parser -v
(stdlib only — no DaVinci Resolve required.)
"""
import os
import unittest

from natural_language_parser import CommandType, NaturalLanguageParser


class TestParse(unittest.TestCase):
    def setUp(self):
        self.p = NaturalLanguageParser()

    def test_demo_commands_all_parse(self):
        # Every command from the module's own __main__ demo (previously
        # "Export as 1080p mp4 to Desktop" crashed with TypeError).
        commands = [
            "Create a new project called My Vacation Video",
            "Import /path/to/video.mp4",
            "Add the video to track 1",
            "Cut the clip at 5 seconds",
            "Export as 1080p mp4 to Desktop",
            "Switch to the color page",
            "Create a timeline called Main Edit",
            "Make it warmer",
            "Render the project as high quality mov",
        ]
        for cmd in commands:
            with self.subTest(cmd=cmd):
                self.assertNotEqual(self.p.parse(cmd).command_type, CommandType.UNKNOWN)

    def test_import_path(self):
        r = self.p.parse("Import /path/to/video.mp4")
        self.assertEqual(r.command_type, CommandType.IMPORT_MEDIA)
        self.assertEqual(r.parameters["file_paths"], ["/path/to/video.mp4"])

    def test_import_multiple_and_destination_suffix(self):
        r = self.p.parse("import a.mp4, b.mp4 to the media pool")
        self.assertEqual(r.command_type, CommandType.IMPORT_MEDIA)
        self.assertEqual(r.parameters["file_paths"], ["a.mp4", "b.mp4"])

    def test_add_video_to_track(self):
        r = self.p.parse("Add the video to track 1")
        self.assertEqual(r.command_type, CommandType.ADD_CLIP)
        self.assertEqual(r.parameters["track"], 1)

    def test_add_video_to_timeline(self):
        r = self.p.parse("add video.mp4 to the timeline")
        self.assertEqual(r.command_type, CommandType.ADD_CLIP)
        self.assertEqual(r.parameters["clip_name"], "video.mp4")

    def test_split_at_frame(self):
        r = self.p.parse("split at frame 120")
        self.assertEqual(r.command_type, CommandType.CUT_CLIP)
        self.assertEqual(r.parameters["time"]["frames"], 120)
        self.assertEqual(r.parameters["frame"], 120)

    def test_cut_at_timecode(self):
        r = self.p.parse("cut the clip at 00:01:30:12")
        self.assertEqual(r.command_type, CommandType.CUT_CLIP)
        self.assertEqual(r.parameters["time"]["seconds"], 90.0)
        self.assertEqual(r.parameters["time"]["frames"], 12)
        self.assertEqual(r.parameters["frame"], 90 * 24 + 12)

    def test_export_preset_resolution(self):
        r = self.p.parse("Export as 1080p mp4 to Desktop")
        self.assertEqual(r.command_type, CommandType.EXPORT)
        self.assertEqual(r.parameters["resolution"], "1920x1080")
        self.assertEqual(r.parameters["format"], "mp4")
        self.assertEqual(r.parameters["directory"], os.path.expanduser("~/Desktop"))

    def test_export_explicit_resolution_and_file_path(self):
        r = self.p.parse("export as 1280x720 to /tmp/renders/out.mov")
        self.assertEqual(r.command_type, CommandType.EXPORT)
        self.assertEqual(r.parameters["resolution"], "1280x720")
        self.assertEqual(r.parameters["directory"], "/tmp/renders")

    def test_export_no_bogus_resolution_from_filename(self):
        r = self.p.parse("export video2024.mp4 to Desktop")
        self.assertEqual(r.command_type, CommandType.EXPORT)
        self.assertNotIn("resolution", r.parameters)

    def test_parse_batch_keeps_names_with_and(self):
        cmds = self.p.parse_batch("create a new project called Rock and Roll")
        self.assertEqual(len(cmds), 1)
        self.assertEqual(cmds[0].parameters["name"], "Rock and Roll")

    def test_parse_batch_splits_on_then(self):
        cmds = self.p.parse_batch("import a.mp4; then switch to the color page")
        self.assertEqual([c.command_type for c in cmds],
                         [CommandType.IMPORT_MEDIA, CommandType.SWITCH_PAGE])


if __name__ == "__main__":
    unittest.main()
