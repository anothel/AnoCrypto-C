# Differential tests

Status: P1-23 engineering correctness checks.

These tests compare selected public AnoCrypto-C services with a test-only
OpenSSL 3.x `libcrypto` provider.

## Boundary

- In this lane, only the differential test executables link to OpenSSL.
- `anocrypto_c`, installed SDKs, and customer PoC packages do not link to or
  install OpenSSL through this test lane.
- The [top-level CMake configuration](../../CMakeLists.txt) registers these
  tests when `ANO_CRYPTO_BUILD_TESTS=ON`,
  `ANO_CRYPTO_ENABLE_OPENSSL_DIFFERENTIAL_TESTS=ON`, and OpenSSL 3.x Crypto
  is found as `OpenSSL::Crypto`.
- The dedicated CI lane also sets
  `ANO_CRYPTO_REQUIRE_OPENSSL_DIFFERENTIAL_PROVIDER=ON`. The require option
  fails configuration if either of the other two options is off or if the
  provider is unavailable. With the require option off, an unavailable
  provider leaves these tests unregistered.

## Select a test

Use a fresh developer build directory. From the repository root:

```sh
cmake -S . -B build-differential -DCMAKE_BUILD_TYPE=Release \
  -DANO_CRYPTO_BUILD_TESTS=ON \
  -DANO_CRYPTO_ENABLE_OPENSSL_DIFFERENTIAL_TESTS=ON \
  -DANO_CRYPTO_REQUIRE_OPENSSL_DIFFERENTIAL_PROVIDER=ON
cmake --build build-differential --config Release
cd build-differential
ctest -C Release -N -R '_openssl_differential_tests$'
ctest -C Release --output-on-failure -R '^ano_crypto_sha2_hmac_openssl_differential_tests$'
```

The listing should show all ten tests below. Check that the exact name you
select is present and that CTest reports one test run and passed (`1/1`).
Disabling the differential option leaves these names absent. A missing
provider or an empty CTest selection supplies no passing test result.

| Source | CTest name |
| --- | --- |
| [`sha2_hmac_openssl_differential_tests.c`](sha2_hmac_openssl_differential_tests.c) | `ano_crypto_sha2_hmac_openssl_differential_tests` |
| [`rsa_openssl_differential_tests.c`](rsa_openssl_differential_tests.c) | `ano_crypto_rsa_openssl_differential_tests` |
| [`ecdsa_p256_openssl_differential_tests.c`](ecdsa_p256_openssl_differential_tests.c) | `ano_crypto_ecdsa_p256_openssl_differential_tests` |
| [`restricted_sha1_ocsp_certid_openssl_differential_tests.c`](restricted_sha1_ocsp_certid_openssl_differential_tests.c) | `ano_crypto_restricted_sha1_ocsp_certid_openssl_differential_tests` |
| [`hkdf_sha256_openssl_differential_tests.c`](hkdf_sha256_openssl_differential_tests.c) | `ano_crypto_hkdf_sha256_openssl_differential_tests` |
| [`scrypt_openssl_differential_tests.c`](scrypt_openssl_differential_tests.c) | `ano_crypto_scrypt_openssl_differential_tests` |
| [`aes256_gcm_openssl_differential_tests.c`](aes256_gcm_openssl_differential_tests.c) | `ano_crypto_aes256_gcm_openssl_differential_tests` |
| [`aes256_gcm_streaming_openssl_differential_tests.c`](aes256_gcm_streaming_openssl_differential_tests.c) | `ano_crypto_aes256_gcm_streaming_openssl_differential_tests` |
| [`aes_cbc_openssl_differential_tests.c`](aes_cbc_openssl_differential_tests.c) | `ano_crypto_aes_cbc_openssl_differential_tests` |
| [`aes_cmac_openssl_differential_tests.c`](aes_cmac_openssl_differential_tests.c) | `ano_crypto_aes_cmac_openssl_differential_tests` |

## SHA-2/HMAC corpus

The test creates deterministic, local, non-secret messages and HMAC keys at
runtime. Lengths cover empty input, SHA-256 and SHA-512-family padding edges,
block edges, multi-block inputs, long HMAC keys, unaligned input addresses, and
a one-megabyte hash input. AnoCrypto-C one-shot and streaming outputs are
compared in memory with OpenSSL results.

No digest, MAC, key, entropy, seed, DRBG state, or generated random value is
printed or written to evidence. A passing run reports only provider identity,
provider version, comparison count, and status. A failure reports algorithm,
path, and input lengths without output bytes.

This is engineering differential evidence only. It is separate from startup
self-tests and public KAT provenance and is not official validation evidence.
