package io.github.ukf_hoppmann.storygame;

import android.app.KeyguardManager;
import android.content.Context;
import android.content.SharedPreferences;
import android.os.Build;
import android.util.Base64;
import androidx.biometric.BiometricManager.Authenticators;
import androidx.biometric.BiometricPrompt;
import androidx.core.content.ContextCompat;
import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;
import java.security.GeneralSecurityException;
import java.util.Locale;

/**
 * Keeps the session encrypted (`apk/src/native/sessionVault.ts`) and asks the
 * user to unlock it where the device guards it. Nothing here writes to the log,
 * and no error message carries the token.
 */
@CapacitorPlugin(name = "SessionVault")
public class SessionVaultPlugin extends Plugin {

    private static final String FILE = "session";
    private static final String VALUE = "sealed";

    private SessionStore store;
    /** The `load` waiting for the user; only touched on the main thread. */
    private PluginCall waiting;

    @Override
    public void load() {
        SharedPreferences preferences = getContext().getSharedPreferences(FILE, Context.MODE_PRIVATE);
        SessionStore.Storage storage = new SessionStore.Storage() {
            @Override
            public String read() {
                return preferences.getString(VALUE, null);
            }

            @Override
            public boolean write(String value) {
                // commit, not apply: the app may be closed right after.
                return preferences.edit().putString(VALUE, value).commit();
            }
        };
        store = new SessionStore(
            new AesGcmCipher(new KeystoreKeys()),
            new GuardedRsaCipher(),
            this::keyChoice,
            storage,
            bytes -> Base64.encodeToString(bytes, Base64.NO_WRAP),
            text -> Base64.decode(text, Base64.NO_WRAP)
        );
    }

    @PluginMethod
    public void save(PluginCall call) {
        String token = call.getString("token");
        if (token == null || token.isEmpty()) {
            call.reject("A token is required");
            return;
        }
        try {
            store.save(token);
            call.resolve();
        } catch (GeneralSecurityException | RuntimeException error) {
            call.reject("Saving the session failed");
        }
    }

    @PluginMethod
    public void needsUnlock(PluginCall call) {
        try {
            JSObject result = new JSObject();
            result.put("needsUnlock", store.needsUnlock());
            call.resolve(result);
        } catch (RuntimeException error) {
            call.reject("Reading the session failed");
        }
    }

    @PluginMethod
    public void load(PluginCall call) {
        try {
            // Without the screen lock there is nothing to ask for.
            if (store.needsUnlock() && keyChoice() == KeyChoice.GUARDED) {
                getActivity().runOnUiThread(() -> ask(call));
            } else {
                answer(call);
            }
        } catch (RuntimeException error) {
            call.reject("Reading the session failed");
        }
    }

    @PluginMethod
    public void clear(PluginCall call) {
        try {
            store.clear();
            call.resolve();
        } catch (GeneralSecurityException | RuntimeException error) {
            call.reject("Removing the session failed");
        }
    }

    private KeyChoice keyChoice() {
        KeyguardManager keyguard = (KeyguardManager) getContext().getSystemService(Context.KEYGUARD_SERVICE);
        return KeyChoice.of(Build.VERSION.SDK_INT, keyguard.isDeviceSecure());
    }

    private void answer(PluginCall call) {
        try {
            SessionStore.Content content = store.load();
            JSObject result = new JSObject();
            result.put("status", content.status.name().toLowerCase(Locale.ROOT));
            if (content.token != null) {
                result.put("token", content.token);
            }
            call.resolve(result);
        } catch (RuntimeException error) {
            call.reject("Reading the session failed");
        }
    }

    private void cancelled(PluginCall call) {
        JSObject result = new JSObject();
        result.put("status", SessionStore.Status.CANCELLED.name().toLowerCase(Locale.ROOT));
        call.resolve(result);
    }

    /**
     * The system's question for fingerprint, face or screen lock. Only from
     * Android 11 on: before, these two kinds cannot be combined.
     */
    private void ask(PluginCall call) {
        // A question that was never answered, e.g. because it could not open.
        if (waiting != null) {
            cancelled(waiting);
        }
        waiting = call;
        try {
            BiometricPrompt prompt = new BiometricPrompt(
                getActivity(),
                ContextCompat.getMainExecutor(getContext()),
                new BiometricPrompt.AuthenticationCallback() {
                    @Override
                    public void onAuthenticationSucceeded(BiometricPrompt.AuthenticationResult result) {
                        if (waiting == call) {
                            waiting = null;
                            // The keystore works off the main thread, like `save`.
                            getBridge().execute(() -> answer(call));
                        }
                    }

                    @Override
                    public void onAuthenticationError(int code, CharSequence message) {
                        if (waiting == call) {
                            waiting = null;
                            cancelled(call);
                        }
                    }
                }
            );
            prompt.authenticate(
                new BiometricPrompt.PromptInfo.Builder()
                    .setTitle(getContext().getString(R.string.unlock_title))
                    .setAllowedAuthenticators(Authenticators.BIOMETRIC_STRONG | Authenticators.DEVICE_CREDENTIAL)
                    .build()
            );
        } catch (RuntimeException error) {
            waiting = null;
            cancelled(call);
        }
    }
}
