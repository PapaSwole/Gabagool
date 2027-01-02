# Core proposals (LA interiors)

## Optional XL size

Casino resort kits include an XL footprint of 36 × 48 m. Core `LAInteriorSize` currently stops at L, so XL kits are stored as `LAInteriorSize.L` with the larger `footprint`. `Pick` still rejects them unless the storefront `availableFootprint` fits 36 × 48.

Proposed append-only Core change:

```csharp
public enum LAInteriorSize
{
    S = 0,
    M = 1,
    L = 2,
    XL = 3
}
```

`LAInteriorMetrics.Footprint` would then return the XL box. This squad did not change the size enum so other open PRs can land first.
