# Browser resource and composition repair

The assigned browser defect batch is author self-GREEN. Independent review and the complete repository audit remain open.

## Resource owners

All eleven current JSON/gzip export callbacks retain their Blob URL through the download click and release it on a deferred timer. Setup, href, download-name, click and timer-scheduling exceptions release an acquired URL immediately. Features retains its existing ten-second delay. The other callbacks use the established five-second delay. Serialization and compression finish before URL acquisition.

The composition raster cache now uses each live face as a WeakMap key and stores only that face’s latest serialized SVG and RGBA image. Image construction, loading, canvas drawing and pixel-read failures pass through the URL release finally block. Failed rasters never enter the cache. Real Chromium collection observed two allocated arrays reduce to one for a live face and zero after that face was detached. This is a finite actual-owner observation.

## Composition proof

The current evaluator rejects nonfinite or nonnumeric axis residuals, marker gaps and energies, nonpositive baseline energies and overflowed energy ratios. The saved-evidence reader recomputes verdicts using this evaluator and the current policy. It validates complete distinct candidate/scene and control/scene joins and rejects unknown references and coordinate mismatches.

The historical freeze test now reports current source drift explicitly. Original feature/marker export sources remain available and match the original freeze hashes. The earlier layout-data drift remains visible. The relay header reader qualifies the reviewed download-only controller delta using the original retained source, original receipt hash and exact current hash. The current controller body outside that callback is byte-identical to the retained original. Scene, current-source and historical-source tampering each produced a rejected check with recovered controls and an empty measurement bed in the actual browser.

## Evidence

Full original sources are in before/ and original-sources.json. resource-red-config-verification.log preserves the 54 original resource failures. composition-red.log preserves ten composition failures and one unknown-scene error. image-construction-recovery.json records the original constructor-failure leak and current release.

The final unit evidence combines targeted-final.log with raster-final.log and export-final-two-owners.json. Seventeen distinct unit tests are GREEN. Existing unchanged greens were retained. Actual JSON and gzip downloads, browser measurements, collection and guard-recovery results are in the four *browser-integration.log files and downloaded artifacts. self-green.json binds the final owned source and records exact scopes.

The first task-owned server attempt found port8769 occupied. A new task-owned server used an automatically allocated local port. The browser and that server were closed after verification. A favicon404 and the three expected tamper errors remain in the browser logs.

## Remaining boundaries

The complete archive source audit, repository-wide PBT/fuzz obligations and final independent review remain open. Saved metric validity and the finite browser resource checks do not establish native or physical-device behavior. The output cap remains in effect under the user’s explicit fragment-reading exception. The original truncated attempts and full raw files remain preserved.
