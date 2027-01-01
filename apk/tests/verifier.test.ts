import { challengeOf, createVerifier } from "../src/app/verifier";

test("a verifier is 32 random bytes in BASE64URL without padding", () => {
  const verifier = createVerifier((bytes) => bytes.fill(255));

  // 32 bytes of ones: 42 times the last character of the URL alphabet, then the rest.
  expect(verifier).toBe(`${"_".repeat(42)}8`);
});

test("two verifiers differ", () => {
  expect(createVerifier()).not.toBe(createVerifier());
  expect(createVerifier()).toMatch(/^[A-Za-z0-9_-]{43}$/);
});

test("the challenge is the SHA-256 of the verifier (RFC 7636, appendix B)", async () => {
  await expect(challengeOf("dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk")).resolves.toBe(
    "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM",
  );
});
