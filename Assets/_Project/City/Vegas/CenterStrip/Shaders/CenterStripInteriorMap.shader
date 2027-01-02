// Upper-floor window interior mapping for the Center Strip.
// View rays enter a virtual room so windows are not black voids.
Shader "Gabagool/CenterStrip Interior Map"
{
    Properties
    {
        _RoomMap("Room Atlas", 2D) = "white" {}
        _RoomTint("Room Tint", Color) = (1, 0.94, 0.86, 1)
        _GlassTint("Glass Tint", Color) = (0.55, 0.68, 0.74, 1)
        _RoomDepth("Room Depth", Range(0.4, 4)) = 1.8
        _Rooms("Rooms Across Atlas", Float) = 2
        _NightGlow("Night Glow", Range(0, 2)) = 0.35
        _Smoothness("Smoothness", Range(0, 1)) = 0.92
    }

    SubShader
    {
        Tags { "RenderType" = "Opaque" "RenderPipeline" = "UniversalPipeline" "Queue" = "Geometry" }
        Pass
        {
            Name "Forward"
            Tags { "LightMode" = "UniversalForward" }
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

            TEXTURE2D(_RoomMap);
            SAMPLER(sampler_RoomMap);

            CBUFFER_START(UnityPerMaterial)
                float4 _RoomMap_ST;
                float4 _RoomTint;
                float4 _GlassTint;
                float _RoomDepth;
                float _Rooms;
                float _NightGlow;
                float _Smoothness;
            CBUFFER_END

            struct Attr
            {
                float4 positionOS : POSITION;
                float3 normalOS : NORMAL;
                float2 uv : TEXCOORD0;
            };

            struct Vary
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                float3 normalWS : TEXCOORD1;
                float2 uv : TEXCOORD2;
                float fog : TEXCOORD3;
            };

            Vary vert(Attr v)
            {
                Vary o;
                VertexPositionInputs pos = GetVertexPositionInputs(v.positionOS.xyz);
                o.positionCS = pos.positionCS;
                o.positionWS = pos.positionWS;
                o.normalWS = TransformObjectToWorldNormal(v.normalOS);
                o.uv = v.uv;
                o.fog = ComputeFogFactor(pos.positionCS.z);
                return o;
            }

            half4 frag(Vary i) : SV_Target
            {
                float3 n = normalize(i.normalWS);
                float3 view = normalize(GetWorldSpaceViewDir(i.positionWS));
                // Tangent frame from the window normal.
                float3 up = abs(n.y) > 0.95 ? float3(0, 0, 1) : float3(0, 1, 0);
                float3 t = normalize(cross(up, n));
                float3 b = cross(n, t);
                float3 v = float3(dot(view, t), dot(view, b), max(0.08, dot(view, n)));
                // March the view ray to the back wall of a unit room.
                float depth = _RoomDepth;
                float2 hit = float2(v.x, v.y) / v.z * depth;
                float2 roomUV = frac(i.uv * 0.35 + hit * 0.15 + 0.5);
                float roomIndex = floor(frac(i.positionWS.x * 0.07 + i.positionWS.z * 0.05) * _Rooms);
                roomUV.x = (roomUV.x + roomIndex) / _Rooms;
                half3 room = SAMPLE_TEXTURE2D(_RoomMap, sampler_RoomMap, roomUV).rgb * _RoomTint.rgb;
                // Side walls darken toward the frame so the opening reads as a recess.
                float edge = saturate(min(min(i.uv.x, 1 - i.uv.x), min(i.uv.y, 1 - i.uv.y)) * 8.0);
                room *= lerp(0.45, 1.0, edge);
                Light light = GetMainLight();
                half ndotl = saturate(dot(n, light.direction));
                half3 lit = room * (0.35 + 0.65 * ndotl) * light.color;
                lit += room * _NightGlow;
                // Glass reflection tint.
                half fresnel = pow(1.0 - saturate(dot(n, view)), 3.0) * _Smoothness;
                half3 col = lerp(lit, _GlassTint.rgb, fresnel * 0.55);
                col = MixFog(col, i.fog);
                return half4(col, 1);
            }
            ENDHLSL
        }
    }
    FallBack Off
}
