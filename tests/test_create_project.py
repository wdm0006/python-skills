import importlib
import importlib.util
import os
import py_compile
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path


SCRIPT = (
    Path(__file__).parents[1]
    / "skills"
    / "python"
    / "project-setup"
    / "scripts"
    / "create_project.py"
)
SPEC = importlib.util.spec_from_file_location("create_project", SCRIPT)
assert SPEC and SPEC.loader
CREATE_PROJECT = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = CREATE_PROJECT
SPEC.loader.exec_module(CREATE_PROJECT)


class CreateProjectTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.previous_cwd = Path.cwd()
        os.chdir(self.temp_dir.name)

    def tearDown(self):
        os.chdir(self.previous_cwd)
        self.temp_dir.cleanup()

    def test_dotted_distribution_name_uses_importable_package_name(self):
        project = CREATE_PROJECT.create_project("my.project")

        self.assertTrue((project / "src" / "my_project" / "__init__.py").is_file())
        self.assertTrue((project / "tests" / "test_my_project.py").is_file())
        sys.path.insert(0, str(project / "src"))
        try:
            package = importlib.import_module("my_project")
            self.assertEqual(package.__version__, "0.1.0")
        finally:
            sys.path.pop(0)
            sys.modules.pop("my_project", None)

    def test_invalid_package_name_fails_before_creating_directory(self):
        for name in ("bad.", "_hidden", "école", "123-library", "has!punctuation", "class"):
            with self.subTest(name=name):
                with self.assertRaisesRegex(ValueError, "valid Python package name"):
                    CREATE_PROJECT.create_project(name)
                self.assertFalse(Path(name).exists())

    def test_metadata_is_serialized_in_toml_and_python(self):
        author = 'O"Connor\\Tools'
        email = 'dev\\ops"team@example.com'
        description = 'A "quoted" \\library'

        project = CREATE_PROJECT.create_project(
            "quoted-library",
            author=author,
            email=email,
            description=description,
        )

        with (project / "pyproject.toml").open("rb") as file:
            metadata = tomllib.load(file)["project"]
        self.assertEqual(metadata["description"], description)
        self.assertEqual(metadata["authors"], [{"name": author, "email": email}])

        for python_file in project.rglob("*.py"):
            py_compile.compile(python_file, doraise=True)

    def test_generated_license_metadata_uses_spdx_expression(self):
        project = CREATE_PROJECT.create_project("sample-lib")

        with (project / "pyproject.toml").open("rb") as file:
            metadata = tomllib.load(file)["project"]
        self.assertEqual(metadata["license"], "MIT")
        self.assertEqual(metadata["classifiers"], [
            "Development Status :: 3 - Alpha",
            "Intended Audience :: Developers",
            "Programming Language :: Python :: 3",
            "Programming Language :: Python :: 3.10",
            "Programming Language :: Python :: 3.11",
            "Programming Language :: Python :: 3.12",
            "Programming Language :: Python :: 3.13",
        ])

    def test_generated_license_file_contains_mit_terms(self):
        project = CREATE_PROJECT.create_project("sample-lib")

        license_text = (project / "LICENSE").read_text()
        self.assertTrue(license_text.startswith("MIT License\n"))
        self.assertIn("Permission is hereby granted, free of charge", license_text)
        self.assertIn("The above copyright notice and this permission notice", license_text)
        self.assertIn('THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY', license_text)

    def test_license_is_templated(self):
        project = CREATE_PROJECT.create_project("bsd-lib", license_id="BSD-3-Clause")

        with (project / "pyproject.toml").open("rb") as file:
            metadata = tomllib.load(file)["project"]
        self.assertEqual(metadata["license"], "BSD-3-Clause")
        self.assertTrue((project / "LICENSE").read_text().startswith("BSD 3-Clause License\n"))
        self.assertIn("BSD-3-Clause", (project / "README.md").read_text())

    def test_unknown_license_has_no_generated_license_file(self):
        project = CREATE_PROJECT.create_project("apache-lib", license_id="Apache-2.0")

        with (project / "pyproject.toml").open("rb") as file:
            metadata = tomllib.load(file)["project"]
        self.assertEqual(metadata["license"], "Apache-2.0")
        self.assertFalse((project / "LICENSE").exists())

    def test_generated_python_files_end_with_single_newline(self):
        project = CREATE_PROJECT.create_project("sample-lib")

        init_py = project / "src" / "sample_lib" / "__init__.py"
        test_py = project / "tests" / "test_sample_lib.py"
        for python_file in (init_py, test_py):
            with self.subTest(python_file=python_file.name):
                contents = python_file.read_text()
                self.assertTrue(contents, "generated file should not be empty")
                self.assertTrue(
                    contents.endswith("\n"),
                    "generated Python file must end with a newline (Ruff W292)",
                )
                self.assertFalse(
                    contents.endswith("\n\n"),
                    "generated Python file must end with exactly one newline",
                )

    def test_first_commit_contract(self):
        project = CREATE_PROJECT.create_project("sample-lib")
        for file in project.rglob("*"):
            if file.is_file() and file.stat().st_size:
                self.assertTrue(file.read_bytes().endswith(b"\n"), file)
        workflow = (project / ".github/workflows/ci.yml").read_text()
        self.assertIn("uv sync --locked", workflow)
        self.assertNotIn("codecov", workflow)
        self.assertIn("ruff format --check", (project / "Makefile").read_text())
        for target in ("make lint", "make typecheck"):
            self.assertIn(target, workflow)
            self.assertIn(target, (project / ".pre-commit-config.yaml").read_text())

    def test_hyphenated_name_keeps_existing_layout(self):
        project = CREATE_PROJECT.create_project("my-library")

        self.assertTrue((project / "src" / "my_library").is_dir())
        self.assertTrue((project / "tests" / "test_my_library.py").is_file())


if __name__ == "__main__":
    unittest.main()
