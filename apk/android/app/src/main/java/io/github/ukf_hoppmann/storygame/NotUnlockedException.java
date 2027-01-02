package io.github.ukf_hoppmann.storygame;

import java.security.GeneralSecurityException;

/** The key is there, but the user has not released it. */
final class NotUnlockedException extends GeneralSecurityException {

    NotUnlockedException(Throwable cause) {
        super("Not unlocked", cause);
    }
}
