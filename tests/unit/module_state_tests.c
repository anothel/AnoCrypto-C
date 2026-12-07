#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include <anocrypto/anocrypto.h>
#include "ac_internal.h"

#define ASSERT_STATUS(expr, expected) do { \
    ano_crypto_status_t _st = (expr); \
    if (_st != (expected)) { \
        fprintf(stderr, "ASSERT_STATUS failed at %s:%d: got %s, expected %s\n", \
                __FILE__, __LINE__, \
                ano_crypto_status_name(_st), \
                ano_crypto_status_name((expected))); \
        return 1; \
    } \
} while (0)

#define ASSERT_TRUE(expr) do { \
    if (!(expr)) { \
        fprintf(stderr, "ASSERT_TRUE failed at %s:%d: %s\n", __FILE__, __LINE__, #expr); \
        return 1; \
    } \
} while (0)

static int test_status_helpers(void)
{
    static const struct {
        ano_crypto_status_t status;
        const char *name;
        int is_ok;
    } cases[] = {
        {ANO_CRYPTO_OK, "ANO_CRYPTO_OK", 1},
        {ANO_CRYPTO_ERR_INVALID_ARGUMENT, "ANO_CRYPTO_ERR_INVALID_ARGUMENT", 0},
        {ANO_CRYPTO_ERR_BUFFER_TOO_SMALL, "ANO_CRYPTO_ERR_BUFFER_TOO_SMALL", 0},
        {ANO_CRYPTO_ERR_UNSUPPORTED_ALGORITHM, "ANO_CRYPTO_ERR_UNSUPPORTED_ALGORITHM", 0},
        {ANO_CRYPTO_ERR_UNSUPPORTED_PARAMETER, "ANO_CRYPTO_ERR_UNSUPPORTED_PARAMETER", 0},
        {ANO_CRYPTO_ERR_NOT_INITIALIZED, "ANO_CRYPTO_ERR_NOT_INITIALIZED", 0},
        {ANO_CRYPTO_ERR_SELF_TEST_FAILED, "ANO_CRYPTO_ERR_SELF_TEST_FAILED", 0},
        {ANO_CRYPTO_ERR_FATAL_STATE, "ANO_CRYPTO_ERR_FATAL_STATE", 0},
        {ANO_CRYPTO_ERR_NOT_APPROVED_IN_MODE, "ANO_CRYPTO_ERR_NOT_APPROVED_IN_MODE", 0},
        {ANO_CRYPTO_ERR_NOT_IMPLEMENTED, "ANO_CRYPTO_ERR_NOT_IMPLEMENTED", 0},
        {ANO_CRYPTO_ERR_ENTROPY_SOURCE_FAILED, "ANO_CRYPTO_ERR_ENTROPY_SOURCE_FAILED", 0},
        {ANO_CRYPTO_ERR_DRBG_RESEED_REQUIRED, "ANO_CRYPTO_ERR_DRBG_RESEED_REQUIRED", 0},
        {ANO_CRYPTO_ERR_AUTHENTICATION_FAILED, "ANO_CRYPTO_ERR_AUTHENTICATION_FAILED", 0},
        {ANO_CRYPTO_ERR_INTEGRITY_CHECK_FAILED, "ANO_CRYPTO_ERR_INTEGRITY_CHECK_FAILED", 0},
        {ANO_CRYPTO_ERR_RESOURCE_EXHAUSTED, "ANO_CRYPTO_ERR_RESOURCE_EXHAUSTED", 0},
        {ANO_CRYPTO_ERR_INTERNAL_ERROR, "ANO_CRYPTO_ERR_INTERNAL_ERROR", 0},
        /* Snapshot the current fallback for a value absent from the enum. */
        {(ano_crypto_status_t)15, "ANO_CRYPTO_ERR_UNKNOWN_STATUS", 0}
    };
    size_t i;

    for (i = 0u; i < sizeof cases / sizeof cases[0]; ++i) {
        const char *name = ano_crypto_status_name(cases[i].status);
        int is_ok = ano_crypto_status_is_ok(cases[i].status);
        int is_error = ano_crypto_status_is_error(cases[i].status);

        if (name == NULL || strcmp(name, cases[i].name) != 0 ||
            is_ok != cases[i].is_ok || is_error != 1 - cases[i].is_ok) {
            fprintf(stderr, "Status helper mismatch for %s: got %s (ok=%d, error=%d)\n",
                    cases[i].name, name != NULL ? name : "(null)", is_ok, is_error);
            return 1;
        }
    }
    return 0;
}

