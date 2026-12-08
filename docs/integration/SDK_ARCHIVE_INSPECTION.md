# Offline SDK archive inspection

`tools/inspect_sdk_archive.py` is an optional local diagnostic for comparing a gzip-compressed USTAR archive with independently recorded evidence. Supply the original archive, its exact compressed byte count and SHA-256, and the expected member inventory. Obtain all three expected values from approved evidence held separately from the archive under inspection. Generating the expected values from that same archive would only test whether it agrees with itself.

From the repository root, with Python 3.8 or newer and no additional packages, run the following against locally available inputs. `EXPECTED_SIZE` and `EXPECTED_SHA256` are the independently recorded values.

```sh
python3 tools/inspect_sdk_archive.py \
  --archive path/to/sdk.tar.gz \
  --expected-size "$EXPECTED_SIZE" \
  --expected-sha256 "$EXPECTED_SHA256" \
  --inventory path/to/expected-inventory.json
```

`PASS members=N` on standard output and exit status `0` mean the raw archive identity and the member inventory matched. A rejected input or mismatch returns status `1`. Invalid command-line arguments return status `2`. Failures print `FAIL` and a fixed reason code to standard error. Reports omit filesystem paths, member names, and contents. Inputs are opened for reading as regular files, and the inspection runs in memory with no extraction or network access.

## Expected inventory

Use a UTF-8 JSON object with the schema identifier `sdk-archive-inventory-v1` and a `members` object keyed by exact archive-relative paths. Example with an empty synthetic file and a link to it:

```json
{
  "schema": "sdk-archive-inventory-v1",
  "members": {
    "lib": {"type": "directory", "mode": "0755", "size_bytes": 0},
    "lib/libfixture.so.0": {
      "type": "file",
      "mode": "0644",
      "size_bytes": 0,
      "sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    },
    "lib/libfixture.so": {
      "type": "symlink",
      "mode": "0777",
      "size_bytes": 0,
      "target": "libfixture.so.0"
    }
  }
}
```

Only the keys shown for each entry type are permitted. Modes are exactly four octal digits. Sizes are nonnegative JSON integers and SHA-256 strings are exactly 64 lowercase hexadecimal characters. For regular files, the digest covers the raw member bytes, excluding tar padding. For symlinks, `target` is the exact stored link name. JSON keys must be unique, and member and JSON key order may vary. A differently ordered archive still needs its own independently recorded raw archive identity.

List every explicit archive directory. A directory header's optional single terminal `/` is omitted from the inventory path. An implicit parent directory requires no entry. If a parent has an explicit entry, it must be a directory. Paths are case-sensitive and consist of `/`-separated components using ASCII letters, digits, `.`, `_`, `+`, and `-`. Empty components, `.` and `..` are invalid, as are leading slashes, backslashes and duplicate canonical names. A symlink target is one basename in the same directory. A chain must resolve to a regular file in the inventory without visiting a link twice.

## Supported format and bounds

The inspector supports a single gzip stream with a basic header and a valid checksum and size trailer. The header cannot carry optional fields or flags. The inflated stream must contain POSIX USTAR headers with valid checksums, octal numeric fields, and regular files, directories, or symlinks. PAX and GNU extension records, hardlinks, special files, nonzero device numbers and nonstandard numeric encodings are rejected. Owner/group, IDs and modification time use the basic USTAR fields. Their exact stored bytes are covered by the raw archive SHA-256. The inventory compares member paths, types, modes, sizes, file hashes and link targets.

Member payloads require zero padding up to a 512-byte boundary. The archive requires two all-zero terminator blocks. Further whole zero blocks are allowed as USTAR record padding. Nonzero bytes or a partial block after the terminator, trailing bytes after the gzip trailer, concatenated gzip streams, and malformed or truncated records are rejected.

| Input | Maximum |
| --- | ---: |
| Compressed archive | 32 MiB |
| Inflated tar, including headers and padding | 128 MiB |
| Regular file payload | 32 MiB |
| Members, including explicit directories and links | 4,096 |
| Member path | 255 ASCII bytes and 32 components |
| Symlink target | 100 ASCII bytes |
| Inventory JSON | 1 MiB and 3 levels of object nesting |

Run the standalone synthetic controls with `python3 -B tests/tools/test_inspect_sdk_archive.py -v`. Actual SDK archive inspection is `NOT_RUN` until an approved artifact and its independent expected evidence are available. If the approved recipe produces a format outside these limits, record the incompatibility and retain the original artifact. A successful comparison establishes agreement with the supplied evidence. Publisher trust, SDK qualification, signing and release authorization require their separate approved evidence and decisions. See the [SDK integration guide](SDK_INTEGRATION_GUIDE.md) for installed consumer usage and the [release authorization gate](../release/RELEASE_PROVENANCE_AND_SIGNING_POLICY.md#external-release-gate) for publication requirements.
