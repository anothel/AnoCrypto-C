#!/usr/bin/env python3
"""Compare a bounded local USTAR archive with independently supplied evidence."""

import argparse
from dataclasses import dataclass
import hashlib
import json
import os
import re
import stat
import sys
import zlib


MAX_ARCHIVE_BYTES = 32 * 1024 * 1024
MAX_TAR_BYTES = 128 * 1024 * 1024
MAX_MEMBER_BYTES = 32 * 1024 * 1024
MAX_MEMBERS = 4096
MAX_PATH_BYTES = 255
MAX_PATH_DEPTH = 32
MAX_INVENTORY_BYTES = 1024 * 1024
MAX_JSON_DEPTH = 3
BLOCK = 512
CHUNK = 64 * 1024
SCHEMA = "sdk-archive-inventory-v1"
SHA256 = re.compile(r"[0-9a-f]{64}")
COMPONENT = re.compile(r"[A-Za-z0-9._+-]+")


class InspectionError(Exception):
    """A rejection code safe to report without values from either input."""


@dataclass(frozen=True)
class Member:
    kind: str
    mode: int
    size_bytes: int
    sha256: str = ""
    target: str = ""


def read_input(path, limit, error):
    # Nonblocking open lets fstat reject a FIFO even if no producer is present.
    def open_readonly(filename, flags):
        return os.open(filename, flags | getattr(os, "O_NONBLOCK", 0))

    try:
        with open(path, "rb", opener=open_readonly) as stream:
            info = os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode):
                raise InspectionError(error)
            if info.st_size > limit:
                raise InspectionError("LIMIT_EXCEEDED")
            data = stream.read(limit + 1)
    except OSError:
        raise InspectionError(error) from None
    if len(data) > limit:
        raise InspectionError("LIMIT_EXCEEDED")
    return data


def check_path(path, *, link=False):
    code = "UNSAFE_LINK" if link else "UNSAFE_PATH"
    max_length = 100 if link else MAX_PATH_BYTES
    max_depth = 1 if link else MAX_PATH_DEPTH
    if not isinstance(path, str) or len(path) > max_length:
        raise InspectionError(code)
    parts = path.split("/")
    if len(parts) > max_depth or any(
        not COMPONENT.fullmatch(part) or part in (".", "..") for part in parts
    ):
        raise InspectionError(code)


def check_topology(members):
    for path in members:
        parent = path.rpartition("/")[0]
        while parent:
            if parent in members and members[parent].kind != "directory":
                raise InspectionError("UNSAFE_PATH")
            parent = parent.rpartition("/")[0]

    resolved = set()
    for path, member in members.items():
        if member.kind != "symlink":
            continue
        parent = path.rpartition("/")[0]
        prefix = parent + "/" if parent else ""
        chain = set()
        while path not in resolved and path not in chain:
            member = members.get(path)
            if member is None or member.kind == "directory":
                raise InspectionError("UNSAFE_LINK")
            if member.kind == "file":
                break
            chain.add(path)
            path = prefix + member.target
        if path in chain:
            raise InspectionError("UNSAFE_LINK")
        resolved.update(chain)


def check_json_depth(raw):
    # Bound nesting before handing untrusted input to the recursive decoder.
    depth = 0
    quoted = escaped = False
    for byte in raw:
        if quoted:
            if escaped:
                escaped = False
            elif byte == ord("\\"):
                escaped = True
            elif byte == ord('"'):
                quoted = False
        elif byte == ord('"'):
            quoted = True
        elif byte in b"[{":
            depth += 1
            if depth > MAX_JSON_DEPTH:
                raise InspectionError("LIMIT_EXCEEDED")
        elif byte in b"]}":
            depth -= 1
            if depth < 0:
                raise InspectionError("INVALID_INVENTORY")


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise InspectionError("DUPLICATE_INVENTORY_KEY")
        result[key] = value
    return result


def json_integer(value):
    if len(value) > 9:
        raise InspectionError("INVALID_INVENTORY")
    return int(value)


def reject_json_number(_value):
    raise InspectionError("INVALID_INVENTORY")


