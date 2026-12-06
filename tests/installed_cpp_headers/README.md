# Installed C++17 public header compile probe

This standalone project checks whether each of the 18 public headers in an
installed AnoCrypto-C shared SDK compiles independently as C++17. Each object
target starts with its own header and includes it twice. The targets obtain the
SDK include directory and compile definitions from `AnoCryptoC::AnoCryptoC`.

Use CMake 3.16 or newer and a C++17 compiler. Copy this directory outside the
Core checkout, choose an empty build directory, and clear environment-provided
compiler include overrides. Set the paths to the copied project, the build
directory, and the trusted installed shared SDK prefix before running these
commands. Use absolute paths for the SDK prefix and package config directory.

```sh
cmake -S "$probe_source" -B "$probe_build" \
  -DCMAKE_BUILD_TYPE=Release \
  -DANO_CRYPTO_SDK_PREFIX="$sdk_prefix" \
  -DAnoCryptoC_DIR="$sdk_prefix/lib/cmake/AnoCryptoC"
cmake --build "$probe_build" --config Release --verbose
```

Use the actual installed config directory if the SDK's library directory differs
from `lib`. The config must export exactly AnoCryptoC 0.1.0, and the headers must
be installed under `include/anocrypto`. Check the reported config and include
paths and the 18 object compilations in the build output. The probe requires
C++17 and disables compiler extensions. For another toolchain, use a fresh build
directory and select the matching C++ compiler or Visual Studio generator.

To check rejection of a missing header, copy the installation to a scratch
prefix, remove `include/anocrypto/ac_status.h` from the copy, and configure the
probe against that copy in a fresh build directory. Configuration should stop
with a missing installed public header diagnostic.

The probe is opt-in and compiles only object files. Its results cover header
compilation for the chosen package and compiler. Runtime loading, ABI
compatibility, and SDK qualification require separate evidence.
