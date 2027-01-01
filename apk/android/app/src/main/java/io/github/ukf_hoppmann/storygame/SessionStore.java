package io.github.ukf_hoppmann.storygame;

import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.util.function.Function;
import java.util.function.Supplier;

/** The sealed session in the app's private storage. */
final class SessionStore {

    /** One stored text, `null` when there is none. */
    interface Storage {
        String read();

        /** `false` when it could not be written. */
        boolean write(String value);
    }

    enum Status {
        READY,
        /** Nothing is stored. */
        NONE,
        /** Still stored, but the user did not unlock. */
        CANCELLED,
        /** Stored, but it cannot be read any more. */
        UNREADABLE,
    }

    static final class Content {

        final Status status;
        /** Only with `READY`. */
        final String token;

        private Content(Status status, String token) {
            this.status = status;
            this.token = token;
        }
    }

    /** Before a session under the screen lock; base64 has no colon. */
    private static final String GUARDED_MARK = "guarded:";

    private final SessionCipher plain;
    private final SessionCipher guarded;
    private final Supplier<KeyChoice> choice;
    private final Storage storage;
    private final Function<byte[], String> encode;
    private final Function<String, byte[]> decode;

    SessionStore(
        SessionCipher plain,
        SessionCipher guarded,
        Supplier<KeyChoice> choice,
        Storage storage,
        Function<byte[], String> encode,
        Function<String, byte[]> decode
    ) {
        this.plain = plain;
        this.guarded = guarded;
        this.choice = choice;
        this.storage = storage;
        this.encode = encode;
        this.decode = decode;
    }

    /** Whether reading the stored session needs the user. */
    boolean needsUnlock() {
        String sealed = storage.read();
        return sealed != null && sealed.startsWith(GUARDED_MARK);
    }

    /** Never asks the user. */
    void save(String token) throws GeneralSecurityException {
        boolean guard = choice.get() == KeyChoice.GUARDED;
        SessionCipher cipher = guard ? guarded : plain;
        String sealed = encode.apply(cipher.encrypt(token.getBytes(StandardCharsets.UTF_8)));
        if (!storage.write(guard ? GUARDED_MARK + sealed : sealed)) {
            throw new GeneralSecurityException("The session could not be written");
        }
        // Only now: until here the old value and its key were still needed.
        try {
            (guard ? plain : guarded).deleteKey();
        } catch (GeneralSecurityException | RuntimeException kept) {
            // A key without a value does no harm.
        }
    }

    /**
     * A guarded session is only readable right after the user has unlocked. An
     * unguarded one moves under the screen lock as soon as there is one.
     */
    Content load() {
        String sealed = storage.read();
        if (sealed == null) {
            return new Content(Status.NONE, null);
        }
        boolean isGuarded = sealed.startsWith(GUARDED_MARK);
        // The screen lock was removed, and the key with it.
        if (isGuarded && choice.get() != KeyChoice.GUARDED) {
            return new Content(Status.UNREADABLE, null);
        }
        String token;
        try {
            byte[] bytes = decode.apply(isGuarded ? sealed.substring(GUARDED_MARK.length()) : sealed);
            token = new String((isGuarded ? guarded : plain).decrypt(bytes), StandardCharsets.UTF_8);
        } catch (NotUnlockedException waiting) {
            return new Content(Status.CANCELLED, null);
        } catch (GeneralSecurityException | IllegalArgumentException unreadable) {
            return new Content(Status.UNREADABLE, null);
        }
        if (!isGuarded && choice.get() == KeyChoice.GUARDED) {
            try {
                save(token);
            } catch (GeneralSecurityException | RuntimeException kept) {
                // The unguarded session stays; the next start tries again.
            }
        }
        return new Content(Status.READY, token);
    }

    void clear() throws GeneralSecurityException {
        if (!storage.write(null)) {
            throw new GeneralSecurityException("The session could not be removed");
        }
    }
}
