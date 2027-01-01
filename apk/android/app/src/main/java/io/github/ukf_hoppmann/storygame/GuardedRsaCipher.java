package io.github.ukf_hoppmann.storygame;

import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyPermanentlyInvalidatedException;
import android.security.keystore.KeyProperties;
import android.security.keystore.UserNotAuthenticatedException;
import androidx.annotation.RequiresApi;
import java.security.GeneralSecurityException;
import java.security.KeyFactory;
import java.security.KeyPairGenerator;
import java.security.KeyStore;
import java.security.PrivateKey;
import java.security.PublicKey;
import java.security.spec.MGF1ParameterSpec;
import java.security.spec.X509EncodedKeySpec;
import javax.crypto.Cipher;
import javax.crypto.spec.OAEPParameterSpec;
import javax.crypto.spec.PSource;

/**
 * RSA with OAEP. Encrypting uses the public key and never needs the user;
 * decrypting works only for a short while after a strong biometric or the
 * screen lock. RSA 2048 with SHA-256 takes at most 190 bytes; the session
 * token of the backend has 64.
 */
final class GuardedRsaCipher implements SessionCipher {

    private static final String ALIAS = "storygame.session.guarded";
    private static final String TRANSFORMATION = "RSA/ECB/OAEPWithSHA-256AndMGF1Padding";
    /** How long one unlock releases the key. */
    private static final int UNLOCKED_SECONDS = 30;

    /** The keystore only takes SHA-1 for the mask, so both sides name it. */
    private static OAEPParameterSpec oaep() {
        return new OAEPParameterSpec("SHA-256", "MGF1", MGF1ParameterSpec.SHA1, PSource.PSpecified.DEFAULT);
    }

    /** Only reached with `KeyChoice.GUARDED`, hence from Android 11 on. */
    @Override
    @RequiresApi(30)
    public byte[] encrypt(byte[] plain) throws GeneralSecurityException {
        if (!usable()) {
            generate();
        }
        PublicKey stored = AndroidKeyStore.open().getCertificate(ALIAS).getPublicKey();
        // A copy outside the keystore: some versions would ask for the user
        // to use the public key as well.
        PublicKey copy = KeyFactory.getInstance(stored.getAlgorithm()).generatePublic(new X509EncodedKeySpec(stored.getEncoded()));
        Cipher cipher = Cipher.getInstance(TRANSFORMATION);
        cipher.init(Cipher.ENCRYPT_MODE, copy, oaep());
        return cipher.doFinal(plain);
    }

    @Override
    public byte[] decrypt(byte[] sealed) throws GeneralSecurityException {
        PrivateKey key = privateKey();
        if (key == null) {
            throw new GeneralSecurityException("The key is gone");
        }
        try {
            Cipher cipher = Cipher.getInstance(TRANSFORMATION);
            cipher.init(Cipher.DECRYPT_MODE, key, oaep());
            return cipher.doFinal(sealed);
        } catch (UserNotAuthenticatedException waiting) {
            throw new NotUnlockedException(waiting);
        }
    }

    @Override
    public void deleteKey() throws GeneralSecurityException {
        KeyStore store = AndroidKeyStore.open();
        if (store.containsAlias(ALIAS)) {
            store.deleteEntry(ALIAS);
        }
    }

    private static PrivateKey privateKey() throws GeneralSecurityException {
        return (PrivateKey) AndroidKeyStore.open().getKey(ALIAS, null);
    }

    /** Whether there is a key that still works once the user has unlocked. */
    private static boolean usable() throws GeneralSecurityException {
        PrivateKey key = privateKey();
        if (key == null) {
            return false;
        }
        try {
            Cipher.getInstance(TRANSFORMATION).init(Cipher.DECRYPT_MODE, key, oaep());
            return true;
        } catch (UserNotAuthenticatedException locked) {
            return true;
        } catch (KeyPermanentlyInvalidatedException gone) {
            return false;
        }
    }

    @RequiresApi(30)
    private static void generate() throws GeneralSecurityException {
        KeyPairGenerator generator = KeyPairGenerator.getInstance(KeyProperties.KEY_ALGORITHM_RSA, AndroidKeyStore.PROVIDER);
        generator.initialize(
            new KeyGenParameterSpec.Builder(ALIAS, KeyProperties.PURPOSE_DECRYPT)
                .setKeySize(2048)
                .setDigests(KeyProperties.DIGEST_SHA256)
                .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_RSA_OAEP)
                .setUserAuthenticationRequired(true)
                .setUserAuthenticationParameters(
                    UNLOCKED_SECONDS,
                    KeyProperties.AUTH_BIOMETRIC_STRONG | KeyProperties.AUTH_DEVICE_CREDENTIAL
                )
                .build()
        );
        generator.generateKeyPair();
    }
}
