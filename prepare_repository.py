"""Build the public source tree. Original organiser scans and private correspondence stay out."""
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parent
BASE = (
    "serve.py", "reproduce.py", "package_project.py", "prepare_repository.py", "package.json",
    "requirements-web.txt", "requirements.txt", "requirements-browser.txt", "Dockerfile",
    ".dockerignore", "render.yaml",
)
EVIDENCE = (
    "assets/dashboard-public.png", "assets/dashboard-full-python.png",
    "files/Centerland_Dashboard.html", "files/Centerland_Model.py",
    "files/Centerland_Regional_Data.csv", "files/Centerland_Annual_Finance.csv",
    "files/Centerland_Planner_Regions.csv", "files/Centerland_Planner_Finance.csv",
)


def package():
    paths = {name: ROOT / name for name in BASE + EVIDENCE}
    for directory in ("src", "tests", "data", "outputs", "docs"):
        for path in sorted((ROOT / directory).iterdir()):
            if path.is_file() and path.suffix in (".py", ".json", ".csv", ".md", ".js", ".cjs", ".mjs", ".html", ".yml", ".txt"):
                paths[path.relative_to(ROOT).as_posix()] = path
    paths.update({
        "README.md": ROOT / "docs/REPOSITORY.md",
        ".github/workflows/validation.yml": ROOT / "docs/github-ci.yml",
        ".gitignore": ROOT / "docs/gitignore.txt",
    })
    # The release audit is an observation of a specific past deployment, not a model input.
    paths.pop("outputs/public_release_audit.json", None)
    destination = ROOT / "files/Centerland_GitHub_Source.zip"
    with ZipFile(destination, "w", ZIP_DEFLATED) as archive:
        for name, path in sorted(paths.items()):
            archive.write(path, "centerland-decision-desk/" + name)
    with ZipFile(destination) as archive:
        assert archive.testzip() is None
        print(f"{len(archive.namelist())} public source files verified.")


if __name__ == "__main__":
    package()