def inventory_member(record):
    if not isinstance(record, dict):
        raise InspectionError("INVALID_INVENTORY")
    kind = record.get("type")
    fields = {"type", "mode", "size_bytes"}
    if kind == "file":
        fields.add("sha256")
    elif kind == "symlink":
        fields.add("target")
    elif kind != "directory":
        raise InspectionError("INVALID_INVENTORY")
    if record.keys() != fields:
        raise InspectionError("INVALID_INVENTORY")
    mode = record["mode"]
    size = record["size_bytes"]
    if not isinstance(mode, str) or not re.fullmatch(r"[0-7]{4}", mode):
        raise InspectionError("INVALID_INVENTORY")
    if type(size) is not int or size < 0 or (kind != "file" and size != 0):
        raise InspectionError("INVALID_INVENTORY")
    if size > MAX_MEMBER_BYTES:
        raise InspectionError("LIMIT_EXCEEDED")
    digest = record.get("sha256", "")
    target = record.get("target", "")
    if kind == "file" and (not isinstance(digest, str) or not SHA256.fullmatch(digest)):
        raise InspectionError("INVALID_INVENTORY")
    if kind == "symlink":
        check_path(target, link=True)
    return Member(kind, int(mode, 8), size, digest, target)


def load_inventory(path):
    raw = read_input(path, MAX_INVENTORY_BYTES, "INVENTORY_INPUT_ERROR")
    check_json_depth(raw)
    try:
        document = json.loads(
            raw.decode("utf-8"), object_pairs_hook=unique_object,
            parse_int=json_integer, parse_float=reject_json_number,
            parse_constant=reject_json_number,
        )
    except (UnicodeError, json.JSONDecodeError):
        raise InspectionError("INVALID_INVENTORY") from None
    if (not isinstance(document, dict) or document.keys() != {"schema", "members"}
            or document["schema"] != SCHEMA or not isinstance(document["members"], dict)):
        raise InspectionError("INVALID_INVENTORY")
    records = document["members"]
    if len(records) > MAX_MEMBERS:
        raise InspectionError("LIMIT_EXCEEDED")
    if not records:
        raise InspectionError("INVALID_INVENTORY")
    members = {}
    for name, record in records.items():
        check_path(name)
        members[name] = inventory_member(record)
    check_topology(members)
    return members


def gzip_chunks(raw):
    if len(raw) < 10 or raw[:3] != b"\x1f\x8b\x08":
        raise InspectionError("INVALID_GZIP")
    if raw[3]:
        raise InspectionError("UNSUPPORTED_FORMAT")
    inflater = zlib.decompressobj(16 + zlib.MAX_WBITS)
    compressed = memoryview(raw)
    offset = total = 0
    pending = b""
    while not inflater.eof:
        if not pending and offset < len(compressed):
            pending = compressed[offset:offset + CHUNK]
            offset += len(pending)
        try:
            chunk = inflater.decompress(pending, min(CHUNK, MAX_TAR_BYTES - total + 1))
        except zlib.error:
            raise InspectionError("INVALID_GZIP") from None
        if inflater.eof and (inflater.unused_data or offset != len(compressed)):
            raise InspectionError("TRAILING_DATA")
        if not chunk and not pending and not inflater.eof:
            raise InspectionError("INVALID_GZIP")
        pending = inflater.unconsumed_tail
        total += len(chunk)
        if total > MAX_TAR_BYTES:
            raise InspectionError("LIMIT_EXCEEDED")
        if chunk:
            yield chunk


class TarStream:
    def __init__(self, raw):
        self.chunks = gzip_chunks(raw)
        self.pending = memoryview(b"")

    def read(self, size):
        result = bytearray()
        while len(result) < size:
            if not self.pending:
                self.pending = memoryview(next(self.chunks, b""))
                if not self.pending:
                    break
            count = min(size - len(result), len(self.pending))
            result.extend(self.pending[:count])
            self.pending = self.pending[count:]
        return bytes(result)

    def read_exactly(self, size):
        block = self.read(size)
        if len(block) != size:
            raise InspectionError("TRUNCATED_TAR")
        return block


def octal(field):
    match = re.fullmatch(rb" *([0-7]+)[\x00 ]+", field)
    if not match:
        raise InspectionError("INVALID_TAR_HEADER")
    return int(match[1], 8)


def text_field(field):
    value, _, padding = field.partition(b"\0")
    if any(padding) or any(byte < 32 or byte > 126 for byte in value):
        raise InspectionError("INVALID_TAR_HEADER")
    return value.decode("ascii")


