from pathlib import Path
import sys


def main() -> None:
    root = Path(__file__).resolve().parent
    deps = root / ".deps"

    sys.path.insert(0, str(deps))
    sys.path.insert(0, str(root))

    import uvicorn

    uvicorn.run("app.main:app", host="127.0.0.1", port=8010)


if __name__ == "__main__":
    main()
