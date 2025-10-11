#!/usr/bin/env python3
"""
Extract ETH exam questions to JSON using Google Gemini 2.5 Flash.

Usage:
  python extract_from_pdf.py <input.pdf> <output.json> [--api-key YOUR_KEY]

Environment:
  - GOOGLE_API_KEY: If set, used as the API key unless --api-key is provided.

Requirements:
  - Python 3.9+
  - pip install google-generativeai

Notes:
  - This script reads the extraction instructions from extractionPrompt.md (located at the project root). For backwards compatibility, it also checks next to this script.
  - It uploads the input PDF to Gemini and requests a JSON-only response.
  - The model name is set to "gemini-2.5-flash". If this model name is not yet available
    in your region or SDK version, try a close alternative (e.g., "gemini-2.0-flash").
"""

import argparse
import json
import os
import sys
import time
from typing import Any

try:
    import google.generativeai as genai
except Exception as e:  # pragma: no cover
    print("Missing dependency: google-generativeai\nInstall with: pip install google-generativeai", file=sys.stderr)
    raise


MODEL_NAME = "gemini-2.5-flash"
# Resolve prompt location: try next to this script and then at project root.
_PROMPT_CANDIDATES = [
    os.path.join(os.path.dirname(__file__), "extractionPrompt.md"),
    os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "extractionPrompt.md")),
]

def _resolve_prompt_file() -> str:
    for p in _PROMPT_CANDIDATES:
        if os.path.isfile(p):
            return p
    # If none found, return preferred root path for error clarity
    return _PROMPT_CANDIDATES[-1]

PROMPT_FILE = _resolve_prompt_file()


def load_prompt(path: str) -> str:
    if not os.path.isfile(path):
        raise FileNotFoundError(f"Prompt file not found: {path}")
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def wait_for_file_active(file_obj, timeout_sec: int = 300, poll_interval: float = 2.0):
    start = time.time()
    announced = False
    dots = 0
    while True:
        file_obj = genai.get_file(file_obj.name)
        state = getattr(file_obj, "state", None)
        if state == "ACTIVE":
            elapsed = time.time() - start
            print(f"PDF processing state: ACTIVE (ready) after {elapsed:.1f}s", file=sys.stderr, flush=True)
            return file_obj
        if state == "FAILED":
            raise RuntimeError(f"File processing failed on server: {file_obj.name}")
        if time.time() - start > timeout_sec:
            raise TimeoutError("Timed out waiting for uploaded file to become ACTIVE")
        if not announced:
            print("Waiting for server to process PDF (state=ACTIVE)...", file=sys.stderr, flush=True)
            announced = True
        # progress heartbeat
        sys.stderr.write(".")
        sys.stderr.flush()
        dots += 1
        if dots % 50 == 0:
            # newline every so often to keep logs readable
            sys.stderr.write(f" {state or 'UNKNOWN'}\n")
            sys.stderr.flush()
        time.sleep(poll_interval)


def to_json_text(resp) -> str:
    """Return response text expected to be JSON."""
    # Prefer candidates[0].content.parts if available; fall back to .text
    try:
        if hasattr(resp, "candidates") and resp.candidates:
            # Newer SDKs can yield structured mime types; we still join text parts.
            parts = []
            for part in getattr(resp.candidates[0].content, "parts", []) or []:
                # part can be a dict-like or an object with .text
                text = getattr(part, "text", None)
                if text:
                    parts.append(text)
            if parts:
                return "".join(parts).strip()
    except Exception:
        pass
    # Fallback
    return (getattr(resp, "text", None) or "").strip()


