# Third-party code in this folder

The page uses two small audited libraries by Paul Miller (MIT licence) for the only cryptography it does itself:
Keccak-256 (addresses, the EIP-191 message hash) and secp256k1 public-key recovery (who signed). The files are
**unmodified copies** taken from the npm registry tarballs on 16 Dec 2026. Nothing is loaded from a CDN.

| File here | Package and version | Path inside the tarball | SHA-256 of the file |
|---|---|---|---|
| `noble-hashes-2.5.0/sha3.js` | `@noble/hashes` 2.5.0 | `package/sha3.js` | `4fee58dd8212a539ab9693c99b59fe2fe776664d9cfcbfe850742b07937d6877` |
| `noble-hashes-2.5.0/utils.js` | `@noble/hashes` 2.5.0 | `package/utils.js` (imported by `sha3.js`) | `5b3845842f4fb7c85cf33eb1071ed1d8db73a7405a72e17223c1d74b6e78f212` |
| `noble-hashes-2.5.0/LICENSE` | `@noble/hashes` 2.5.0 | `package/LICENSE` | `4f221aee6e072336700c408c68ab3b96a3fc09f6aebe6f48f1bd99e5ef13faec` |
| `noble-secp256k1-3.3.0/index.js` | `@noble/secp256k1` 3.3.0 | `package/index.js` (single file, no imports) | `3c634f12acf108c6b11b9501083bb9dbd0eeafdd9855c9a1106d48e37eba3372` |
| `noble-secp256k1-3.3.0/LICENSE` | `@noble/secp256k1` 3.3.0 | `package/LICENSE` | `394c2e6e5552e5dba202bee6390b9d6aa2754d657f5b9869e83b3d265a315501` |

| Tarball | SHA-256 of the tarball | `dist.integrity` in the registry (matches) |
|---|---|---|
| <https://registry.npmjs.org/@noble/hashes/-/hashes-2.5.0.tgz> | `6987ee3db5425d0e057e0ece49c6df3412562097740e3780f1e0f22ca7dc455e` | `sha512-SJV8dKyHXdSX3YveupF9LGoP5fzCZVsB0uC9m30zc0b3/K6yElQq4VKAaCnw06yr2/sznoE7FrBBFRVtiUi7nA==` |
| <https://registry.npmjs.org/@noble/secp256k1/-/secp256k1-3.3.0.tgz> | `4a49d42521c2382d07785066a35bbfc773bd0aca791423c6a0afc158723191b4` | `sha512-CK4x4wbZ69I1EoRMb4gtKlRXUwcRliCyuXfdwv93zcj8a9Ghn0JO+Ro8DB8GF+b4wh8wQE7rD6/BMqSxg15VWQ==` |

Why `@noble/secp256k1` and not `@noble/curves`: it is one file without imports, which is all that key recovery needs.

## How to re-check

```bash
curl -sO https://registry.npmjs.org/@noble/hashes/-/hashes-2.5.0.tgz
curl -sO https://registry.npmjs.org/@noble/secp256k1/-/secp256k1-3.3.0.tgz
sha256sum hashes-2.5.0.tgz secp256k1-3.3.0.tgz          # compare with the table above
tar -xzf hashes-2.5.0.tgz && cmp package/sha3.js docs/vendor/noble-hashes-2.5.0/sha3.js && cmp package/utils.js docs/vendor/noble-hashes-2.5.0/utils.js
tar -xzf secp256k1-3.3.0.tgz && cmp package/index.js docs/vendor/noble-secp256k1-3.3.0/index.js
```

What the page calls: `keccak_256` from `sha3.js`; `recoverPublicKey` and `Point` from `index.js` (see `docs/lib.js`).
The page never signs and never handles a private key. `redirect_form/tests/test_js_crosscheck.py` checks these files against
the Python implementations on more than a hundred signatures in both directions.
