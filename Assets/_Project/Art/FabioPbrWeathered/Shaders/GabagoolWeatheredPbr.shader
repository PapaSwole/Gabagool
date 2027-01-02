// World-space weathered PBR for Vegas buildings and roads (URP 17).
// Shared tiling maps, GPU instancing, no per-building unique textures.
Shader "Gabagool/Weathered PBR"
{
    Properties
    {
        [MainTexture] _BaseMap("Albedo", 2D) = "white" {}
        [MainColor] _BaseColor("Tint", Color) = (1, 1, 1, 1)
        [Normal] _BumpMap("Normal", 2D) = "bump" {}
        _BumpScale("Normal Scale", Range(0, 2)) = 1.15
        _MaskMap("Mask (R metal, A smoothness)", 2D) = "white" {}
        _Cc0Albedo("CC0 Albedo", 2D) = "white" {}
        [Normal] _Cc0BumpMap("CC0 Normal", 2D) = "bump" {}
        _Cc0MaskMap("CC0 Mask (R metal, G AO, A smoothness)", 2D) = "white" {}
        _Cc0Blend("CC0 Blend", Range(0, 1)) = 0
        _Metallic("Metallic Scale", Range(0, 1)) = 0
        _Smoothness("Smoothness Scale", Range(0, 2)) = 1
        _TileMeters("Tile Size (m)", Float) = 2.4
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
            half _Cc0Blend;
            float _TileMeters;
            half _Cull;
            half _WeatheringUseBounds;
            float _WeatheringMeshRoofY;
        CBUFFER_END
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

            TEXTURE2D(_BaseMap); SAMPLER(sampler_BaseMap);
            TEXTURE2D(_BumpMap); SAMPLER(sampler_BumpMap);
            TEXTURE2D(_MaskMap); SAMPLER(sampler_MaskMap);
            TEXTURE2D(_Cc0Albedo); SAMPLER(sampler_Cc0Albedo);
            TEXTURE2D(_Cc0BumpMap); SAMPLER(sampler_Cc0BumpMap);
            TEXTURE2D(_Cc0MaskMap); SAMPLER(sampler_Cc0MaskMap);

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
                DECLARE_LIGHTMAP_OR_SH(staticLightmapUV, vertexSH, 3);
                UNITY_VERTEX_INPUT_INSTANCE_ID
                UNITY_VERTEX_OUTPUT_STEREO
            };

            void SurfaceFrame(float3 n, out float3 t, out float3 b, out float2 uv)
            {
                float3 an = abs(n);
                if (an.y >= an.x && an.y >= an.z)
                {
                    t = float3(1, 0, 0);
                    b = float3(0, 0, 1);
                }
                else if (an.x >= an.z)
                {
                    t = float3(0, 0, n.x >= 0 ? -1 : 1);
                    b = float3(0, 1, 0);
                }
                else
                {
                    t = float3(n.z >= 0 ? 1 : -1, 0, 0);
                    b = float3(0, 1, 0);
                }
                uv = float2(0, 0);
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
                OUTPUT_LIGHTMAP_UV(float2(0, 0), unity_LightmapST, o.staticLightmapUV);
                OUTPUT_SH(o.normalWS, o.vertexSH);
                return o;
            }

            half4 Frag(Varyings i) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(i);
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);
                float3 n = normalize(i.normalWS);
                float3 t, b;
                float2 unused;
                SurfaceFrame(n, t, b, unused);
                float tile = max(_TileMeters, 0.05);
                float2 uv = float2(dot(i.positionWS, t), dot(i.positionWS, b)) / tile;
                half3 albedo = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, uv).rgb * _BaseColor.rgb;
                half3 nTS = UnpackNormalScale(SAMPLE_TEXTURE2D(_BumpMap, sampler_BumpMap, uv), _BumpScale);
                half4 mask = SAMPLE_TEXTURE2D(_MaskMap, sampler_MaskMap, uv);
                half occlusion = 1;
                half cc0 = saturate(_Cc0Blend);
                if (cc0 > 0.001h)
                {
                    half3 cc0Albedo = SAMPLE_TEXTURE2D(_Cc0Albedo, sampler_Cc0Albedo, uv).rgb * _BaseColor.rgb;
                    half3 cc0Normal = UnpackNormalScale(SAMPLE_TEXTURE2D(_Cc0BumpMap, sampler_Cc0BumpMap, uv), _BumpScale);
                    half4 cc0Mask = SAMPLE_TEXTURE2D(_Cc0MaskMap, sampler_Cc0MaskMap, uv);
                    albedo = lerp(albedo, cc0Albedo, cc0);
                    nTS = normalize(lerp(nTS, cc0Normal, cc0));
                    mask = lerp(mask, cc0Mask, cc0);
                    occlusion = lerp(1, cc0Mask.g, cc0);
                }
                float3 normalWS = normalize(t * nTS.x + b * nTS.y + n * nTS.z);
                half smoothness = saturate(mask.a * _Smoothness);
                GabagoolApplyWeathering(i.positionWS, n, _WeatheringUseBounds, _WeatheringMeshRoofY, albedo, occlusion, smoothness);

                SurfaceData surf = (SurfaceData)0;
                surf.albedo = albedo;
                surf.metallic = saturate(mask.r * _Metallic);
                surf.specular = 0;
                surf.smoothness = smoothness;
                surf.normalTS = half3(0, 0, 1);
                surf.emission = 0;
                surf.occlusion = occlusion;
                surf.alpha = 1;
                surf.clearCoatMask = 0;
                surf.clearCoatSmoothness = 1;

                InputData inp = (InputData)0;
                inp.positionWS = i.positionWS;
                inp.normalWS = normalWS;
                inp.viewDirectionWS = GetWorldSpaceNormalizeViewDir(i.positionWS);
                #if defined(_MAIN_LIGHT_SHADOWS_SCREEN)
                    inp.shadowCoord = ComputeScreenPos(i.positionCS);
                #else
                    inp.shadowCoord = TransformWorldToShadowCoord(i.positionWS);
                #endif
                inp.fogCoord = InitializeInputDataFog(float4(i.positionWS, 1.0), i.fogFactor);
                inp.vertexLighting = 0;
                inp.bakedGI = SAMPLE_GI(i.staticLightmapUV, i.vertexSH, normalWS);
                inp.normalizedScreenSpaceUV = GetNormalizedScreenSpaceUV(i.positionCS);
                inp.shadowMask = SAMPLE_SHADOWMASK(i.staticLightmapUV);

                half4 color = UniversalFragmentPBR(inp, surf);
                color.rgb = MixFog(color.rgb, inp.fogCoord);
                return color;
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

            struct Attributes
            {
                float4 positionOS : POSITION;
                float3 normalOS : NORMAL;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };

            float4 GetShadowPositionHClip(Attributes input)
            {
                float3 positionWS = TransformObjectToWorld(input.positionOS.xyz);
                float3 normalWS = TransformObjectToWorldNormal(input.normalOS);
                #if _CASTING_PUNCTUAL_LIGHT_SHADOW
                    float3 lightDirectionWS = normalize(_LightPosition - positionWS);
                #else
                    float3 lightDirectionWS = _LightDirection;
                #endif
                float4 positionCS = TransformWorldToHClip(ApplyShadowBias(positionWS, normalWS, lightDirectionWS));
                #if UNITY_REVERSED_Z
                    positionCS.z = min(positionCS.z, UNITY_NEAR_CLIP_VALUE);
                #else
                    positionCS.z = max(positionCS.z, UNITY_NEAR_CLIP_VALUE);
                #endif
                return positionCS;
            }

            Varyings ShadowVert(Attributes input)
            {
                Varyings o;
                UNITY_SETUP_INSTANCE_ID(input);
                UNITY_TRANSFER_INSTANCE_ID(input, o);
                o.positionCS = GetShadowPositionHClip(input);
                return o;
            }

            half4 ShadowFrag(Varyings i) : SV_Target
            {
                return 0;
            }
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

            struct Attributes
            {
                float4 positionOS : POSITION;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };

            Varyings DepthVert(Attributes input)
            {
                Varyings o;
                UNITY_SETUP_INSTANCE_ID(input);
                UNITY_TRANSFER_INSTANCE_ID(input, o);
                o.positionCS = TransformObjectToHClip(input.positionOS.xyz);
                return o;
            }

            half DepthFrag(Varyings i) : SV_Target
            {
                return i.positionCS.z;
            }
            ENDHLSL
        }
    }
    FallBack "Hidden/Universal Render Pipeline/FallbackError"
}
