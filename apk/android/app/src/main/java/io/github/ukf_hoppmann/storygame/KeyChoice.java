package io.github.ukf_hoppmann.storygame;

/** Which key seals the session on this device. */
enum KeyChoice {
    /** Usable without asking the user. */
    PLAIN,
    /** Released only by a fingerprint, face or the screen lock. */
    GUARDED;

    /**
     * Android 11 (API 30) is the first version on which a key of the keystore
     * can be released by a strong biometric or the screen lock alike.
     */
    static KeyChoice of(int sdk, boolean deviceSecure) {
        return sdk >= 30 && deviceSecure ? GUARDED : PLAIN;
    }
}
