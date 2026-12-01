#include <anocrypto/anocrypto.h>

#include <stdio.h>
#include <string.h>

int main(void)
{
    const char *version = 0;
    if (ano_crypto_version_string(&version) != ANO_CRYPTO_OK) {
        fputs("Runtime version query failed.\n", stderr);
        return 1;
    }
    if (version == 0) {
        fputs("Runtime version query returned a null pointer.\n", stderr);
        return 1;
    }
    if (strcmp(version, "0.1.0-p3-10-restricted-sha1-ocsp-certid") == 0) {
        return 0;
    }
    fputs("Runtime version does not match the expected version.\n", stderr);
    return 2;
}
