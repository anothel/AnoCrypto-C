# Installed public header compile probe

Use this standalone CMake project to check all 18 public headers in an installed
AnoCrypto-C shared SDK. Each header is the first include in its own C translation
unit and is included twice. The object targets consume the include path and
compile definitions exported by `AnoCryptoC::AnoCryptoC`.

Use CMake 3.16 or newer and a native C compiler. Copy this directory outside the
Core checkout and clear any environment-provided compiler include overrides.
Supply the absolute paths to a trusted installed SDK prefix and
its package config directory. The SDK must contain its public headers under
`include/anocrypto` and export the exact `AnoCryptoC` package version `0.1.0`.

```sh
cmake -S "$probe_source" -B "$probe_build" \
  -DCMAKE_BUILD_TYPE=Release \
  -DANO_CRYPTO_SDK_PREFIX="$sdk_prefix" \
  -DAnoCryptoC_DIR="$sdk_prefix/lib/cmake/AnoCryptoC"
cmake --build "$probe_build" --config Release --verbose
```

Replace `lib/cmake/AnoCryptoC` with the SDK's actual package config location
when its library directory differs. Use separate empty build directories for
each toolchain. Add `-DCMAKE_C_COMPILER=gcc` or `-DCMAKE_C_COMPILER=clang` when
using a single-config generator with GCC or Clang. For MSVC, use the matching
Visual Studio C toolchain with a Release configuration. CMake requires C99 and
disables compiler extensions where supported. MSVC does not offer a dedicated
C99 language mode, so record the actual compiler and mode when reporting
results.

Check that configure reports the expected package config and public include
root and that the build compiles 18 objects. For a negative check, copy the
SDK to a scratch prefix, remove one header from that copy, and configure with
the copy's paths and an empty build directory. The probe should report the
missing installed header.

This optional probe compiles C objects without linking or running an
executable. Use it as engineering evidence for the specific installed SDK
and compiler configuration tested.
