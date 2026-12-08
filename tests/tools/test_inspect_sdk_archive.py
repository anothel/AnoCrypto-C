#!/usr/bin/env python3
"""Standalone controls using only synthetic USTAR SDK placeholders."""

from dataclasses import dataclass, replace
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch


TOOLS = Path(__file__).resolve().parents[2] / "tools"
sys.path.insert(0, str(TOOLS))
# Leave the source tree clean when running the standalone tests.
sys.dont_write_bytecode = True
import inspect_sdk_archive as inspector


@dataclass(frozen=True)
class Entry:
    name: str
    type: bytes = tarfile.REGTYPE
    mode: int = 0o644
    data: bytes = b""
    target: str = ""

    def inventory_record(self):
        record = {"mode": f"{self.mode:04o}", "size_bytes": len(self.data)}
        if self.type == tarfile.REGTYPE:
            record.update(type="file", sha256=hashlib.sha256(self.data).hexdigest())
        elif self.type == tarfile.SYMTYPE:
            record.update(type="symlink", target=self.target)
        else:
            record.update(type="directory")
        return record


HEADER = Entry("include/sdk.h", data=b"/* synthetic header */\n")
LIB = Entry("lib/libsdk.so.0.1.0", mode=0o755, data=b"synthetic bytes, no ELF")
CONFIG = Entry("lib/cmake/Sdk/SdkConfig.cmake", data=b"# synthetic package config\n")
LINK = Entry("lib/libsdk.so", tarfile.SYMTYPE, 0o777, target="libsdk.so.0")
SONAME = Entry("lib/libsdk.so.0", tarfile.SYMTYPE, 0o777, target="libsdk.so.0.1.0")
FIXTURE = (HEADER, LIB, CONFIG, LINK, SONAME)


def tar_bytes(entries, tar_format=tarfile.USTAR_FORMAT):
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w", format=tar_format) as archive:
        for entry in entries:
            record = tarfile.TarInfo(entry.name)
            record.type = entry.type
            record.mode = entry.mode
            record.size = len(entry.data)
            record.linkname = entry.target
            archive.addfile(record, io.BytesIO(entry.data))
    return buffer.getvalue()


def compressed(raw):
    buffer = io.BytesIO()
    with gzip.GzipFile(fileobj=buffer, mode="wb", filename="", mtime=0) as stream:
        stream.write(raw)
    return buffer.getvalue()


def inventory_bytes(entries):
    return json.dumps({
        "schema": "sdk-archive-inventory-v1",
        "members": {entry.name: entry.inventory_record() for entry in entries},
    }).encode()


class ArchiveInspectionTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.archive = self.root / "private-fixture.tar.gz"
        self.inventory = self.root / "private-inventory.json"
        self.inventory.write_bytes(inventory_bytes(FIXTURE))

    def run_inspector(self, data, *, size=None, digest=None, extra_args=()):
        self.archive.write_bytes(data)
        if size is None:
            size = len(data)
        if digest is None:
            digest = hashlib.sha256(data).hexdigest()
        return subprocess.run(
            [sys.executable, "-B", str(TOOLS / "inspect_sdk_archive.py"),
             "--archive", str(self.archive), "--inventory", str(self.inventory),
             "--expected-size", str(size), "--expected-sha256", digest, *extra_args],
            cwd=self.root, capture_output=True, text=True, timeout=5, check=False,
        )

    def assert_pass(self, result, count):
        self.assertEqual((result.returncode, result.stdout, result.stderr),
                         (0, f"PASS members={count}\n", ""))

    def assert_fail(self, result, code, status=1):
        self.assertEqual((result.returncode, result.stdout, result.stderr),
                         (status, "", f"FAIL {code}\n"))

    def reject_entries(self, entries, code="INVENTORY_MISMATCH"):
        self.assert_fail(self.run_inspector(compressed(tar_bytes(entries))), code)

    def test_reordered_archive_and_inventory_are_deterministic(self):
        first = compressed(tar_bytes(FIXTURE))
        reversed_entries = tuple(reversed(FIXTURE))
        second = compressed(tar_bytes(reversed_entries))
        self.assertNotEqual(hashlib.sha256(first).digest(), hashlib.sha256(second).digest())
        self.assert_pass(self.run_inspector(first), 5)
        self.assert_pass(self.run_inspector(second), 5)
        self.inventory.write_bytes(inventory_bytes(reversed_entries))
        self.assert_pass(self.run_inspector(first), 5)
        self.assert_pass(self.run_inspector(second), 5)

    def test_changed_file_bytes(self):
        self.reject_entries((replace(HEADER, data=HEADER.data.upper()), *FIXTURE[1:]))

    def test_missing_member(self):
        self.reject_entries(FIXTURE[1:])

    def test_extra_member(self):
        self.reject_entries((*FIXTURE, Entry("extra")))

    def test_duplicate_member(self):
        self.reject_entries((*FIXTURE, HEADER), "DUPLICATE_MEMBER")

    def test_changed_link_topology_with_same_final_file(self):
        self.reject_entries((*FIXTURE[:3], replace(LINK, target=SONAME.target), SONAME))

    def test_absolute_link(self):
        self.reject_entries((*FIXTURE[:3], replace(LINK, target="/private-target"), SONAME),
                            "UNSAFE_LINK")

    def test_parent_link(self):
        self.reject_entries((*FIXTURE[:3], replace(LINK, target="../private-target"), SONAME),
                            "UNSAFE_LINK")

    def test_dangling_link(self):
        self.reject_entries((*FIXTURE[:3], replace(LINK, target="absent"), SONAME),
                            "UNSAFE_LINK")

    def test_cyclic_link(self):
        self.reject_entries((*FIXTURE[:4], replace(SONAME, target="libsdk.so")), "UNSAFE_LINK")

    def test_hardlink(self):
        self.reject_entries((*FIXTURE[:3], replace(LINK, type=tarfile.LNKTYPE), SONAME),
                            "UNSUPPORTED_FORMAT")

    def test_changed_file_mode(self):
        self.reject_entries((replace(HEADER, mode=0o600), *FIXTURE[1:]))

    def test_changed_member_type(self):
        self.reject_entries((replace(HEADER, type=tarfile.DIRTYPE, data=b""), *FIXTURE[1:]))

    def test_changed_file_size(self):
        self.reject_entries((replace(HEADER, data=HEADER.data + b" "), *FIXTURE[1:]))

    def test_explicit_directory_inventory(self):
        directory = Entry("lib", tarfile.DIRTYPE, 0o755)
        self.reject_entries((*FIXTURE, directory))
        self.inventory.write_bytes(inventory_bytes((directory, *FIXTURE)))
        self.assert_pass(self.run_inspector(compressed(tar_bytes((*FIXTURE, directory)))), 6)
        self.reject_entries(FIXTURE)
        self.reject_entries((*FIXTURE, replace(directory, mode=0o700)))
        self.reject_entries((*FIXTURE, directory, replace(directory, name="lib/")),
                            "DUPLICATE_MEMBER")

    def test_path_aliases_and_unsafe_ancestors(self):
        for name in ("/include/sdk.h", "./include/sdk.h", "include//sdk.h", "include/../sdk.h",
                     "include/sdk.h/", "include\\sdk.h", "include:drive/sdk.h", "include"):
            with self.subTest(name=name):
                self.reject_entries((*FIXTURE, Entry(name)), "UNSAFE_PATH")
        self.reject_entries((*FIXTURE, replace(LINK, name="include", target="extra"),
                             Entry("extra")), "UNSAFE_PATH")

    def test_symlink_directory_target_rejected(self):
        self.reject_entries((*FIXTURE[:3], replace(LINK, target="cmake"), SONAME,
                             Entry("lib/cmake", tarfile.DIRTYPE, 0o755)), "UNSAFE_LINK")

    def test_large_file_and_ustar_prefix_round_trip(self):
        payload = hashlib.shake_128(b"synthetic archive streaming fixture").digest(200000)
        member = Entry("a" * 90 + "/" + "b" * 90, data=payload)
        entries = (*FIXTURE, member, Entry("empty"))
        self.inventory.write_bytes(inventory_bytes(entries))
        raw = tar_bytes(entries)
        self.assertGreater(len(compressed(raw)), inspector.CHUNK)
        self.assert_pass(self.run_inspector(compressed(raw)), 7)

    def test_archive_size_and_sha256_mismatch(self):
        data = compressed(tar_bytes(FIXTURE))
        self.assert_fail(self.run_inspector(data, size=len(data) + 1), "ARCHIVE_SIZE_MISMATCH")
        self.assert_fail(self.run_inspector(data, digest="0" * 64), "ARCHIVE_SHA256_MISMATCH")

    def test_input_and_argument_failures_keep_paths_private(self):
        data = compressed(tar_bytes(FIXTURE))
        self.assert_fail(self.run_inspector(data, extra_args=("--private-secret-path",)),
                         "INVALID_ARGUMENTS", 2)
        self.assert_fail(self.run_inspector(data, size="0"), "INVALID_ARGUMENTS", 2)
        self.assert_fail(self.run_inspector(data, digest="private-secret-value"),
                         "INVALID_ARGUMENTS", 2)
        self.inventory.unlink()
        self.assert_fail(self.run_inspector(data), "INVENTORY_INPUT_ERROR")

    def test_nonregular_input_fails_without_a_fifo_writer(self):
        if not hasattr(os, "mkfifo"):
            self.skipTest("filesystem lacks POSIX FIFO support")
        os.mkfifo(self.root / "private-fifo")
        self.assert_fail(self.run_inspector(compressed(tar_bytes(FIXTURE)),
                         extra_args=("--archive", str(self.root / "private-fifo"))),
                         "ARCHIVE_INPUT_ERROR")

    def test_invalid_inventory_schema_and_values(self):
        data = compressed(tar_bytes(FIXTURE))
        valid = inventory_bytes(FIXTURE)
        examples = (
            b"{", b"\xff", b"[]", b'{"schema":"sdk-archive-inventory-v1","members":{}}',
            valid.replace(b"sdk-archive-inventory-v1", b"sdk-archive-inventory-v2"),
            valid.replace(b'"0644"', b"644"), valid.replace(b'"0644"', b'"644"'),
            valid.replace(b'"size_bytes": 0', b'"size_bytes": true'),
            valid.replace(b'"size_bytes": 0', b'"size_bytes": 1.0'),
            valid.replace(b'"size_bytes": 0', b'"size_bytes": NaN'),
            valid.replace(b'"type": "symlink"', b'"type": "symlink", "extra": 0'),
        )
        for index, example in enumerate(examples):
            with self.subTest(index=index):
                self.inventory.write_bytes(example)
                self.assert_fail(self.run_inspector(data), "INVALID_INVENTORY")

    def test_duplicate_inventory_keys_at_every_level(self):
        data = compressed(tar_bytes(FIXTURE))
        valid = inventory_bytes(FIXTURE)
        examples = (
            valid.replace(b'"schema":', b'"schema": "duplicate", "schema":', 1),
            valid.replace(b'"members": {', b'"members": {"include\\u002fsdk.h": {}, ', 1),
            valid.replace(b'"mode":', b'"mode": "0000", "mode":', 1),
        )
        for index, example in enumerate(examples):
            with self.subTest(index=index):
                self.inventory.write_bytes(example)
                self.assert_fail(self.run_inspector(data), "DUPLICATE_INVENTORY_KEY")

    def test_archive_and_inventory_resource_limits(self):
        archive = compressed(tar_bytes(FIXTURE))
        self.archive.write_bytes(archive)
        args = (self.archive, len(archive), hashlib.sha256(archive).hexdigest(), self.inventory)
        for name, limit in (("MAX_ARCHIVE_BYTES", len(archive) - 1),
                            ("MAX_INVENTORY_BYTES", self.inventory.stat().st_size - 1),
                            ("MAX_JSON_DEPTH", 2), ("MAX_MEMBERS", 4),
                            ("MAX_MEMBER_BYTES", len(CONFIG.data) - 1),
                            ("MAX_TAR_BYTES", len(tar_bytes(FIXTURE)) - 1)):
            with self.subTest(limit=name), patch.object(inspector, name, limit):
                with self.assertRaisesRegex(inspector.InspectionError, "^LIMIT_EXCEEDED$"):
                    inspector.inspect(*args)
        for name, limit in (("MAX_MEMBERS", 4), ("MAX_MEMBER_BYTES", len(CONFIG.data) - 1)):
            with self.subTest(archive_limit=name), patch.object(inspector, name, limit):
                with self.assertRaisesRegex(inspector.InspectionError, "^LIMIT_EXCEEDED$"):
                    inspector.read_tar(archive)
        for name, limit in (("MAX_PATH_BYTES", 5), ("MAX_PATH_DEPTH", 1)):
            with self.subTest(limit=name), patch.object(inspector, name, limit):
                with self.assertRaisesRegex(inspector.InspectionError, "^UNSAFE_PATH$"):
                    inspector.inspect(*args)
        self.inventory.write_bytes(b"[" * 1500 + b"]" * 1500)
        self.assert_fail(self.run_inspector(archive), "LIMIT_EXCEEDED")

    def test_malformed_gzip_and_single_member_boundary(self):
        data = compressed(tar_bytes(FIXTURE))
        damaged_crc = data[:-8] + bytes([data[-8] ^ 1]) + data[-7:]
        examples = ((b"not gzip data", "INVALID_GZIP"), (data[:-1], "INVALID_GZIP"),
                    (damaged_crc, "INVALID_GZIP"), (data + b"\0", "TRAILING_DATA"),
                    (data + compressed(b""), "TRAILING_DATA"))
        for index, (example, code) in enumerate(examples):
            with self.subTest(index=index):
                self.assert_fail(self.run_inspector(example), code)

    def test_invalid_tar_header_payload_terminator_and_padding(self):
        raw = tar_bytes(FIXTURE)
        end = sum(tarfile.BLOCKSIZE + ((len(entry.data) + 511) // 512) * 512 for entry in FIXTURE)
        bad_checksum = raw[:148] + b"000000\0 " + raw[156:]
        dirty_payload_pad = raw[:1023] + b"!" + raw[1024:]
        examples = ((bad_checksum, "INVALID_TAR_HEADER"), (raw[:513], "TRUNCATED_TAR"),
                    (raw[:end + 512], "TRUNCATED_TAR"),
                    (raw[:end + 512] + raw[:512], "INVALID_TAR_END"),
                    (dirty_payload_pad, "INVALID_TAR_PADDING"),
                    (raw + b"\0", "TRAILING_DATA"), (raw + b"!" * 512, "TRAILING_DATA"))
        for index, (example, code) in enumerate(examples):
            with self.subTest(index=index):
                self.assert_fail(self.run_inspector(compressed(example)), code)
        self.assert_pass(self.run_inspector(compressed(raw[:end + 1024])), 5)

    def test_unsupported_extension_metadata(self):
        data = compressed(tar_bytes(FIXTURE))
        self.assert_fail(self.run_inspector(data[:3] + b"\x08" + data[4:]), "UNSUPPORTED_FORMAT")
        self.assert_fail(self.run_inspector(compressed(tar_bytes(FIXTURE, tarfile.GNU_FORMAT))),
                         "UNSUPPORTED_FORMAT")
        for type_flag in (tarfile.XHDTYPE, tarfile.XGLTYPE, tarfile.GNUTYPE_LONGNAME,
                          tarfile.GNUTYPE_SPARSE, tarfile.FIFOTYPE, tarfile.CHRTYPE):
            with self.subTest(type=type_flag):
                self.reject_entries((*FIXTURE, Entry("synthetic-extension", type_flag)),
                                    "UNSUPPORTED_FORMAT")

    def test_reads_only_original_inputs_without_extracting(self):
        original = compressed(tar_bytes(FIXTURE))
        sentinel = self.root / LIB.name
        sentinel.parent.mkdir()
        sentinel.write_bytes(b"keep this pre-existing file intact")
        self.archive.write_bytes(original)
        self.archive.chmod(0o400)
        self.inventory.chmod(0o400)
        before = {entry.relative_to(self.root): (entry.stat().st_mode, entry.read_bytes())
                  for entry in self.root.rglob("*") if entry.is_file()}
        pre_paths = sorted(entry.relative_to(self.root) for entry in self.root.rglob("*"))
        result = subprocess.run(
            [sys.executable, "-B", str(TOOLS / "inspect_sdk_archive.py"),
             "--archive", str(self.archive), "--inventory", str(self.inventory),
             "--expected-size", str(len(original)), "--expected-sha256",
             hashlib.sha256(original).hexdigest()],
            cwd=self.root, capture_output=True, text=True, timeout=5, check=False,
        )
        self.assert_pass(result, 5)
        self.assertEqual(pre_paths, sorted(entry.relative_to(self.root) for entry in self.root.rglob("*")))
        self.assertEqual(before, {entry.relative_to(self.root): (entry.stat().st_mode, entry.read_bytes())
                                  for entry in self.root.rglob("*") if entry.is_file()})


if __name__ == "__main__":
    unittest.main()