def member_header(header):
    if header[257:265] != b"ustar\x0000":
        raise InspectionError("UNSUPPORTED_FORMAT")
    checksum = sum(header[:148]) + 8 * ord(" ") + sum(header[156:])
    if octal(header[148:156]) != checksum or any(header[500:]):
        raise InspectionError("INVALID_TAR_HEADER")
    kind = {b"0": "file", b"\0": "file", b"5": "directory", b"2": "symlink"}.get(
        header[156:157]
    )
    if kind is None:
        raise InspectionError("UNSUPPORTED_FORMAT")
    mode = octal(header[100:108])
    size = octal(header[124:136])
    if mode > 0o7777 or (kind != "file" and size != 0):
        raise InspectionError("INVALID_TAR_HEADER")
    if size > MAX_MEMBER_BYTES:
        raise InspectionError("LIMIT_EXCEEDED")
    # Read the standard fields the inventory does not compare. The raw digest
    # binds their bytes. Reject extensions and malformed encodings here.
    for field in (header[108:116], header[116:124], header[136:148]):
        octal(field)
    for field in (header[265:297], header[297:329]):
        text_field(field)
    for field in (header[329:337], header[337:345]):
        if any(field) and octal(field) != 0:
            raise InspectionError("UNSUPPORTED_FORMAT")

    name = text_field(header[:100])
    prefix = text_field(header[345:500])
    if kind == "directory" and name.endswith("/"):
        name = name[:-1]
    if not name:
        raise InspectionError("UNSAFE_PATH")
    if prefix:
        name = prefix + "/" + name
    check_path(name)
    target = text_field(header[157:257])
    if kind == "symlink":
        check_path(target, link=True)
    elif target:
        raise InspectionError("INVALID_TAR_HEADER")
    return name, Member(kind, mode, size, target=target)


def read_tar(raw):
    stream = TarStream(raw)
    members = {}
    while True:
        header = stream.read_exactly(BLOCK)
        if not any(header):
            if any(stream.read_exactly(BLOCK)):
                raise InspectionError("INVALID_TAR_END")
            break
        if len(members) == MAX_MEMBERS:
            raise InspectionError("LIMIT_EXCEEDED")
        name, member = member_header(header)
        if name in members:
            raise InspectionError("DUPLICATE_MEMBER")
        if member.kind == "file":
            digest = hashlib.sha256()
            remaining = member.size_bytes
            while remaining:
                count = min(remaining, CHUNK)
                digest.update(stream.read_exactly(count))
                remaining -= count
            if any(stream.read_exactly(-member.size_bytes % BLOCK)):
                raise InspectionError("INVALID_TAR_PADDING")
            member = Member(member.kind, member.mode, member.size_bytes, digest.hexdigest())
        members[name] = member
    while True:
        padding = stream.read(CHUNK)
        if not padding:
            break
        if len(padding) % BLOCK or any(padding):
            raise InspectionError("TRAILING_DATA")
    check_topology(members)
    return members


def inspect(archive, size, sha256, inventory):
    expected = load_inventory(inventory)
    raw = read_input(archive, MAX_ARCHIVE_BYTES, "ARCHIVE_INPUT_ERROR")
    if len(raw) != size:
        raise InspectionError("ARCHIVE_SIZE_MISMATCH")
    if hashlib.sha256(raw).hexdigest() != sha256:
        raise InspectionError("ARCHIVE_SHA256_MISMATCH")
    actual = read_tar(raw)
    if actual != expected:
        raise InspectionError("INVENTORY_MISMATCH")
    return len(actual)


class ArgumentParser(argparse.ArgumentParser):
    def error(self, _message):
        self.exit(2, "FAIL INVALID_ARGUMENTS\n")


def main(argv=None):
    parser = ArgumentParser(prog="inspect_sdk_archive.py", description=__doc__, allow_abbrev=False)
    parser.add_argument("--archive", required=True, help="original gzip-compressed USTAR archive")
    parser.add_argument("--expected-size", required=True, help="independently recorded archive size in bytes")
    parser.add_argument("--expected-sha256", required=True, help="independently recorded archive SHA-256")
    parser.add_argument("--inventory", required=True, help="independently recorded member inventory JSON")
    args = parser.parse_args(argv)
    if not re.fullmatch(r"[1-9][0-9]{0,8}", args.expected_size) or not SHA256.fullmatch(
        args.expected_sha256
    ):
        parser.error("invalid expected evidence")
    size = int(args.expected_size)
    if size > MAX_ARCHIVE_BYTES:
        parser.error("invalid expected size")
    try:
        count = inspect(args.archive, size, args.expected_sha256, args.inventory)
    except InspectionError as error:
        print("FAIL", error, file=sys.stderr)
        return 1
    print(f"PASS members={count}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
