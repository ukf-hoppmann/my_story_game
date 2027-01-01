package io.github.ukf_hoppmann.storygame;

import java.security.GeneralSecurityException;

/** Seals the session before it is written down, with one key of the keystore. */
interface SessionCipher {
    byte[] encrypt(byte[] plain) throws GeneralSecurityException;

    byte[] decrypt(byte[] sealed) throws GeneralSecurityException;

    /** Removes the key; the next `encrypt` makes a new one. */
    default void deleteKey() throws GeneralSecurityException {}
}
