Libraries of the AI Dictionary page (`graphrag.html`), unchanged, from npm through jsDelivr. They are in the repo so that
the page works offline and sends no request to another server. All have the MIT license (see the LICENSE files).

| File | Package | Version |
|---|---|---|
| `3d-force-graph.min.js` | 3d-force-graph (contains its own three.js r188) | 1.82.0 |
| `three.core.js` | three (only for the labels and the glow) | 0.188.0 |
| `three-spritetext.min.js` | three-spritetext | 1.10.0 |

Keep `three.core.js` at the version that is inside `3d-force-graph.min.js`. The browser console shows the warning
"Multiple instances of Three.js": that is expected.
