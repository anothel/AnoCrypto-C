#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include <anocrypto/ac_csp.h>
#include <anocrypto/ac_hash.h>
#include <anocrypto/ac_module.h>

static int status_ok(const char *operation, ano_crypto_status_t status)
{
    if (status == ANO_CRYPTO_OK) {
        return 1;
    }
    fprintf(stderr, "%s failed (status %d)\n", operation, (int)status);
    return 0;
}

static int verify_fixture(FILE *fixture, void *context)
{
    /* The existing SHA-256 extended KAT for one million ASCII 'a' bytes. */
    static const uint8_t expected_digest[ANO_CRYPTO_HASH_SHA256_DIGEST_SIZE] = {
        0xcd, 0xc7, 0x6e, 0x5c, 0x99, 0x14, 0xfb, 0x92,
        0x81, 0xa1, 0xc7, 0xe2, 0x84, 0xd7, 0x3e, 0x67,
        0xf1, 0x80, 0x9a, 0x48, 0xa4, 0x97, 0x20, 0x0e,
        0x04, 0x6d, 0x39, 0xcc, 0xc7, 0x11, 0x2c, 0xd0
    };
    uint8_t input[4096];
    uint8_t digest[ANO_CRYPTO_HASH_SHA256_DIGEST_SIZE];
    size_t remaining = 1000000u;
    size_t written = 0u;
    int result = EXIT_FAILURE;

    while (remaining != 0u) {
        const size_t requested = remaining < sizeof(input) ? remaining : sizeof(input);
        if (fread(input, 1u, requested, fixture) != requested) {
            if (ferror(fixture)) {
                fputs("Fixture read failed\n", stderr);
            } else if (feof(fixture)) {
                fputs("Fixture is too short\n", stderr);
            } else {
                fputs("Fixture returned an incomplete read\n", stderr);
            }
            goto cleanup;
        }
        if (!status_ok("SHA-256 update", ano_crypto_hash_update(context, input, requested))) {
            goto cleanup;
        }
        remaining -= requested;
    }

    if (fgetc(fixture) != EOF) {
        fputs("Fixture is too long\n", stderr);
        goto cleanup;
    }
    if (ferror(fixture) || !feof(fixture)) {
        fputs("Fixture read failed\n", stderr);
        goto cleanup;
    }

    if (!status_ok("SHA-256 final",
                   ano_crypto_hash_final(context, digest, sizeof(digest), &written))) {
        goto cleanup;
    }
    if (written != sizeof(expected_digest)) {
        fputs("SHA-256 returned an unexpected digest length\n", stderr);
        goto cleanup;
    }
    if (memcmp(digest, expected_digest, sizeof(expected_digest)) != 0) {
        fputs("SHA-256 known-answer check failed\n", stderr);
        goto cleanup;
    }
    result = EXIT_SUCCESS;

cleanup:
    if (!status_ok("Fixture buffer cleanup", ano_crypto_csp_zeroize(input, sizeof(input)))) {
        result = EXIT_FAILURE;
    }
    if (!status_ok("Digest buffer cleanup", ano_crypto_csp_zeroize(digest, sizeof(digest)))) {
        result = EXIT_FAILURE;
    }
    return result;
}

int main(int argc, char **argv)
{
    FILE *fixture;
    void *context = NULL;
    size_t context_size = 0u;
    int module_initialized = 0;
    int result = EXIT_FAILURE;

    if (argc != 2) {
        fputs("Supply the path to the synthetic million-a fixture\n", stderr);
        return EXIT_FAILURE;
    }
    fixture = fopen(argv[1], "rb");
    if (fixture == NULL) {
        fputs("Fixture open failed\n", stderr);
        return EXIT_FAILURE;
    }

    if (!status_ok("Module initialization", ano_crypto_module_init(NULL))) {
        goto cleanup;
    }
    module_initialized = 1;
    if (!status_ok("SHA-256 context size",
                   ano_crypto_hash_context_size(ANO_CRYPTO_HASH_ALG_SHA256, &context_size))) {
        goto cleanup;
    }
    if (context_size == 0u) {
        fputs("SHA-256 returned an invalid context size\n", stderr);
        goto cleanup;
    }
    context = malloc(context_size);
    if (context == NULL) {
        fputs("SHA-256 context allocation failed\n", stderr);
        goto cleanup;
    }
    if (!status_ok("SHA-256 initialization",
                   ano_crypto_hash_init(context, context_size, ANO_CRYPTO_HASH_ALG_SHA256))) {
        goto cleanup;
    }
    result = verify_fixture(fixture, context);

cleanup:
    if (fclose(fixture) != 0) {
        fputs("Fixture close failed\n", stderr);
        result = EXIT_FAILURE;
    }
    if (context != NULL) {
        if (!status_ok("SHA-256 context cleanup", ano_crypto_csp_zeroize(context, context_size))) {
            result = EXIT_FAILURE;
        }
        free(context);
    }
    if (module_initialized && !status_ok("Module shutdown", ano_crypto_module_shutdown())) {
        result = EXIT_FAILURE;
    }
    if (result == EXIT_SUCCESS) {
        puts("PASS SHA-256 streaming fixture");
    }
    return result;
}
