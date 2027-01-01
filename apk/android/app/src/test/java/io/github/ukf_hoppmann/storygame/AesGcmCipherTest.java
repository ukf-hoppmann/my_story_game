package io.github.ukf_hoppmann.storygame;

import static org.junit.Assert.assertArrayEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertThrows;

import java.security.GeneralSecurityException;
import java.util.Arrays;
import javax.crypto.KeyGenerator;
import javax.crypto.SecretKey;
import org.junit.Test;

public class AesGcmCipherTest {

    private static final byte[] PLAIN = "session-token".getBytes();

    private static SecretKey newKey() throws GeneralSecurityException {
        KeyGenerator generator = KeyGenerator.getInstance("AES");
        generator.init(256);
        return generator.generateKey();
    }

    private static AesGcmCipher cipherWith(SecretKey key) {
        return new AesGcmCipher(() -> key);
    }

    @Test
    public void decryptsWhatItEncrypted() throws GeneralSecurityException {
        AesGcmCipher cipher = cipherWith(newKey());

        byte[] sealed = cipher.encrypt(PLAIN);

        assertFalse(new String(sealed).contains("session-token"));
        assertArrayEquals(PLAIN, cipher.decrypt(sealed));
    }

    @Test
    public void usesAFreshIvEveryTime() throws GeneralSecurityException {
        AesGcmCipher cipher = cipherWith(newKey());

        assertFalse(Arrays.equals(cipher.encrypt(PLAIN), cipher.encrypt(PLAIN)));
    }

    @Test
    public void refusesChangedBytes() throws GeneralSecurityException {
        AesGcmCipher cipher = cipherWith(newKey());
        byte[] sealed = cipher.encrypt(PLAIN);
        sealed[sealed.length - 1] ^= 1;

        assertThrows(GeneralSecurityException.class, () -> cipher.decrypt(sealed));
    }

    @Test
    public void refusesAnotherKeyAndCutOffBytes() throws GeneralSecurityException {
        byte[] sealed = cipherWith(newKey()).encrypt(PLAIN);
        AesGcmCipher other = cipherWith(newKey());

        assertThrows(GeneralSecurityException.class, () -> other.decrypt(sealed));
        assertThrows(GeneralSecurityException.class, () -> other.decrypt(new byte[3]));
    }
}
