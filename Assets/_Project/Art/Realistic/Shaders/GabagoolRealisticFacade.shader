// Gabagool realistic facade shader (URP 17).
// Projects the installed CC0 PBR textures in world space, aligned to each wall's
// own direction, so the scaled box walls of the Vegas buildings get correctly
// sized brick, stucco and window grids without any UV work.
// Optional extras, all driven by material settings:
//  - photo facade textures are shifted per building so window rows line up with the ground
//  - a procedural ground-floor storefront band (shop glass, frames, awning strip)
//  - procedural window grids for plain brick / stucco / plaster walls
//  - roofs and upward faces use a separate roof texture
//  - night window glow driven by the global _GabagoolNight (0 = day, 1 = night)
Shader "Gabagool/Realistic Facade"
{
    Properties
    {
        [MainTexture] _BaseMap("Wall Albedo", 2D) = "white" {}
        [MainColor] _BaseColor("Tint", Color) = (1, 1, 1, 1)
        [Normal] _BumpMap("Wall Normal", 2D) = "bump" {}
        _BumpScale("Normal Scale", Range(0, 2)) = 1
        _MaskMap("Mask (R metal, G AO, A smoothness)", 2D) = "white" {}
        _Metallic("Metallic", Range(0, 1)) = 0
        _Smoothness("Smoothness Scale", Range(0, 2)) = 1
        _OcclusionStrength("Occlusion Strength", Range(0, 1)) = 1
        _TileMeters("Wall Tile Size (m): x = along wall, y = height", Vector) = (20, 20, 0, 0)
        _FacadePhoto("Photo Facade (align rows to ground)", Float) = 1
        _GroundOffset("Ground Floor Offset (fraction of tile)", Range(0, 1)) = 0

        [Header(Roof)]
        _RoofMap("Roof Albedo", 2D) = "gray" {}
        [Normal] _RoofBumpMap("Roof Normal", 2D) = "bump" {}
        _RoofMaskMap("Roof Mask", 2D) = "white" {}
        _RoofColor("Roof Tint", Color) = (1, 1, 1, 1)
        _RoofTileMeters("Roof Tile Size (m)", Float) = 4
        _RoofBlend("Use Roof Texture On Up Faces", Float) = 1

        [Header(Storefront Ground Floor)]
        _Storefront("Storefront On Ground Floor", Float) = 0
        _StorefrontHeight("Storefront Height (m)", Float) = 4.2
        _StorefrontBase("Ground Level (world y)", Float) = 0.15
        _StorefrontColor("Storefront Frame Color", Color) = (0.12, 0.11, 0.11, 1)
        _StorefrontGlass("Storefront Glass Color", Color) = (0.10, 0.14, 0.17, 1)
        _AwningColor("Awning Band Color", Color) = (0.45, 0.08, 0.08, 1)

        [Header(Procedural Windows)]
        _ProcWindows("Procedural Window Grid", Float) = 0
        _WindowSize("Window Size (m): x width, y height", Vector) = (1.3, 1.8, 0, 0)
        _WindowSpacing("Window Spacing (m): x bay, y floor", Vector) = (3.0, 3.4, 0, 0)
        _WindowColor("Window Glass Color", Color) = (0.09, 0.12, 0.15, 1)
        _FrameColor("Window Frame Color", Color) = (0.85, 0.84, 0.80, 1)
        _ProcStart("Procedural Windows Start Height (m)", Float) = 0.9

        [Header(Glass And Night)]
        _GlassBoost("Glass Reflection Boost", Range(0, 1)) = 0
        _EmissionMap("Night Emission", 2D) = "black" {}
        [HDR] _EmissionColor("Night Emission Color", Color) = (1, 0.82, 0.55, 1)
        _EmissionFromMap("Use Emission Map", Float) = 0
        _WindowGlow("Night Glow On Dark Glass", Range(0, 4)) = 0.6
        _Cull("Cull", Float) = 2
        [HideInInspector] _WeatheringUseBounds("Weathering Use Bounds", Float) = 0
        [HideInInspector] _WeatheringMeshRoofY("Weathering Mesh Roof Y", Float) = 0
    }

    SubShader
    {
        Tags { "RenderType" = "Opaque" "RenderPipeline" = "UniversalPipeline" "Queue" = "Geometry" "UniversalMaterialType" = "Lit" }
        LOD 300

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        #include "../../Weathering/Shaders/GabagoolWeathering.hlsl"

        CBUFFER_START(UnityPerMaterial)
            float4 _BaseMap_ST;
            half4 _BaseColor;
            half _BumpScale;
            half _Metallic;
            half _Smoothness;
            half _OcclusionStrength;
            float4 _TileMeters;
            half _FacadePhoto;
            half _GroundOffset;
            half4 _RoofColor;
            float _RoofTileMeters;
            half _RoofBlend;
            half _Storefront;
            float _StorefrontHeight;
            float _StorefrontBase;
            half4 _StorefrontColor;
            half4 _StorefrontGlass;
            half4 _AwningColor;
            half _ProcWindows;
            float4 _WindowSize;
            float4 _WindowSpacing;
            half4 _WindowColor;
            half4 _FrameColor;
            float _ProcStart;
            half _GlassBoost;
            half4 _EmissionColor;
            half _EmissionFromMap;
            half _WindowGlow;
            half _Cull;
            half _WeatheringUseBounds;
            float _WeatheringMeshRoofY;
        CBUFFER_END

        float _GabagoolNight;
        float4 _GabagoolFacadeParams; // x: seed offset (m), y: storefront enable (1 default), z: ground level override if > -1000? unused
        ENDHLSL

        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode" = "UniversalForward" }
            Cull [_Cull]
            ZWrite On

            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Vert
            #pragma fragment Frag

            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile _ _ADDITIONAL_LIGHTS_VERTEX _ADDITIONAL_LIGHTS
            #pragma multi_compile_fragment _ _ADDITIONAL_LIGHT_SHADOWS
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fragment _ _SCREEN_SPACE_OCCLUSION
            #pragma multi_compile_fragment _ _REFLECTION_PROBE_BLENDING
            #pragma multi_compile_fragment _ _REFLECTION_PROBE_BOX_PROJECTION
            #pragma multi_compile _ _CLUSTER_LIGHT_LOOP
            #pragma multi_compile _ LIGHTMAP_SHADOW_MIXING
            #pragma multi_compile _ SHADOWS_SHADOWMASK
            #pragma multi_compile _ DIRLIGHTMAP_COMBINED
            #pragma multi_compile _ LIGHTMAP_ON
            #pragma multi_compile_fog
            #pragma multi_compile_instancing

            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

            TEXTURE2D(_BaseMap);        SAMPLER(sampler_BaseMap);
            TEXTURE2D(_BumpMap);        SAMPLER(sampler_BumpMap);
            TEXTURE2D(_MaskMap);        SAMPLER(sampler_MaskMap);
            TEXTURE2D(_RoofMap);        SAMPLER(sampler_RoofMap);
            TEXTURE2D(_RoofBumpMap);    SAMPLER(sampler_RoofBumpMap);
            TEXTURE2D(_RoofMaskMap);    SAMPLER(sampler_RoofMaskMap);
            TEXTURE2D(_EmissionMap);    SAMPLER(sampler_EmissionMap);

            struct Attributes
            {
                float4 positionOS : POSITION;
                float3 normalOS : NORMAL;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                float3 normalWS : TEXCOORD1;
                float fogFactor : TEXCOORD2;
                float3 seedOrigin : TEXCOORD3; // object pivot in world, used as stable per-building seed
                DECLARE_LIGHTMAP_OR_SH(staticLightmapUV, vertexSH, 4);
                UNITY_VERTEX_INPUT_INSTANCE_ID
                UNITY_VERTEX_OUTPUT_STEREO
            };

            float Hash11(float n)
            {
                return frac(sin(n * 127.1 + 311.7) * 43758.5453);
            }

            void SurfaceFrame(float3 n, out float3 t, out float3 b, out bool isRoof)
            {
                isRoof = abs(n.y) > 0.5;
                if (isRoof)
                {
                    t = float3(1, 0, 0);
                    b = float3(0, 0, 1);
                }
                else
                {
                    t = cross(float3(0, 1, 0), n);
                    t = normalize(t + float3(1e-5, 0, 0));
                    b = float3(0, 1, 0);
                }
            }

            void ComputeSurface(Varyings i, out SurfaceData sd, out InputData id)
            {
                float3 n = normalize(i.normalWS);
                float3 p = i.positionWS;
                float3 t, b;
                bool isRoof;
                SurfaceFrame(n, t, b, isRoof);

                // Stable per-building offset from the pivot position.
                float seed = Hash11(dot(floor(i.seedOrigin.xz * 4.0), float2(1.0, 157.0)));
                float seedShift = seed * 37.0;

                half3 albedo;
                half3 nTS;
                half4 mask;
                half3 emission = 0;
                half glassMask = 0;

                if (isRoof && _RoofBlend > 0.5)
                {
                    float2 uv = p.xz / max(_RoofTileMeters, 0.01);
                    albedo = SAMPLE_TEXTURE2D(_RoofMap, sampler_RoofMap, uv).rgb * _RoofColor.rgb;
                    nTS = UnpackNormalScale(SAMPLE_TEXTURE2D(_RoofBumpMap, sampler_RoofBumpMap, uv), _BumpScale);
                    mask = SAMPLE_TEXTURE2D(_RoofMaskMap, sampler_RoofMaskMap, uv);
                }
                else if (isRoof)
                {
                    float2 uv = p.xz / max(_TileMeters.x, 0.01);
                    albedo = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, uv).rgb * _BaseColor.rgb;
                    nTS = UnpackNormalScale(SAMPLE_TEXTURE2D(_BumpMap, sampler_BumpMap, uv), _BumpScale);
                    mask = SAMPLE_TEXTURE2D(_MaskMap, sampler_MaskMap, uv);
                }
                else
                {
                    float along = dot(p, t);
                    float h = p.y - _StorefrontBase;
                    float2 tile = max(_TileMeters.xy, 0.01);
                    float vOff = _FacadePhoto > 0.5 ? _GroundOffset : 0.0;
                    float2 uv = float2((along + seedShift) / tile.x, h / tile.y + vOff);
                    albedo = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, uv).rgb * _BaseColor.rgb;
                    nTS = UnpackNormalScale(SAMPLE_TEXTURE2D(_BumpMap, sampler_BumpMap, uv), _BumpScale);
                    mask = SAMPLE_TEXTURE2D(_MaskMap, sampler_MaskMap, uv);
                    half3 emisMap = SAMPLE_TEXTURE2D(_EmissionMap, sampler_EmissionMap, uv).rgb;

                    float aa = max(fwidth(along), fwidth(h)) ;

                    // Procedural window grid on plain walls.
                    if (_ProcWindows > 0.5 && h > _ProcStart)
                    {
                        float2 sp = max(_WindowSpacing.xy, 0.2);
                        float2 cell = float2(along + seedShift, h - _ProcStart) / sp;
                        float2 f = frac(cell) - 0.5;
                        float2 halfWin = saturate(_WindowSize.xy / sp) * 0.5;
                        float2 frameW = 0.08 / sp;
                        float2 d = abs(f) - halfWin;
                        float dist = max(d.x, d.y);
                        float w = 1.0 - smoothstep(-aa / sp.x, aa / sp.x, dist);
                        float2 df = abs(f) - (halfWin + frameW);
                        float fr = 1.0 - smoothstep(-aa / sp.x, aa / sp.x, max(df.x, df.y));
                        float fade = saturate(1.0 - aa * 1.5);
                        albedo = lerp(albedo, _FrameColor.rgb, fr * fade);
                        albedo = lerp(albedo, _WindowColor.rgb, w * fade);
                        nTS = lerp(nTS, half3(0, 0, 1), fr * fade);
                        mask.a = lerp(mask.a, 0.9, w * fade);
                        mask.r = lerp(mask.r, 0.6, w * fade);
                        float lit = step(0.55, Hash11(floor(cell.x) * 7.0 + floor(cell.y) * 131.0 + seed * 50.0));
                        emission += w * fade * lit * _WindowGlow * _EmissionColor.rgb;
                        glassMask = max(glassMask, w);
                    }

                    // Night glow from photo facades: glassy (smooth) and dark texels light up, some windows stay dark.
                    if (_FacadePhoto > 0.5)
                    {
                        float lum = dot(albedo, half3(0.299, 0.587, 0.114));
                        float glassy = smoothstep(0.45, 0.8, mask.a) * (1.0 - smoothstep(0.12, 0.35, lum));
                        float2 cellId = floor(uv * float2(12.0, 12.0));
                        float lit = step(0.45, Hash11(cellId.x * 3.1 + cellId.y * 71.3 + seed * 17.0));
                        emission += glassy * lit * _WindowGlow * _EmissionColor.rgb;
                        emission += emisMap * _EmissionFromMap * _EmissionColor.rgb;
                        glassMask = max(glassMask, glassy);
                    }

                    // Dim upper windows to a soft, warm interior glow.
                    emission *= half3(0.58, 0.46, 0.32);

                    // Ground floor storefront band.
                    if (_Storefront > 0.5 && h < _StorefrontHeight && h > -0.5)
                    {
                        float top = _StorefrontHeight;
                        float band = smoothstep(top + aa, top - aa, h);
                        float kick = smoothstep(0.45 + aa, 0.45 - aa, h);           // base kick plate
                        float awningTop = top;
                        float awning = smoothstep(top - 0.7 - aa, top - 0.7 + aa, h) * band; // top 0.7 m band
                        float bay = 2.4;
                        float u = along + seedShift * 0.3;
                        float fb = frac(u / bay);
                        float mull = smoothstep(0.06 + aa / bay, 0.06 - aa / bay, min(fb, 1.0 - fb));
                        float fade = saturate(1.0 - aa * 1.5);
                        half3 shop = _StorefrontGlass.rgb;
                        // subtle vertical gradient on the glass
                        shop *= lerp(0.8, 1.15, saturate((h - 0.45) / max(top - 1.2, 0.1)));
                        half3 sf = lerp(shop, _StorefrontColor.rgb, mull * fade);
                        sf = lerp(sf, _StorefrontColor.rgb, kick);
                        // awning stripes
                        float stripe = step(0.5, frac(u / 0.6));
                        half3 awn = lerp(_AwningColor.rgb, _AwningColor.rgb * 0.35 + 0.6, stripe);
                        sf = lerp(sf, awn, awning);
                        albedo = lerp(albedo, sf, band);
                        nTS = lerp(nTS, half3(0, 0, 1), band);
                        half glassPart = band * (1 - mull) * (1 - kick) * (1 - awning);
                        mask.a = lerp(mask.a, 0.92, glassPart);
                        mask.r = lerp(mask.r, 0.5, glassPart);
                        mask.a = lerp(mask.a, 0.3, band * (1 - glassPart));
                        // Replace (rather than add to) the wall glow behind the shop front.
                        float shopId = floor(u / (bay * 2.0));
                        float shopVariation = lerp(0.75, 1.0, Hash11(shopId * 1.37 + seed * 31.0));
                        float shopHeight = saturate((h - 0.45) / max(top - 1.15, 0.1));
                        half3 shopWarm = half3(1.0, 0.60, 0.28);
                        half3 shopGlow = glassPart * shopWarm * lerp(0.14, 0.24, shopHeight) * shopVariation;
                        emission = lerp(emission, shopGlow, band);
                        glassMask = max(glassMask, glassPart);
                    }
                }

                half metallic = saturate(_Metallic);
                half occlusion = lerp(1.0, mask.g, _OcclusionStrength);
                half smoothness = saturate(mask.a * _Smoothness * 0.6 + _GlassBoost * glassMask * 0.5);
                GabagoolApplyWeathering(p, n, _WeatheringUseBounds, _WeatheringMeshRoofY, albedo, occlusion, smoothness);

                float3 normalWS = normalize(t * nTS.x + b * nTS.y + n * nTS.z);
                if (isRoof && n.y < 0) normalWS = n; // undersides stay flat

                SurfaceData surf = (SurfaceData)0;
                surf.albedo = albedo;
                surf.metallic = metallic;
                surf.specular = 0;
                surf.smoothness = smoothness;
                surf.normalTS = half3(0, 0, 1);
                surf.emission = emission * saturate(_GabagoolNight);
                surf.occlusion = occlusion;
                surf.alpha = 1;
                surf.clearCoatMask = 0;
                surf.clearCoatSmoothness = 1;
                sd = surf;

                InputData inp = (InputData)0;
                inp.positionWS = p;
                inp.normalWS = normalWS;
                inp.viewDirectionWS = GetWorldSpaceNormalizeViewDir(p);
                #if defined(_MAIN_LIGHT_SHADOWS_SCREEN)
                    inp.shadowCoord = ComputeScreenPos(i.positionCS);
                #else
                    inp.shadowCoord = TransformWorldToShadowCoord(p);
                #endif
                inp.fogCoord = InitializeInputDataFog(float4(p, 1.0), i.fogFactor);
                inp.vertexLighting = 0;
                inp.bakedGI = SAMPLE_GI(i.staticLightmapUV, i.vertexSH, normalWS);
                inp.normalizedScreenSpaceUV = GetNormalizedScreenSpaceUV(i.positionCS);
                inp.shadowMask = SAMPLE_SHADOWMASK(i.staticLightmapUV);
                id = inp;

            }

            Varyings Vert(Attributes input)
            {
                Varyings o = (Varyings)0;
                UNITY_SETUP_INSTANCE_ID(input);
                UNITY_TRANSFER_INSTANCE_ID(input, o);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                VertexPositionInputs p = GetVertexPositionInputs(input.positionOS.xyz);
                o.positionCS = p.positionCS;
                o.positionWS = p.positionWS;
                o.normalWS = TransformObjectToWorldNormal(input.normalOS);
                o.fogFactor = ComputeFogFactor(p.positionCS.z);
                o.seedOrigin = TransformObjectToWorld(float3(0, 0, 0));
                OUTPUT_LIGHTMAP_UV(float2(0, 0), unity_LightmapST, o.staticLightmapUV);
                OUTPUT_SH(o.normalWS, o.vertexSH);
                return o;
            }

            // Builds the wall-aligned frame for a surface.
            half4 Frag(Varyings i) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(i);
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);

                UNITY_SETUP_INSTANCE_ID(i);
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);
                SurfaceData sd; InputData id;
                ComputeSurface(i, sd, id);
                half4 color = UniversalFragmentPBR(id, sd);
                color.rgb = MixFog(color.rgb, id.fogCoord);
                return color;
            }
            ENDHLSL
        }

        Pass
        {
            Name "GBuffer"
            Tags { "LightMode" = "UniversalGBuffer" }
            Cull [_Cull]
            ZWrite On

            HLSLPROGRAM
            #pragma target 4.5
            #pragma exclude_renderers gles3 glcore
            #pragma vertex Vert
            #pragma fragment FragGBuffer

            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile _ _ADDITIONAL_LIGHTS_VERTEX _ADDITIONAL_LIGHTS
            #pragma multi_compile_fragment _ _ADDITIONAL_LIGHT_SHADOWS
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fragment _ _SCREEN_SPACE_OCCLUSION
            #pragma multi_compile_fragment _ _REFLECTION_PROBE_BLENDING
            #pragma multi_compile_fragment _ _REFLECTION_PROBE_BOX_PROJECTION
            #pragma multi_compile _ _CLUSTER_LIGHT_LOOP
            #pragma multi_compile _ LIGHTMAP_SHADOW_MIXING
            #pragma multi_compile _ SHADOWS_SHADOWMASK
            #pragma multi_compile _ DIRLIGHTMAP_COMBINED
            #pragma multi_compile _ LIGHTMAP_ON
            #pragma multi_compile_fragment _ _GBUFFER_NORMALS_OCT
            #pragma multi_compile_fragment _ _RENDER_PASS_ENABLED
            #pragma multi_compile_instancing

            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/UnityGBuffer.hlsl"

            TEXTURE2D(_BaseMap);        SAMPLER(sampler_BaseMap);
            TEXTURE2D(_BumpMap);        SAMPLER(sampler_BumpMap);
            TEXTURE2D(_MaskMap);        SAMPLER(sampler_MaskMap);
            TEXTURE2D(_RoofMap);        SAMPLER(sampler_RoofMap);
            TEXTURE2D(_RoofBumpMap);    SAMPLER(sampler_RoofBumpMap);
            TEXTURE2D(_RoofMaskMap);    SAMPLER(sampler_RoofMaskMap);
            TEXTURE2D(_EmissionMap);    SAMPLER(sampler_EmissionMap);

            struct Attributes
            {
                float4 positionOS : POSITION;
                float3 normalOS : NORMAL;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                float3 normalWS : TEXCOORD1;
                float fogFactor : TEXCOORD2;
                float3 seedOrigin : TEXCOORD3; // object pivot in world, used as stable per-building seed
                DECLARE_LIGHTMAP_OR_SH(staticLightmapUV, vertexSH, 4);
                UNITY_VERTEX_INPUT_INSTANCE_ID
                UNITY_VERTEX_OUTPUT_STEREO
            };

            float Hash11(float n)
            {
                return frac(sin(n * 127.1 + 311.7) * 43758.5453);
            }

            void SurfaceFrame(float3 n, out float3 t, out float3 b, out bool isRoof)
            {
                isRoof = abs(n.y) > 0.5;
                if (isRoof)
                {
                    t = float3(1, 0, 0);
                    b = float3(0, 0, 1);
                }
                else
                {
                    t = cross(float3(0, 1, 0), n);
                    t = normalize(t + float3(1e-5, 0, 0));
                    b = float3(0, 1, 0);
                }
            }

            void ComputeSurface(Varyings i, out SurfaceData sd, out InputData id)
            {
                float3 n = normalize(i.normalWS);
                float3 p = i.positionWS;
                float3 t, b;
                bool isRoof;
                SurfaceFrame(n, t, b, isRoof);

                // Stable per-building offset from the pivot position.
                float seed = Hash11(dot(floor(i.seedOrigin.xz * 4.0), float2(1.0, 157.0)));
                float seedShift = seed * 37.0;

                half3 albedo;
                half3 nTS;
                half4 mask;
                half3 emission = 0;
                half glassMask = 0;

                if (isRoof && _RoofBlend > 0.5)
                {
                    float2 uv = p.xz / max(_RoofTileMeters, 0.01);
                    albedo = SAMPLE_TEXTURE2D(_RoofMap, sampler_RoofMap, uv).rgb * _RoofColor.rgb;
                    nTS = UnpackNormalScale(SAMPLE_TEXTURE2D(_RoofBumpMap, sampler_RoofBumpMap, uv), _BumpScale);
                    mask = SAMPLE_TEXTURE2D(_RoofMaskMap, sampler_RoofMaskMap, uv);
                }
                else if (isRoof)
                {
                    float2 uv = p.xz / max(_TileMeters.x, 0.01);
                    albedo = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, uv).rgb * _BaseColor.rgb;
                    nTS = UnpackNormalScale(SAMPLE_TEXTURE2D(_BumpMap, sampler_BumpMap, uv), _BumpScale);
                    mask = SAMPLE_TEXTURE2D(_MaskMap, sampler_MaskMap, uv);
                }
                else
                {
                    float along = dot(p, t);
                    float h = p.y - _StorefrontBase;
                    float2 tile = max(_TileMeters.xy, 0.01);
                    float vOff = _FacadePhoto > 0.5 ? _GroundOffset : 0.0;
                    float2 uv = float2((along + seedShift) / tile.x, h / tile.y + vOff);
                    albedo = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, uv).rgb * _BaseColor.rgb;
                    nTS = UnpackNormalScale(SAMPLE_TEXTURE2D(_BumpMap, sampler_BumpMap, uv), _BumpScale);
                    mask = SAMPLE_TEXTURE2D(_MaskMap, sampler_MaskMap, uv);
                    half3 emisMap = SAMPLE_TEXTURE2D(_EmissionMap, sampler_EmissionMap, uv).rgb;

                    float aa = max(fwidth(along), fwidth(h)) ;

                    // Procedural window grid on plain walls.
                    if (_ProcWindows > 0.5 && h > _ProcStart)
                    {
                        float2 sp = max(_WindowSpacing.xy, 0.2);
                        float2 cell = float2(along + seedShift, h - _ProcStart) / sp;
                        float2 f = frac(cell) - 0.5;
                        float2 halfWin = saturate(_WindowSize.xy / sp) * 0.5;
                        float2 frameW = 0.08 / sp;
                        float2 d = abs(f) - halfWin;
                        float dist = max(d.x, d.y);
                        float w = 1.0 - smoothstep(-aa / sp.x, aa / sp.x, dist);
                        float2 df = abs(f) - (halfWin + frameW);
                        float fr = 1.0 - smoothstep(-aa / sp.x, aa / sp.x, max(df.x, df.y));
                        float fade = saturate(1.0 - aa * 1.5);
                        albedo = lerp(albedo, _FrameColor.rgb, fr * fade);
                        albedo = lerp(albedo, _WindowColor.rgb, w * fade);
                        nTS = lerp(nTS, half3(0, 0, 1), fr * fade);
                        mask.a = lerp(mask.a, 0.9, w * fade);
                        mask.r = lerp(mask.r, 0.6, w * fade);
                        float lit = step(0.55, Hash11(floor(cell.x) * 7.0 + floor(cell.y) * 131.0 + seed * 50.0));
                        emission += w * fade * lit * _WindowGlow * _EmissionColor.rgb;
                        glassMask = max(glassMask, w);
                    }

                    // Night glow from photo facades: glassy (smooth) and dark texels light up, some windows stay dark.
                    if (_FacadePhoto > 0.5)
                    {
                        float lum = dot(albedo, half3(0.299, 0.587, 0.114));
                        float glassy = smoothstep(0.45, 0.8, mask.a) * (1.0 - smoothstep(0.12, 0.35, lum));
                        float2 cellId = floor(uv * float2(12.0, 12.0));
                        float lit = step(0.45, Hash11(cellId.x * 3.1 + cellId.y * 71.3 + seed * 17.0));
                        emission += glassy * lit * _WindowGlow * _EmissionColor.rgb;
                        emission += emisMap * _EmissionFromMap * _EmissionColor.rgb;
                        glassMask = max(glassMask, glassy);
                    }

                    // Dim upper windows to a soft, warm interior glow.
                    emission *= half3(0.58, 0.46, 0.32);

                    // Ground floor storefront band.
                    if (_Storefront > 0.5 && h < _StorefrontHeight && h > -0.5)
                    {
                        float top = _StorefrontHeight;
                        float band = smoothstep(top + aa, top - aa, h);
                        float kick = smoothstep(0.45 + aa, 0.45 - aa, h);           // base kick plate
                        float awningTop = top;
                        float awning = smoothstep(top - 0.7 - aa, top - 0.7 + aa, h) * band; // top 0.7 m band
                        float bay = 2.4;
                        float u = along + seedShift * 0.3;
                        float fb = frac(u / bay);
                        float mull = smoothstep(0.06 + aa / bay, 0.06 - aa / bay, min(fb, 1.0 - fb));
                        float fade = saturate(1.0 - aa * 1.5);
                        half3 shop = _StorefrontGlass.rgb;
                        // subtle vertical gradient on the glass
                        shop *= lerp(0.8, 1.15, saturate((h - 0.45) / max(top - 1.2, 0.1)));
                        half3 sf = lerp(shop, _StorefrontColor.rgb, mull * fade);
                        sf = lerp(sf, _StorefrontColor.rgb, kick);
                        // awning stripes
                        float stripe = step(0.5, frac(u / 0.6));
                        half3 awn = lerp(_AwningColor.rgb, _AwningColor.rgb * 0.35 + 0.6, stripe);
                        sf = lerp(sf, awn, awning);
                        albedo = lerp(albedo, sf, band);
                        nTS = lerp(nTS, half3(0, 0, 1), band);
                        half glassPart = band * (1 - mull) * (1 - kick) * (1 - awning);
                        mask.a = lerp(mask.a, 0.92, glassPart);
                        mask.r = lerp(mask.r, 0.5, glassPart);
                        mask.a = lerp(mask.a, 0.3, band * (1 - glassPart));
                        // Replace (rather than add to) the wall glow behind the shop front.
                        float shopId = floor(u / (bay * 2.0));
                        float shopVariation = lerp(0.75, 1.0, Hash11(shopId * 1.37 + seed * 31.0));
                        float shopHeight = saturate((h - 0.45) / max(top - 1.15, 0.1));
                        half3 shopWarm = half3(1.0, 0.60, 0.28);
                        half3 shopGlow = glassPart * shopWarm * lerp(0.14, 0.24, shopHeight) * shopVariation;
                        emission = lerp(emission, shopGlow, band);
                        glassMask = max(glassMask, glassPart);
                    }
                }

                half metallic = saturate(_Metallic);
                half occlusion = lerp(1.0, mask.g, _OcclusionStrength);
                half smoothness = saturate(mask.a * _Smoothness * 0.6 + _GlassBoost * glassMask * 0.5);
                GabagoolApplyWeathering(p, n, _WeatheringUseBounds, _WeatheringMeshRoofY, albedo, occlusion, smoothness);

                float3 normalWS = normalize(t * nTS.x + b * nTS.y + n * nTS.z);
                if (isRoof && n.y < 0) normalWS = n; // undersides stay flat

                SurfaceData surf = (SurfaceData)0;
                surf.albedo = albedo;
                surf.metallic = metallic;
                surf.specular = 0;
                surf.smoothness = smoothness;
                surf.normalTS = half3(0, 0, 1);
                surf.emission = emission * saturate(_GabagoolNight);
                surf.occlusion = occlusion;
                surf.alpha = 1;
                surf.clearCoatMask = 0;
                surf.clearCoatSmoothness = 1;
                sd = surf;

                InputData inp = (InputData)0;
                inp.positionWS = p;
                inp.normalWS = normalWS;
                inp.viewDirectionWS = GetWorldSpaceNormalizeViewDir(p);
                #if defined(_MAIN_LIGHT_SHADOWS_SCREEN)
                    inp.shadowCoord = ComputeScreenPos(i.positionCS);
                #else
                    inp.shadowCoord = TransformWorldToShadowCoord(p);
                #endif
                inp.fogCoord = InitializeInputDataFog(float4(p, 1.0), i.fogFactor);
                inp.vertexLighting = 0;
                inp.bakedGI = SAMPLE_GI(i.staticLightmapUV, i.vertexSH, normalWS);
                inp.normalizedScreenSpaceUV = GetNormalizedScreenSpaceUV(i.positionCS);
                inp.shadowMask = SAMPLE_SHADOWMASK(i.staticLightmapUV);
                id = inp;

            }

            Varyings Vert(Attributes input)
            {
                Varyings o = (Varyings)0;
                UNITY_SETUP_INSTANCE_ID(input);
                UNITY_TRANSFER_INSTANCE_ID(input, o);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                VertexPositionInputs p = GetVertexPositionInputs(input.positionOS.xyz);
                o.positionCS = p.positionCS;
                o.positionWS = p.positionWS;
                o.normalWS = TransformObjectToWorldNormal(input.normalOS);
                o.fogFactor = ComputeFogFactor(p.positionCS.z);
                o.seedOrigin = TransformObjectToWorld(float3(0, 0, 0));
                OUTPUT_LIGHTMAP_UV(float2(0, 0), unity_LightmapST, o.staticLightmapUV);
                OUTPUT_SH(o.normalWS, o.vertexSH);
                return o;
            }

            // Builds the wall-aligned frame for a surface.
            FragmentOutput FragGBuffer(Varyings i)
            {
                UNITY_SETUP_INSTANCE_ID(i);
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);

                UNITY_SETUP_INSTANCE_ID(i);
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);
                SurfaceData sd; InputData id;
                ComputeSurface(i, sd, id);
                BRDFData brdf;
                InitializeBRDFData(sd.albedo, sd.metallic, sd.specular, sd.smoothness, sd.alpha, brdf);

                // Unity 6 deferred stores indirect lighting plus emission in the lighting buffer,
                // so compute global illumination here the same way URP Lit does.
                Light mainLight = GetMainLight(id.shadowCoord, id.positionWS, id.shadowMask, true, false);
                MixRealtimeAndBakedGI(mainLight, id.normalWS, id.bakedGI);
                half3 gi = GlobalIllumination(brdf, (BRDFData)0, 0,
                                             id.bakedGI, sd.occlusion, id.positionWS,
                                             id.normalWS, id.viewDirectionWS, id.normalizedScreenSpaceUV,
                                             false, true);
                half3 gbufferLighting = sd.emission + gi;
                return PackGBuffersBRDFData(brdf, id, sd.smoothness, gbufferLighting, sd.occlusion, true, false, true);
            }
            ENDHLSL
        }

        Pass
        {
            Name "ShadowCaster"
            Tags { "LightMode" = "ShadowCaster" }
            ZWrite On
            ZTest LEqual
            ColorMask 0
            Cull [_Cull]

            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex ShadowVert
            #pragma fragment ShadowFrag
            #pragma multi_compile_instancing
            #pragma multi_compile_vertex _ _CASTING_PUNCTUAL_LIGHT_SHADOW

            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Shadows.hlsl"

            float3 _LightDirection;
            float3 _LightPosition;

            struct A { float4 positionOS : POSITION; float3 normalOS : NORMAL; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct V { float4 positionCS : SV_POSITION; UNITY_VERTEX_INPUT_INSTANCE_ID };

            V ShadowVert(A input)
            {
                V o;
                UNITY_SETUP_INSTANCE_ID(input);
                UNITY_TRANSFER_INSTANCE_ID(input, o);
                float3 ws = TransformObjectToWorld(input.positionOS.xyz);
                float3 ns = TransformObjectToWorldNormal(input.normalOS);
                #if _CASTING_PUNCTUAL_LIGHT_SHADOW
                    float3 ld = normalize(_LightPosition - ws);
                #else
                    float3 ld = _LightDirection;
                #endif
                float4 cs = TransformWorldToHClip(ApplyShadowBias(ws, ns, ld));
                #if UNITY_REVERSED_Z
                    cs.z = min(cs.z, UNITY_NEAR_CLIP_VALUE);
                #else
                    cs.z = max(cs.z, UNITY_NEAR_CLIP_VALUE);
                #endif
                o.positionCS = cs;
                return o;
            }

            half4 ShadowFrag(V i) : SV_Target { return 0; }
            ENDHLSL
        }

        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode" = "DepthOnly" }
            ZWrite On
            ColorMask R
            Cull [_Cull]

            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex DepthVert
            #pragma fragment DepthFrag
            #pragma multi_compile_instancing

            struct A { float4 positionOS : POSITION; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct V { float4 positionCS : SV_POSITION; UNITY_VERTEX_INPUT_INSTANCE_ID };

            V DepthVert(A i)
            {
                V o;
                UNITY_SETUP_INSTANCE_ID(i);
                UNITY_TRANSFER_INSTANCE_ID(i, o);
                o.positionCS = TransformObjectToHClip(i.positionOS.xyz);
                return o;
            }
            half4 DepthFrag(V i) : SV_Target { return 0; }
            ENDHLSL
        }

        Pass
        {
            Name "DepthNormals"
            Tags { "LightMode" = "DepthNormals" }
            ZWrite On
            Cull [_Cull]

            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex DNVert
            #pragma fragment DNFrag
            #pragma multi_compile_instancing

            struct A { float4 positionOS : POSITION; float3 normalOS : NORMAL; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct V { float4 positionCS : SV_POSITION; float3 normalWS : TEXCOORD0; UNITY_VERTEX_INPUT_INSTANCE_ID };

            V DNVert(A i)
            {
                V o;
                UNITY_SETUP_INSTANCE_ID(i);
                UNITY_TRANSFER_INSTANCE_ID(i, o);
                o.positionCS = TransformObjectToHClip(i.positionOS.xyz);
                o.normalWS = TransformObjectToWorldNormal(i.normalOS);
                return o;
            }
            half4 DNFrag(V i) : SV_Target { return half4(normalize(i.normalWS), 0); }
            ENDHLSL
        }
    }
    FallBack "Universal Render Pipeline/Lit"
}
