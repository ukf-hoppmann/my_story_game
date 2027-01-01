package io.github.ukf_hoppmann.storygame;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertNotEquals;
import static org.junit.Assert.assertNull;

import java.security.GeneralSecurityException;
import org.junit.Test;

public class SessionStoreTest {

    /** Stands in for the keystore: turns the bytes around. */
    private static final class ReversingCipher implements SessionCipher {

        boolean broken;

        @Override
        public byte[] encrypt(byte[] plain) {
            byte[] turned = new byte[plain.length];
            for (int i = 0; i < plain.length; i++) {
                turned[i] = plain[plain.length - 1 - i];
            }
            return turned;
        }

        @Override
        public byte[] decrypt(byte[] sealed) throws GeneralSecurityException {
            if (broken) {
                throw new GeneralSecurityException("key is gone");
            }
            return encrypt(sealed);
        }
    }

    private static final class MemoryStorage implements SessionStore.Storage {

        String value;

        @Override
        public String read() {
            return value;
        }

        @Override
        public boolean write(String newValue) {
            value = newValue;
            return true;
        }
    }

    private final ReversingCipher cipher = new ReversingCipher();
    private final MemoryStorage storage = new MemoryStorage();
    private final SessionStore store = new SessionStore(cipher, storage, SessionStoreTest::encode, SessionStoreTest::decode);

    private static String encode(byte[] bytes) {
        return java.util.Base64.getEncoder().encodeToString(bytes);
    }

    private static byte[] decode(String text) {
        return java.util.Base64.getDecoder().decode(text);
    }

    @Test
    public void loadsWhatWasSaved() throws Exception {
        store.save("abc-123");

        assertEquals("abc-123", store.load());
        assertNotEquals("abc-123", storage.value);
    }

    @Test
    public void isEmptyBeforeSavingAndAfterClearing() throws Exception {
        assertNull(store.load());
        store.save("abc-123");
        store.clear();

        assertNull(store.load());
    }

    @Test
    public void answersNothingWhenItCannotBeReadAnyMore() throws Exception {
        store.save("abc-123");
        cipher.broken = true;

        assertNull(store.load());
    }

    @Test
    public void answersNothingForDamagedText() {
        storage.value = "%%% not base64 %%%";

        assertNull(store.load());
    }
}
