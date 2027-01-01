package io.github.ukf_hoppmann.storygame;

import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.util.function.Function;

/** The sealed session in the app's private storage. */
final class SessionStore {

    /** One stored text, `null` when there is none. */
    interface Storage {
        String read();

        /** `false` when it could not be written. */
        boolean write(String value);
    }

    private final SessionCipher cipher;
    private final Storage storage;
    private final Function<byte[], String> encode;
    private final Function<String, byte[]> decode;

    SessionStore(SessionCipher cipher, Storage storage, Function<byte[], String> encode, Function<String, byte[]> decode) {
        this.cipher = cipher;
        this.storage = storage;
        this.encode = encode;
        this.decode = decode;
    }

    void save(String token) throws GeneralSecurityException {
        String sealed = encode.apply(cipher.encrypt(token.getBytes(StandardCharsets.UTF_8)));
        if (!storage.write(sealed)) {
            throw new GeneralSecurityException("The session could not be written");
        }
    }

    /** `null`: nothing stored, or it cannot be read any more. */
    String load() {
        String sealed = storage.read();
        if (sealed == null) {
            return null;
        }
        try {
            return new String(cipher.decrypt(decode.apply(sealed)), StandardCharsets.UTF_8);
        } catch (GeneralSecurityException | IllegalArgumentException unreadable) {
            return null;
        }
    }

    void clear() throws GeneralSecurityException {
        if (!storage.write(null)) {
            throw new GeneralSecurityException("The session could not be removed");
        }
    }
}
