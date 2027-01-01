package io.github.ukf_hoppmann.storygame;

import java.security.GeneralSecurityException;

/** Seals the session before it is written down. Which key does it is the only
 *  thing unlocking changes. */
interface SessionCipher {
    byte[] encrypt(byte[] plain) throws GeneralSecurityException;

    byte[] decrypt(byte[] sealed) throws GeneralSecurityException;
}
