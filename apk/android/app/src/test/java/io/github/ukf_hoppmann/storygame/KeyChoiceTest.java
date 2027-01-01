package io.github.ukf_hoppmann.storygame;

import static org.junit.Assert.assertEquals;

import org.junit.Test;

public class KeyChoiceTest {

    @Test
    public void guardsWithTheScreenLockFromAndroid11On() {
        assertEquals(KeyChoice.GUARDED, KeyChoice.of(30, true));
        assertEquals(KeyChoice.GUARDED, KeyChoice.of(37, true));
    }

    @Test
    public void doesNotAskBeforeAndroid11() {
        assertEquals(KeyChoice.PLAIN, KeyChoice.of(26, true));
        assertEquals(KeyChoice.PLAIN, KeyChoice.of(29, true));
    }

    @Test
    public void doesNotAskWithoutAScreenLock() {
        assertEquals(KeyChoice.PLAIN, KeyChoice.of(37, false));
    }
}
