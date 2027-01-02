# Kota diffs — LA interior ambience

Do **not** apply these from the interiors squad. Kota owns `Assets/_Project/Scripts/`.

Interact key remains **E**. Do not bind F7 or F9. Do not call `GetInstanceID()`.

## 1. Optional hired-staff swap

Cosmetic staff spawn locally from `LAInteriorStaffPoint`. When a company hires named employees, hide the matching cosmetic body:

```csharp
// Suggested home: Kota economy / staff roster, not this PR.
LAInteriorStaffPoint[] points = interior.GetComponentsInChildren<LAInteriorStaffPoint>(true);
for (int i = 0; i < points.Length; i++)
{
    if (points[i].role != LAInteriorStaffRole.Patron && hiredRoleMatches(points[i].role))
        points[i].spawnBody = false;
}
```

Lease / purchase still go through `LAInteriorOwnershipHook` as listed in `Interiors/LA/Docs/KOTA_DIFFS.md`.

## 2. Register audio

`LAInteriorAmbientEmitter.PlayRegister()` already plays the existing cash-register clip. If `BusinessInteractor` completes a sale, it may call that method on the interior emitter. No Scripts change is required for the cosmetic loop.
