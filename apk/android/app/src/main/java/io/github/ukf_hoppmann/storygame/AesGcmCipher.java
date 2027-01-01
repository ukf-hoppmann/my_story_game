package io.github.ukf_hoppmann.storygame;

import java.security.GeneralSecurityException;
import java.util.Arrays;
import javax.crypto.Cipher;
import javax.crypto.SecretKey;
import javax.crypto.spec.GCMParameterSpec;

/** AES-GCM. The result is the length of the IV, the IV and the sealed bytes. */
final class AesGcmCipher implements SessionCipher {

    /** Where the key comes from, asked for on every use. */
    interface Keys {
        SecretKey key() throws GeneralSecurityException;

        default void delete() throws GeneralSecurityException {}
    }

    private static final String TRANSFORMATION = "AES/GCM/NoPadding";
    private static final int TAG_BITS = 128;

    private final Keys keys;

    AesGcmCipher(Keys keys) {
        this.keys = keys;
    }

    @Override
    public void deleteKey() throws GeneralSecurityException {
        keys.delete();
    }

    @Override
    public byte[] encrypt(byte[] plain) throws GeneralSecurityException {
        Cipher cipher = Cipher.getInstance(TRANSFORMATION);
        // The IV is chosen by the cipher: the keystore refuses a given one.
        cipher.init(Cipher.ENCRYPT_MODE, keys.key());
        byte[] iv = cipher.getIV();
        byte[] sealed = cipher.doFinal(plain);
        byte[] result = new byte[1 + iv.length + sealed.length];
        result[0] = (byte) iv.length;
        System.arraycopy(iv, 0, result, 1, iv.length);
        System.arraycopy(sealed, 0, result, 1 + iv.length, sealed.length);
        return result;
    }

    @Override
    public byte[] decrypt(byte[] sealed) throws GeneralSecurityException {
        if (sealed.length < 1 || sealed[0] <= 0 || sealed.length <= 1 + sealed[0]) {
            throw new GeneralSecurityException("Not a sealed session");
        }
        int ivEnd = 1 + sealed[0];
        Cipher cipher = Cipher.getInstance(TRANSFORMATION);
        cipher.init(Cipher.DECRYPT_MODE, keys.key(), new GCMParameterSpec(TAG_BITS, Arrays.copyOfRange(sealed, 1, ivEnd)));
        return cipher.doFinal(sealed, ivEnd, sealed.length - ivEnd);
    }
}
