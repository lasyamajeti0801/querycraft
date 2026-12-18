"""Zlib compression wrapper for large cached query result payloads (pending benchmark)."""
import json
import zlib


def compress_payload(data: dict) -> bytes:
    return zlib.compress(json.dumps(data, default=str).encode("utf-8"))
