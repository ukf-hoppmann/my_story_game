package io.github.ukf_hoppmann.storygame;

import java.io.IOException;
import java.security.GeneralSecurityException;
import java.security.KeyStore;

final class AndroidKeyStore {

    static final String PROVIDER = "AndroidKeyStore";

    private AndroidKeyStore() {}

    static KeyStore open() throws GeneralSecurityException {
        KeyStore store = KeyStore.getInstance(PROVIDER);
        try {
            store.load(null);
        } catch (IOException error) {
            throw new GeneralSecurityException("The keystore cannot be opened", error);
        }
        return store;
    }
}
