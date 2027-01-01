package io.github.ukf_hoppmann.storygame;

import android.content.Context;
import android.content.SharedPreferences;
import android.util.Base64;
import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;
import java.security.GeneralSecurityException;

/**
 * Keeps the session encrypted (`apk/src/native/sessionVault.ts`). Nothing here
 * writes to the log, and no error message carries the token.
 */
@CapacitorPlugin(name = "SessionVault")
public class SessionVaultPlugin extends Plugin {

    private static final String FILE = "session";
    private static final String VALUE = "sealed";

    private SessionStore store;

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
    public void load(PluginCall call) {
        try {
            JSObject result = new JSObject();
            String token = store.load();
            result.put("token", token == null ? JSObject.NULL : token);
            call.resolve(result);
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
}
