# Streaming SHA-256 with the installed SDK

This standalone C99 sample checks the existing SHA-256 known answer for a
synthetic file of exactly 1,000,000 ASCII `a` bytes. It streams the file in
chunks of at most 4096 bytes. The process checks the exact length, verifies
the digest, clears its buffers and caller-owned context, and checks module
shutdown before reporting success.

Copy `CMakeLists.txt` and `main.c` to an empty directory outside the
AnoCrypto-C checkout. From that directory, configure with CMake 3.16 or newer
and the absolute directory containing the installed shared SDK's
`AnoCryptoCConfig.cmake` for package version `0.1.0`. Use a fresh build
directory when changing SDKs.

```sh
cmake -S . -B build "-DAnoCryptoC_DIR=/path/to/sdk/lib/cmake/AnoCryptoC" -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release
python3 -c "from pathlib import Path; Path('million-a.bin').write_bytes(b'\x61' * 1000000)"
./build/anocrypto_c_streaming_hash_consumer million-a.bin
```

The example prints `PASS SHA-256 streaming fixture` and exits zero on success.
Missing, unreadable, short, extra, or altered input exits nonzero and prints
a status message without file contents or digest bytes.

On Windows with a multi-config generator, prepend the installed SDK's
`bin` directory to `PATH` for the run and invoke
`build\Release\anocrypto_c_streaming_hash_consumer.exe`. Use the Python 3
launcher available on your system to create the same fixture.

Confirm the config path reported by CMake against the intended installation.
On Linux, run `ldd build/anocrypto_c_streaming_hash_consumer` and canonicalize
the resolved `libanocrypto_c.so` path with `realpath`. Check it resolves
inside that installation and compare the file's SHA-256 with the expected
artifact hash when available.

[SDK integration guide](../../docs/integration/SDK_INTEGRATION_GUIDE.md) ·
[Caller-owned context lifecycle](../../docs/design/C99_CALLER_OWNED_CONTEXT_LIFECYCLE.md) ·
[Extended SHA-256 KAT](../../tests/kat/sha256_hmac_extended_kat_tests.c)
