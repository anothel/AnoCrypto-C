#include <anocrypto/anocrypto.h>

#include <array>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <cstring>

int main()
{
    constexpr char expected_version[] = "0.1.0-p3-10-restricted-sha1-ocsp-certid";
    const char* version = nullptr;
    if (ano_crypto_version_string(&version) != ANO_CRYPTO_OK ||
        version == nullptr || std::strcmp(version, expected_version) != 0) {
        std::fputs("FAIL installed C++ consumer version check\n", stderr);
        return 1;
    }
    if (ano_crypto_module_init(nullptr) != ANO_CRYPTO_OK) {
        std::fputs("FAIL installed C++ consumer initialization\n", stderr);
        return 2;
    }

    constexpr std::array<std::uint8_t, 3> message = {'a', 'b', 'c'};
    constexpr std::array<std::uint8_t, 32> expected_digest = {
        0xbau, 0x78u, 0x16u, 0xbfu, 0x8fu, 0x01u, 0xcfu, 0xeau,
        0x41u, 0x41u, 0x40u, 0xdeu, 0x5du, 0xaeu, 0x22u, 0x23u,
        0xb0u, 0x03u, 0x61u, 0xa3u, 0x96u, 0x17u, 0x7au, 0x9cu,
        0xb4u, 0x10u, 0xffu, 0x61u, 0xf2u, 0x00u, 0x15u, 0xadu
    };
    std::array<std::uint8_t, expected_digest.size()> digest{};
    std::size_t written = 0;
    int result = 0;
    if (ano_crypto_hash_digest(ANO_CRYPTO_HASH_ALG_SHA256,
                               message.data(), message.size(),
                               digest.data(), digest.size(), &written) != ANO_CRYPTO_OK) {
        std::fputs("FAIL installed C++ consumer SHA-256 call\n", stderr);
        result = 3;
    } else if (written != expected_digest.size() || digest != expected_digest) {
        std::fputs("FAIL installed C++ consumer SHA-256 known answer\n", stderr);
        result = 4;
    }

    if (ano_crypto_module_shutdown() != ANO_CRYPTO_OK) {
        std::fputs("FAIL installed C++ consumer shutdown\n", stderr);
        return 5;
    }
    if (result == 0) {
        std::puts("PASS installed C++ consumer");
    }
    return result;
}
