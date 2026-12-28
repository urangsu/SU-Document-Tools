"""Fixed entry point for Explorer (pythonw -I, independent of the selected folder)."""
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from su_document_tools.qt_ui import main
    raise SystemExit(main())
