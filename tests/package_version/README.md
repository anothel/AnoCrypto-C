# Installed SDK package-version tests

The [exact-version probe](exact/) requests CMake package version `0.1.0`
and checks the loaded library's runtime version string. The
[relocation smoke script](run_relocated_sdk_smoke.sh) is an optional local
Linux developer check using a trusted checkout and build tools. It requires
Bash, CMake, GCC, GNU Make, GNU coreutils, and `ldd`.

From the repository root:

```sh
bash tests/package_version/run_relocated_sdk_smoke.sh
bash tests/package_version/run_relocated_sdk_smoke.sh --missing-config
bash tests/package_version/run_relocated_sdk_smoke.sh --libdir=lib64
bash tests/package_version/run_relocated_sdk_smoke.sh --libdir=lib64 --missing-config
```

The default library directory is `lib`. Pass `--libdir=lib64` to exercise
the `lib64` layout. Both options can appear in either order and at most once.
Other arguments are rejected before the script creates scratch space.

Each command builds and installs a fresh shared Release SDK in a new
scratch directory under `TMPDIR` (or `/tmp`). It moves the install to a
sibling path with spaces and checks that the old path is absent and the
library digest is unchanged. The positive cases configure and build the
exact-version probe with the package config from the selected library
directory. The probe runs after the cached config path and Linux loader
resolution match the moved installation. Success returns zero.

With `--missing-config`, the script directs package discovery to a missing
config in an empty scratch root. Expect a CMake package-not-found diagnostic
and a nonzero exit from the probe configure step. The script stops before
building or running that probe. Other failure or timeout diagnostics
require investigation.

Each invocation prints and retains its own scratch directory for inspection.
This smoke covers the two tested Linux layouts under the existing
exact-version contract. It does not establish general SDK relocatability
or qualify the selected Q9 artifact.
