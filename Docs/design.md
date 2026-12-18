# Reading Sequoia results

## Match categories

- **Exact copies** share a SHA-256 file digest. The earliest imported copy is suggested for identical quality.
- **Near duplicates** use a 64-bit low-frequency DCT pHash and a 64-bit difference hash. At most 16 of the combined 128 bits may differ from the reference, and each mean RGB channel may differ by at most 28.
- **Visually similar** uses a wider threshold of 34 differing bits and a color tolerance of 55, excluding direct near pairs. The percentage is average bit agreement with the group reference. It is not a probability.
- **Burst candidates** use capture times within three seconds on the same camera model. Time proximity alone does not establish duplication.

Each exact group contributes one representative to later comparisons. Groups can overlap across categories. The strongest frame anchors each visual comparison. A chain of weak matches does not automatically merge unrelated photos.

## Quality estimates

The score combines 55% normalized Laplacian variance, 30% centered exposure with a clipping penalty, and 15% luminance contrast. A variance below 120 triggers a possible blur flag. The highest score leads a group, with resolution and import order breaking ties. An OpenCV frontal-face cascade estimates counts for filtering. No identity or face embeddings are saved. The detector can miss faces, especially profiles, and the count has no influence on ranking.

Backlighting, grain, deliberate softness and creative edits can mislead these measures. Thresholds are heuristics and have not been calibrated on a representative wedding dataset. RAW previews use half-size camera-white-balance decoding. Compare critical details in your editor before delivery.
