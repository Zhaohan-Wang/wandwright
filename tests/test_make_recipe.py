"""Recipe parsing and export boundaries. No installed printer software required."""
from contextlib import redirect_stderr
from io import StringIO
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1] / "skills" / "wandwright"
sys.path.insert(0, str(ROOT / "scripts"))
import make_recipe as tool


class MakeRecipeTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.recipe = self.folder / "网页 配方.json"
        self.output = self.folder / "新 目录"
        self.recipe.write_text('{"base":"21"}', encoding="utf-8")
        self.argv = [str(self.recipe), str(self.output)]
        self.args = [*self.argv, "--model", "A1", "--studio", sys.executable,
                     "--blender", sys.executable]

    def test_model_is_explicit_and_flags_do_not_abbreviate(self):
        for extra in ([], ["--model", "HRC"], ["--model", "A1", "--no"]):
            with redirect_stderr(StringIO()), self.assertRaises(SystemExit):
                tool.parse_args([*self.argv, *extra])
        for model in ("A1", "H2C", "P1S", "X1C"):
            args = tool.parse_args([*self.argv, "--model", model])
            self.assertEqual(args.model, model)
            self.assertFalse(args.no_ams)

    def test_explicit_paths_and_mac_bundle(self):
        exe = Path(sys.executable)
        self.assertEqual(tool.executable("studio", exe), exe.resolve())
        with self.assertRaises(FileNotFoundError):
            tool.executable("studio", self.folder/"missing")
        bundle = self.folder/"Blender Local.app"
        binary = bundle/"Contents"/"MacOS"/"blender"
        binary.parent.mkdir(parents=True)
        binary.touch(mode=0o755)
        with patch.object(tool.os, "access", return_value=True):
            self.assertEqual(tool.executable("blender", bundle), binary.resolve())

    def test_existing_output_is_never_written(self):
        self.output.mkdir()
        marker = self.output/"marker.txt"
        marker.write_bytes(b"original")
        with patch.object(tool, "run_logged") as run:
            with self.assertRaises(FileExistsError):
                tool.build(tool.parse_args(self.args))
            run.assert_not_called()
            self.assertEqual(marker.read_bytes(), b"original")

    def test_invalid_web_inputs_stop_before_launch(self):
        with patch.object(tool, "run_logged") as run:
            for data in ('{"base":"../21.json"}', '{"base":"21","studio":"oops"}',
                         '{"base":"21","base":"06"}', '{"base":"21","shaft":"54"}'):
                self.recipe.write_text(data, encoding="utf-8")
                with self.assertRaises(ValueError):
                    tool.build(tool.parse_args(self.args))
            run.assert_not_called()
            self.assertFalse(self.output.exists())

    def test_no_ams_requires_existing_joint_boundaries(self):
        with self.assertRaisesRegex(ValueError, "rings"):
            tool.build(tool.parse_args([*self.args, "--no-ams"]))
        self.assertFalse(self.output.exists())
        for style in ("rings", "slant"):
            data = {"base":"21", "paint":{"style":style}}
            self.recipe.write_text(json.dumps(data), encoding="utf-8-sig")
            design = tool.read_recipe(self.recipe, True)
            self.assertEqual(design, tool.remix.from_recipe(data))
            self.assertEqual(design["paint"], data["paint"])

    def test_only_allowlisted_files_reach_print_directory(self):
        def fake_job(spec, work, model, studio, blender, colors):
            self.assertEqual(spec, work/"design.json")
            self.assertEqual(model, "A1")
            self.assertEqual(blender, Path(sys.executable).resolve())
            self.assertEqual(studio, Path(sys.executable).resolve())
            (work/"plate_1.gcode").write_text("cache only")
            project = work/"fresh.3mf"
            project.write_bytes(b"test artifact")
            return [project], "assembly text", []
        self.recipe.write_text('{"base":"06"}')
        with patch.object(tool, "separate", side_effect=fake_job), \
                patch.object(tool, "whole") as whole:
            ready = tool.build(tool.parse_args([*self.args, "--no-ams"]))
            whole.assert_not_called()
        self.assertEqual(ready, self.output/"print")
        self.assertEqual({p.name for p in ready.iterdir()}, {"fresh.3mf","Assembly.txt"})
        self.assertEqual((ready/"fresh.3mf").read_bytes(), b"test artifact")
        self.assertTrue((self.output/"work"/"plate_1.gcode").exists())

    def test_no_publish_on_slicing_failure(self):
        with patch.object(tool, "whole", side_effect=RuntimeError("slice failed")):
            with self.assertRaisesRegex(RuntimeError, "slice failed"):
                tool.build(tool.parse_args(self.args))
        self.assertFalse((self.output/"print").exists())
        self.assertTrue((self.output/"work"/"design.json").is_file())


if __name__ == "__main__":
    unittest.main()
