# Installed SDK C++17 smoke test

This optional standalone project uses the public C umbrella header and links
to `AnoCryptoC::AnoCryptoC` from the installed shared SDK. It checks the exact
runtime version, initializes the module, verifies the existing SHA-256
`abc` known answer and output length, and checks orderly shutdown. Its
runtime output contains only pass or failure status.

## Run against a trusted SDK on Linux

Use a trusted shared installation of AnoCryptoC 0.1.0. CMake executes the
package config during configuration. The example uses the default
`lib/cmake/AnoCryptoC` config path. Set `AnoCryptoC_DIR` to the actual config
directory if the SDK was installed with a different library directory.

From the root of the source checkout, set `sdk_prefix` to the absolute path
of the installed SDK and configure a copy of this project outside the checkout.

```sh
sdk_prefix=/absolute/path/to/trusted/sdk
scratch=$(mktemp -d)
cp -R tests/installed_cpp_consumer "$scratch/probe"
cmake -S "$scratch/probe" -B "$scratch/build" -DCMAKE_BUILD_TYPE=Release \
  -DANO_CRYPTO_SDK_PREFIX:PATH="$sdk_prefix" \
  -DAnoCryptoC_DIR:PATH="$sdk_prefix/lib/cmake/AnoCryptoC"
cmake --build "$scratch/build" --config Release
```

Compare the loader's resolved library to the build's selected library before
running the smoke test. Use the same clean loader environment for both checks.

```sh
probe="$scratch/build/anocrypto_c_installed_cpp_consumer"
selected=$(realpath -e "$(cat "$scratch/build/sdk-library-Release.txt")")
env -i PATH="$PATH" LC_ALL=C ldd "$probe"
```

Resolve the path shown for `libanocrypto_c.so.0` with `realpath -e`. It must
match `selected` exactly. Record the artifact with `sha256sum "$selected"`,
then run `env -i PATH="$PATH" LC_ALL=C "$probe"`. A missing config, an
incompatible package version or a path outside the intended SDK prefix
fails configuration.
