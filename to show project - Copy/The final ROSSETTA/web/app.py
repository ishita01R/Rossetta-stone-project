"""
Web front end for the Mini C to Python compiler.

From the project root:

    python web/app.py

Then open http://127.0.0.1:5080
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from flask import Flask, jsonify, render_template, request

from c2py.pipeline import compile_source_with_errors
from c2py.runner import run_python_source

app = Flask(
    __name__,
    template_folder=str(Path(__file__).parent / "templates"),
    static_folder=str(Path(__file__).parent / "static"),
)


@app.after_request
def no_cache(response):
    """Browsers often keep old JS; always fetch fresh HTML and scripts."""
    if response.content_type and (
        "text/html" in response.content_type
        or "javascript" in response.content_type
        or "text/css" in response.content_type
    ):
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate"
        response.headers["Pragma"] = "no-cache"
    return response


def _read_source(body: dict) -> str | tuple[None, str]:
    source = body.get("source", "")
    if not isinstance(source, str):
        return None, "Expected a text field named source."
    return source, ""


@app.route("/")
def home():
    return render_template("index.html")


@app.post("/api/compile")
def api_compile():
    body = request.get_json(silent=True) or {}
    source, err = _read_source(body)
    if source is None:
        return jsonify(ok=False, error=err), 400

    python_code, compile_err = compile_source_with_errors(source)
    if compile_err:
        return jsonify(ok=False, error=compile_err)

    return jsonify(ok=True, python=python_code)


@app.post("/api/run")
def api_run():
    body = request.get_json(silent=True) or {}
    python_code = body.get("python", "")
    if not isinstance(python_code, str):
        return jsonify(ok=False, error="Expected a text field named python."), 400
    if not python_code.strip():
        return jsonify(ok=False, error="Nothing to run. Convert your C code first."), 400

    stdout, stderr, exit_code = run_python_source(python_code)
    return jsonify(ok=True, stdout=stdout, stderr=stderr, exit_code=exit_code)


@app.post("/api/convert_and_run")
def api_convert_and_run():
    """Compile C, run the generated Python, return both."""
    body = request.get_json(silent=True) or {}
    source, err = _read_source(body)
    if source is None:
        return jsonify(ok=False, error=err), 400
    if not source.strip():
        return jsonify(ok=False, error="Enter some C code first.")

    python_code, compile_err = compile_source_with_errors(source)
    if compile_err:
        return jsonify(ok=False, error=compile_err)

    stdout, stderr, exit_code = run_python_source(python_code)
    return jsonify(
        ok=True,
        python=python_code,
        stdout=stdout,
        stderr=stderr,
        exit_code=exit_code,
    )


PORT = 5080


if __name__ == "__main__":
    print("Mini C to Python")
    print(f"Open http://127.0.0.1:{PORT} in your browser.")
    print("Stop any older copy of this app if you still have another tab open.")
    app.run(host="127.0.0.1", port=PORT, debug=False)