static int test_initial_state_blocks_services(void)
{
    ano_crypto_module_state_t state;

    ASSERT_STATUS(ano_crypto_module_get_state(&state), ANO_CRYPTO_OK);
    ASSERT_TRUE(state == ANO_CRYPTO_MODULE_STATE_UNINITIALIZED);
    ASSERT_STATUS(ano_crypto_module_require_operational(), ANO_CRYPTO_ERR_NOT_INITIALIZED);
    return 0;
}

static int test_init_selftest_to_operational(void)
{
    ano_crypto_module_state_t state;
    ano_crypto_status_t last_selftest;
    uint32_t last_flags;

    ASSERT_STATUS(ano_crypto_module_init(0), ANO_CRYPTO_OK);
    ASSERT_STATUS(ano_crypto_module_get_state(&state), ANO_CRYPTO_OK);
    ASSERT_TRUE(state == ANO_CRYPTO_MODULE_STATE_OPERATIONAL);
    ASSERT_STATUS(ano_crypto_module_require_operational(), ANO_CRYPTO_OK);

    ASSERT_STATUS(ano_crypto_selftest_get_last_status(&last_selftest), ANO_CRYPTO_OK);
    ASSERT_TRUE(last_selftest == ANO_CRYPTO_OK);

    ASSERT_STATUS(ano_crypto_selftest_get_last_flags(&last_flags), ANO_CRYPTO_OK);
    ASSERT_TRUE((last_flags & ANO_CRYPTO_SELFTEST_FLAG_STARTUP) != 0u);

    return 0;
}

static int test_operational_init_preserves_selftest_record(void)
{
    uint32_t last_flags;

    /* An explicit run distinguishes its record from a startup check. */
    ASSERT_STATUS(ano_crypto_selftest_run(ANO_CRYPTO_SELFTEST_FLAG_DEFAULT), ANO_CRYPTO_OK);
    ASSERT_STATUS(ano_crypto_module_init(0), ANO_CRYPTO_OK);
    ASSERT_STATUS(ano_crypto_selftest_get_last_flags(&last_flags), ANO_CRYPTO_OK);
    ASSERT_TRUE(last_flags == ANO_CRYPTO_SELFTEST_FLAG_DEFAULT);
    ASSERT_STATUS(ano_crypto_module_require_operational(), ANO_CRYPTO_OK);
    return 0;
}

static int test_build_and_version_queries(void)
{
    const char *version = 0;
    const char *fingerprint = 0;
    uint32_t major = 0u;
    uint32_t minor = 0u;
    uint32_t patch = 0u;
    ano_crypto_build_identity_t identity;

    ASSERT_STATUS(ano_crypto_version_string(&version), ANO_CRYPTO_OK);
    ASSERT_TRUE(version != 0);
    ASSERT_TRUE(strcmp(version, ANO_CRYPTO_VERSION_STRING) == 0);

    ASSERT_STATUS(ano_crypto_version_components(&major, &minor, &patch), ANO_CRYPTO_OK);
    ASSERT_TRUE(major == ANO_CRYPTO_VERSION_MAJOR);
    ASSERT_TRUE(minor == ANO_CRYPTO_VERSION_MINOR);
    ASSERT_TRUE(patch == ANO_CRYPTO_VERSION_PATCH);

    ASSERT_STATUS(ano_crypto_build_identity(&identity), ANO_CRYPTO_OK);
    ASSERT_TRUE(identity.abi_version == ANO_CRYPTO_BUILD_IDENTITY_ABI_VERSION);
    ASSERT_TRUE(identity.product_name != 0);
    ASSERT_TRUE(identity.version != 0);

    ASSERT_STATUS(ano_crypto_build_fingerprint(&fingerprint), ANO_CRYPTO_OK);
    ASSERT_TRUE(fingerprint != 0);

    ASSERT_STATUS(ano_crypto_version_string(NULL), ANO_CRYPTO_ERR_INVALID_ARGUMENT);
    ASSERT_STATUS(ano_crypto_build_fingerprint(NULL), ANO_CRYPTO_ERR_INVALID_ARGUMENT);
    ASSERT_STATUS(ano_crypto_version_components(NULL, &minor, &patch), ANO_CRYPTO_ERR_INVALID_ARGUMENT);
    ASSERT_STATUS(ano_crypto_version_components(&major, NULL, &patch), ANO_CRYPTO_ERR_INVALID_ARGUMENT);
    ASSERT_STATUS(ano_crypto_version_components(&major, &minor, NULL), ANO_CRYPTO_ERR_INVALID_ARGUMENT);
    return 0;
}

