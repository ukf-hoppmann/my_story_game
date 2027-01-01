package io.github.ukf_hoppmann.storygame;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertNotEquals;
import static org.junit.Assert.assertNull;
import static org.junit.Assert.assertThrows;
import static org.junit.Assert.assertTrue;

import java.security.GeneralSecurityException;
import org.junit.Test;

public class SessionStoreTest {

    /** Stands in for a key of the keystore: turns the bytes around, marked as its own. */
    private static final class ReversingCipher implements SessionCipher {

        private final byte mark;
        GeneralSecurityException refusal;
        boolean deleted;

        ReversingCipher(char mark) {
            this.mark = (byte) mark;
        }

        @Override
        public byte[] encrypt(byte[] plain) throws GeneralSecurityException {
            if (refusal != null) {
                throw refusal;
            }
            deleted = false;
            byte[] sealed = new byte[plain.length + 1];
            sealed[0] = mark;
            for (int i = 0; i < plain.length; i++) {
                sealed[i + 1] = plain[plain.length - 1 - i];
            }
            return sealed;
        }

        @Override
        public byte[] decrypt(byte[] sealed) throws GeneralSecurityException {
            if (refusal != null) {
                throw refusal;
            }
            if (deleted || sealed[0] != mark) {
                throw new GeneralSecurityException("not this key");
            }
            byte[] plain = new byte[sealed.length - 1];
            for (int i = 0; i < plain.length; i++) {
                plain[i] = sealed[sealed.length - 1 - i];
            }
            return plain;
        }

        @Override
        public void deleteKey() {
            deleted = true;
        }
    }

    private static final class MemoryStorage implements SessionStore.Storage {

        String value;
        boolean full;

        @Override
        public String read() {
            return value;
        }

        @Override
        public boolean write(String newValue) {
            if (full) {
                return false;
            }
            value = newValue;
            return true;
        }
    }

    private final ReversingCipher plain = new ReversingCipher('p');
    private final ReversingCipher guarded = new ReversingCipher('g');
    private final MemoryStorage storage = new MemoryStorage();
    private KeyChoice choice = KeyChoice.PLAIN;
    private final SessionStore store = new SessionStore(
        plain,
        guarded,
        () -> choice,
        storage,
        bytes -> java.util.Base64.getEncoder().encodeToString(bytes),
        text -> java.util.Base64.getDecoder().decode(text)
    );

    private void assertReady(String token) {
        SessionStore.Content content = store.load();
        assertEquals(SessionStore.Status.READY, content.status);
        assertEquals(token, content.token);
    }

    private void assertStatus(SessionStore.Status status) {
        SessionStore.Content content = store.load();
        assertEquals(status, content.status);
        assertNull(content.token);
    }

    @Test
    public void loadsWhatWasSaved() throws Exception {
        store.save("abc-123");

        assertReady("abc-123");
        assertNotEquals("abc-123", storage.value);
        assertFalse(store.needsUnlock());
    }

    @Test
    public void isEmptyBeforeSavingAndAfterClearing() throws Exception {
        assertStatus(SessionStore.Status.NONE);
        assertFalse(store.needsUnlock());
        choice = KeyChoice.GUARDED;
        store.save("abc-123");
        store.clear();

        assertStatus(SessionStore.Status.NONE);
        assertFalse(store.needsUnlock());
    }

    @Test
    public void savesUnderTheScreenLockWhenItGuards() throws Exception {
        choice = KeyChoice.GUARDED;

        store.save("abc-123");

        assertTrue(store.needsUnlock());
        assertTrue(plain.deleted);
        assertReady("abc-123");
    }

    @Test
    public void movesAnUnguardedSessionUnderTheScreenLock() throws Exception {
        store.save("abc-123");
        String before = storage.value;
        choice = KeyChoice.GUARDED;

        assertReady("abc-123");

        assertTrue(store.needsUnlock());
        assertNotEquals(before, storage.value);
        assertTrue(plain.deleted);
        assertReady("abc-123");
    }

    @Test
    public void keepsTheOldSessionWhenTheMoveCannotEncrypt() throws Exception {
        store.save("abc-123");
        String before = storage.value;
        choice = KeyChoice.GUARDED;
        guarded.refusal = new GeneralSecurityException("no key");

        assertReady("abc-123");

        assertEquals(before, storage.value);
        assertFalse(plain.deleted);
    }

    @Test
    public void keepsTheOldKeyWhenTheMoveCannotBeWritten() throws Exception {
        store.save("abc-123");
        choice = KeyChoice.GUARDED;
        storage.full = true;

        assertReady("abc-123");

        assertFalse(plain.deleted);
    }

    @Test
    public void failsToSaveWhenItCannotBeWritten() {
        storage.full = true;

        assertThrows(GeneralSecurityException.class, () -> store.save("abc-123"));
    }

    @Test
    public void staysStoredWhenTheUserDidNotUnlock() throws Exception {
        choice = KeyChoice.GUARDED;
        store.save("abc-123");
        guarded.refusal = new NotUnlockedException(null);

        assertStatus(SessionStore.Status.CANCELLED);
        assertTrue(store.needsUnlock());
    }

    @Test
    public void cannotBeReadOnceTheScreenLockIsRemoved() throws Exception {
        choice = KeyChoice.GUARDED;
        store.save("abc-123");
        choice = KeyChoice.PLAIN;

        assertTrue(store.needsUnlock());
        assertStatus(SessionStore.Status.UNREADABLE);
    }

    @Test
    public void cannotBeReadWhenTheKeyNoLongerWorks() throws Exception {
        choice = KeyChoice.GUARDED;
        store.save("abc-123");
        guarded.refusal = new GeneralSecurityException("invalidated");

        assertStatus(SessionStore.Status.UNREADABLE);
    }

    @Test
    public void cannotReadDamagedText() {
        storage.value = "%%% not base64 %%%";

        assertStatus(SessionStore.Status.UNREADABLE);
    }
}
