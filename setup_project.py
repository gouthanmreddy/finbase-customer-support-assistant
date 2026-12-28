from pathlib import Path

for folder in ["app", "app/routes", "app/services", "app/schemas", "app/evaluation"]:
    path = Path("backend") / folder
    path.mkdir(parents=True, exist_ok=True)
    (path / "__init__.py").touch()

for folder in ["backend/data", "backend/vector_store", "tests"]:
    Path(folder).mkdir(parents=True, exist_ok=True)

files = {
    "backend/requirements.txt": "pdfplumber\npytest\n",
    "backend/.env.example": "GEMINI_API_KEY=\n",
    ".gitignore": ".env\n.venv/\n__pycache__/\n.pytest_cache/\nnode_modules/\ndist/\n",
    "README.md": "# FinBase Customer Support Assistant\n",
}
for name, text in files.items():
    if not Path(name).exists():
        Path(name).write_text(text)

print("Project folders created")