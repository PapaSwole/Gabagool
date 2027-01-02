#ifndef GABAGOOL_WEATHERING_INCLUDED
#define GABAGOOL_WEATHERING_INCLUDED

// Shared weathering layer for URP Lit and custom lit shaders.
// Apply after the base PBR maps are sampled. Uses world position so any
// building mesh (scaled cubes, LOD shells, future recessed facades) can
// receive sidewalk contact darkening plus grime under sills and rooflines.
// No per-building textures. Globals are pushed by WeatheringRuntime.

float _GabagoolWeatheringEnable;
float _GabagoolWeatheringGroundY;
float4 _GabagoolWeatheringBase;  // x albedo, y height m, z occlusion
float4 _GabagoolWeatheringSill;  // x strength, y floor spacing m, z streak length m, w first sill height m
float4 _GabagoolWeatheringRoof;  // x strength, y streak length m
float4 _GabagoolWeatheringTint;  // rgb dirt multiply

float GabagoolWxHash21(float2 p)
{
    return frac(sin(dot(p, float2(127.1, 311.7))) * 43758.5453);
}

float GabagoolWxNoise(float2 p)
{
    float2 i = floor(p);
    float2 f = frac(p);
    f = f * f * (3.0 - 2.0 * f);
    float a = GabagoolWxHash21(i);
    float b = GabagoolWxHash21(i + float2(1.0, 0.0));
    float c = GabagoolWxHash21(i + float2(0.0, 1.0));
    float d = GabagoolWxHash21(i + float2(1.0, 1.0));
    return lerp(lerp(a, b, f.x), lerp(c, d, f.x), f.y);
}

float GabagoolWxAlongWall(float3 positionWS, float3 normalWS)
{
    float3 n = abs(normalWS);
    return positionWS.x * n.z + positionWS.z * n.x + positionWS.x * n.x * 0.15;
}

float GabagoolWxStreakMask(float along, float2 xz)
{
    float n = GabagoolWxNoise(float2(along * 1.85, xz.x * 0.07 + xz.y * 0.05));
    float n2 = GabagoolWxNoise(float2(along * 4.6 + 11.3, 3.1));
    float thin = GabagoolWxNoise(float2(along * 9.4, 8.7));
    return saturate(n * 0.55 + n2 * 0.30 + thin * 0.15);
}

void GabagoolWeatheringMeshRange(float useBounds, float boundsRoofY, out float meshRoofY)
{
    float4x4 m = GetObjectToWorldMatrix();
    float3 originWS = float3(m._m03, m._m13, m._m23);
    float scaleY = max(length(float3(m._m01, m._m11, m._m21)), 1e-4);
    // Default city walls are Unity cubes centered on the pivot.
    meshRoofY = originWS.y + 0.5 * scaleY;
    if (useBounds > 0.5)
        meshRoofY = boundsRoofY;
}

float GabagoolWxUnderLine(float height, float lineH, float lengthM)
{
    float distBelow = lineH - height;
    float under = saturate(1.0 - distBelow / max(lengthM, 0.05));
    under *= under;
    return under * step(0.0, distBelow) * step(distBelow, lengthM + 0.001);
}

// Darken albedo / occlusion / smoothness in place. Safe to call from any lit fragment.
void GabagoolApplyWeathering(
    float3 positionWS,
    float3 normalWS,
    float useBounds,
    float boundsRoofY,
    inout half3 albedo,
    inout half occlusion,
    inout half smoothness)
{
    if (_GabagoolWeatheringEnable < 0.5)
        return;

    float wall = 1.0 - saturate((abs(normalWS.y) - 0.35) / 0.40);
    if (wall < 0.02)
        return;

    float groundY = _GabagoolWeatheringGroundY;
    float height = positionWS.y - groundY;

    float meshRoofY;
    GabagoolWeatheringMeshRange(useBounds, boundsRoofY, meshRoofY);

    float along = GabagoolWxAlongWall(positionWS, normalWS);
    float streak = GabagoolWxStreakMask(along, positionWS.xz);

    float baseH = max(_GabagoolWeatheringBase.y, 0.05);
    float baseT = saturate(1.0 - height / baseH);
    baseT = baseT * baseT * (3.0 - 2.0 * baseT);
    float baseMask = baseT * wall * step(-0.05, height);

    float roofDrop = max(_GabagoolWeatheringRoof.y, 0.05);
    float belowRoof = meshRoofY - positionWS.y;
    float roofBand = saturate(1.0 - belowRoof / roofDrop);
    roofBand *= step(-0.02, belowRoof);
    float roofMask = roofBand * lerp(0.40, 1.0, streak) * wall;

    float floorSp = max(_GabagoolWeatheringSill.y, 0.5);
    float sillLen = max(_GabagoolWeatheringSill.z, 0.05);
    float firstSill = _GabagoolWeatheringSill.w;
    float sillMask = 0.0;
    if (height > 0.35 && height < (meshRoofY - groundY) - 0.15)
    {
        float rel = height - firstSill;
        float idx = floor(rel / floorSp);
        float sillA = firstSill + idx * floorSp;
        float sillB = sillA + floorSp;
        float sillC = sillA - floorSp;
        sillMask = max(GabagoolWxUnderLine(height, sillA, sillLen),
                   max(GabagoolWxUnderLine(height, sillB, sillLen),
                       GabagoolWxUnderLine(height, sillC, sillLen)));
        // Storefront lintel / awning bar around 4.2 m above the sidewalk.
        sillMask = max(sillMask, GabagoolWxUnderLine(height, 4.2, sillLen * 0.85));
        sillMask *= lerp(0.30, 1.0, streak) * wall;
        sillMask *= saturate((meshRoofY - positionWS.y) / 0.35);
        sillMask *= saturate((height - 0.45) / 0.25);
    }

    float albedoAmt = saturate(
        baseMask * _GabagoolWeatheringBase.x +
        roofMask * _GabagoolWeatheringRoof.x +
        sillMask * _GabagoolWeatheringSill.x);

    half3 tint = _GabagoolWeatheringTint.rgb;
    albedo = lerp(albedo, albedo * tint, albedoAmt);
    occlusion *= lerp(1.0h, 1.0h - (half)_GabagoolWeatheringBase.z, (half)baseMask);
    occlusion *= lerp(1.0h, 0.84h, (half)saturate(roofMask * 0.65 + sillMask * 0.45));
    smoothness *= lerp(1.0h, 0.80h, (half)albedoAmt);
}

#endif
