#!/usr/bin/env python3
"""Verify a saved note API JSON against expected values, without a browser.

Usage:
  verify_note_api.py <api.json> [--expect-file prep.txt] [--json]

The API JSON is a file saved from https://note.com/api/v3/notes/<id>.
The body HTML is read from data.body, data.note_draft.body, or the first
string field named "body" found in the JSON.

The optional expect file is plain text, one paragraph per line, blank
lines ignored. When given, the script compares paragraph count,
character count, and the first / middle / last paragraph text.
"""
import argparse
import json
import re
import sys
from html.parser import HTMLParser


def find_body(obj):
    if isinstance(obj, dict):
        if isinstance(obj.get("body"), str) and obj["body"].strip():
            return obj["body"]
        for value in obj.values():
            found = find_body(value)
            if found:
                return found
    elif isinstance(obj, list):
        for value in obj:
            found = find_body(value)
            if found:
                return found
    return None


class BodyParser(HTMLParser):
    BLOCK_TAGS = {"p", "h1", "h2", "h3", "h4", "blockquote", "li"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.blocks = []          # list of (tag, text)
        self.images = 0
        self.empty_paragraphs = 0
        self._cur_tag = None
        self._cur_text = []

    def handle_starttag(self, tag, attrs):
        if tag == "img":
            self.images += 1
        if tag in self.BLOCK_TAGS:
            self._cur_tag = tag
            self._cur_text = []
        elif tag == "br" and self._cur_tag:
            self._cur_text.append("\n")

    def handle_data(self, data):
        if self._cur_tag:
            self._cur_text.append(data)

    def handle_endtag(self, tag):
        if tag == self._cur_tag and tag in self.BLOCK_TAGS:
            text = "".join(self._cur_text).strip()
            if tag == "p" and not text:
                self.empty_paragraphs += 1
            self.blocks.append((tag, text))
            self._cur_tag = None
            self._cur_text = []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("api_json")
    ap.add_argument("--expect-file")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    with open(args.api_json, encoding="utf-8") as f:
        data = json.load(f)

    body = find_body(data)
    if body is None:
        print("ERROR: no body field found in JSON", file=sys.stderr)
        return 2

    parser = BodyParser()
    parser.feed(body)
    paragraphs = [t for tag, t in parser.blocks if tag == "p"]
    headings = [t for tag, t in parser.blocks if tag in ("h1", "h2", "h3", "h4")]
    all_text = "".join(t for _, t in parser.blocks)

    result = {
        "blocks": len(parser.blocks),
        "paragraphs": len(paragraphs),
        "headings": len(headings),
        "images": parser.images,
        "empty_paragraphs": parser.empty_paragraphs,
        "characters_no_whitespace": len(re.sub(r"\s+", "", all_text)),
        "first": paragraphs[0] if paragraphs else "",
        "last": paragraphs[-1] if paragraphs else "",
    }

    ok = True
    if args.expect_file:
        with open(args.expect_file, encoding="utf-8") as f:
            expected = [line.strip() for line in f if line.strip()]
        checks = {
            "paragraph_count_match": len(expected) == len(paragraphs),
            "first_match": bool(expected) and paragraphs[:1] == expected[:1],
            "last_match": bool(expected) and paragraphs[-1:] == expected[-1:],
            "all_paragraphs_match": expected == paragraphs,
        }
        result["expected_paragraphs"] = len(expected)
        result["checks"] = checks
        ok = all(checks.values())

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        for key, value in result.items():
            print(f"{key}: {value}")
        print("verdict:", "OK" if ok else "MISMATCH")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