def parse_args(argv: list[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Extract questions JSON from a PDF using Gemini 2.5 Flash.")
    p.add_argument("input_pdf", help="Path to the input PDF file")
    p.add_argument("output_json", help="Path to write the JSON output")
    p.add_argument("--api-key", dest="api_key", default=None, help="Google API key (overrides GOOGLE_API_KEY)")
    p.add_argument("--model", default=MODEL_NAME, help=f"Model name to use (default: {MODEL_NAME})")
    p.add_argument("--timeout", type=int, default=600, help="Request timeout in seconds (default: 600)")
    return p.parse_args(argv)


def main(argv: list[str]) -> int:
    args = parse_args(argv)

    # Resolve API key
    api_key = args.api_key or os.getenv("GOOGLE_API_KEY")
    if not api_key:
        print("Error: Provide an API key via --api-key or GOOGLE_API_KEY env var.", file=sys.stderr)
        return 2

    # Validate input
    in_path = os.path.abspath(args.input_pdf)
    out_path = os.path.abspath(args.output_json)
    if not os.path.isfile(in_path):
        print(f"Error: Input PDF not found: {in_path}", file=sys.stderr)
        return 2

    # Load prompt
    try:
        system_prompt = load_prompt(PROMPT_FILE)
    except Exception as e:
        print(f"Error loading prompt file: {e}", file=sys.stderr)
        return 2

    # Configure SDK
    print(f"Using model: {args.model}", file=sys.stderr)
    print(f"Prompt file: {PROMPT_FILE}", file=sys.stderr)
    try:
        in_size = os.path.getsize(in_path)
        print(f"Input PDF: {in_path} ({in_size} bytes)", file=sys.stderr)
    except Exception:
        print(f"Input PDF: {in_path}", file=sys.stderr)
    print("Configuring Gemini SDK...", file=sys.stderr)
    genai.configure(api_key=api_key)
    print("SDK configured.", file=sys.stderr)

    # Upload PDF
    try:
        print("Uploading PDF to Gemini...", file=sys.stderr)
        uploaded = genai.upload_file(path=in_path)
        print(f"Uploaded. Server file name: {uploaded.name}", file=sys.stderr)
        uploaded = wait_for_file_active(uploaded)
    except Exception as e:
        print(f"Error uploading/processing PDF with Gemini: {e}", file=sys.stderr)
        return 1

    # Prepare model
    try:
        model = genai.GenerativeModel(
            model_name=args.model,
            system_instruction=system_prompt,
            generation_config={
                # Force JSON-only output
                "response_mime_type": "application/json",
                # Leave model free-form; prompt enforces schema.
            },
        )
    except TypeError:
        # Fallback for older SDK signature
        model = genai.GenerativeModel(args.model)

    # Generate
    try:
        # We send a short user message to reference the uploaded file and remind of constraints.
        user_content = [
            "Parse the attached PDF according to the system instructions. Output only the JSON object.",
            uploaded,
        ]
        print(f"Requesting generation (timeout={args.timeout}s). Streaming response...", file=sys.stderr)
        text_chunks = []
        try:
            stream = model.generate_content(user_content, request_options={"timeout": args.timeout}, stream=True)
            received = 0
            for event in stream:
                part = getattr(event, "text", None)
                if part:
                    text_chunks.append(part)
                    received += len(part)
                    # heartbeat per chunk
                    sys.stderr.write(".")
                    sys.stderr.flush()
            # ensure completion
            try:
                stream.resolve()
            except Exception:
                pass
            sys.stderr.write("\n")
            text = "".join(text_chunks)
        except TypeError:
            # Older SDK may not support stream kwarg; fall back to non-streaming
            print("Streaming not supported by this SDK version; falling back to non-streaming.", file=sys.stderr)
            print("Waiting for model response...", file=sys.stderr)
            resp = model.generate_content(user_content, request_options={"timeout": args.timeout})
            text = to_json_text(resp)
    except Exception as e:
        print(f"Error generating content: {e}", file=sys.stderr)
        return 1

    # Extract text and ensure it's valid JSON
    if not text:
        print("Error: Empty response from the model.", file=sys.stderr)
        return 1
    print(f"Received {len(text)} characters from model.", file=sys.stderr)

    # Some SDKs may still wrap code fences; strip them if present
    stripped = text.strip()
    if stripped.startswith("```"):
        # Remove leading fence and possible language hint
        stripped = stripped.split("\n", 1)[1] if "\n" in stripped else ""
        # Remove trailing fence
        if stripped.rstrip().endswith("```"):
            stripped = stripped.rsplit("```", 1)[0]
        text = stripped.strip()

    # Validate JSON
    try:
        data: Any = json.loads(text)
    except json.JSONDecodeError as e:
        # If the model returned minor trailing characters, try to salvage by trimming
        # common artifacts like stray backticks/whitespace.
        salvage = text.strip().strip("`").strip()
        try:
            data = json.loads(salvage)
        except Exception:
            print("Model response was not valid JSON. First 500 chars:", file=sys.stderr)
            print(text[:500], file=sys.stderr)
            print(f"JSON error: {e}", file=sys.stderr)
            return 1

    # Ensure top-level structure contains "questions"
    if not isinstance(data, dict) or "questions" not in data:
        print("Warning: JSON does not contain top-level 'questions' field as expected.", file=sys.stderr)

    # Write output
    try:
        os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"Error writing output JSON: {e}", file=sys.stderr)
        return 1

    print(f"Wrote JSON to: {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