static int test_orderly_shutdown_allows_full_reinit(void)
{
    ano_crypto_module_state_t state;
    ano_crypto_status_t last_selftest;
    uint32_t last_flags;
    unsigned int i;

    ASSERT_STATUS(ano_crypto_selftest_run(ANO_CRYPTO_SELFTEST_FLAG_DEFAULT), ANO_CRYPTO_OK);
    for (i = 0u; i < 2u; ++i) {
        ASSERT_STATUS(ano_crypto_module_shutdown(), ANO_CRYPTO_OK);
        ASSERT_STATUS(ano_crypto_module_get_state(&state), ANO_CRYPTO_OK);
        ASSERT_TRUE(state == ANO_CRYPTO_MODULE_STATE_SHUTDOWN);
        ASSERT_STATUS(ano_crypto_module_require_operational(), ANO_CRYPTO_ERR_NOT_INITIALIZED);
    }
    ASSERT_STATUS(ano_crypto_selftest_get_last_flags(&last_flags), ANO_CRYPTO_OK);
    ASSERT_TRUE(last_flags == ANO_CRYPTO_SELFTEST_FLAG_DEFAULT);

    ASSERT_STATUS(ano_crypto_module_init(0), ANO_CRYPTO_OK);
    ASSERT_STATUS(ano_crypto_module_get_state(&state), ANO_CRYPTO_OK);
    ASSERT_TRUE(state == ANO_CRYPTO_MODULE_STATE_OPERATIONAL);
    ASSERT_STATUS(ano_crypto_module_require_operational(), ANO_CRYPTO_OK);

    ASSERT_STATUS(ano_crypto_selftest_get_last_status(&last_selftest), ANO_CRYPTO_OK);
    ASSERT_TRUE(last_selftest == ANO_CRYPTO_OK);
    ASSERT_STATUS(ano_crypto_selftest_get_last_flags(&last_flags), ANO_CRYPTO_OK);
    ASSERT_TRUE((last_flags & ANO_CRYPTO_SELFTEST_FLAG_STARTUP) != 0u);

    return 0;
}

static int test_internal_fatal_transition_enters_error_state(void)
{
    ano_crypto_module_state_t state;
    ano_crypto_status_t last_error;

    ano_crypto_internal_module_mark_error(ANO_CRYPTO_ERR_SELF_TEST_FAILED);
    ASSERT_STATUS(ano_crypto_module_get_state(&state), ANO_CRYPTO_OK);
    ASSERT_TRUE(state == ANO_CRYPTO_MODULE_STATE_ERROR_STATE);
    ASSERT_STATUS(ano_crypto_module_get_last_error(&last_error), ANO_CRYPTO_OK);
    ASSERT_TRUE(last_error == ANO_CRYPTO_ERR_SELF_TEST_FAILED);
    ASSERT_STATUS(ano_crypto_module_require_operational(), ANO_CRYPTO_ERR_FATAL_STATE);
    ASSERT_STATUS(ano_crypto_module_init(0), ANO_CRYPTO_ERR_FATAL_STATE);

    ASSERT_STATUS(ano_crypto_module_shutdown(), ANO_CRYPTO_OK);
    ASSERT_STATUS(ano_crypto_module_get_state(&state), ANO_CRYPTO_OK);
    ASSERT_TRUE(state == ANO_CRYPTO_MODULE_STATE_ERROR_STATE);
    ASSERT_STATUS(ano_crypto_module_get_last_error(&last_error), ANO_CRYPTO_OK);
    ASSERT_TRUE(last_error == ANO_CRYPTO_ERR_SELF_TEST_FAILED);
    return 0;
}

int main(void)
{
    if (test_status_helpers() != 0) {
        return 1;
    }
    if (test_initial_state_blocks_services() != 0) {
        return 1;
    }
    if (test_init_selftest_to_operational() != 0) {
        return 1;
    }
    if (test_operational_init_preserves_selftest_record() != 0) {
        return 1;
    }
    if (test_build_and_version_queries() != 0) {
        return 1;
    }
    if (test_orderly_shutdown_allows_full_reinit() != 0) {
        return 1;
    }
    if (test_internal_fatal_transition_enters_error_state() != 0) {
        return 1;
    }

    puts("anocrypto-c module_state_tests: PASS");
    return 0;
}
