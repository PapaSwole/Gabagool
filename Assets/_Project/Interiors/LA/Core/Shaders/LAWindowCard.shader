Shader "Gabagool/LA Window Card"
{
    Properties
    {
        _BaseColor("Tint", Color) = (0.72, 0.68, 0.60, 1)
        _Warm("Warm Interior", Color) = (1.0, 0.82, 0.55, 1)
        _Cool("Cool Glass", Color) = (0.45, 0.62, 0.78, 1)
        _Depth("Parallax Depth", Range(0.2, 2.5)) = 1.1
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "Queue"="Geometry" "RenderPipeline"="UniversalPipeline" }
        Pass
        {
            Name "Forward"
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            CBUFFER_START(UnityPerMaterial)
                half4 _BaseColor;
                half4 _Warm;
                half4 _Cool;
                half _Depth;
            CBUFFER_END

            struct Attr { float4 positionOS : POSITION; float2 uv : TEXCOORD0; };
            struct V2F { float4 positionCS : SV_POSITION; float2 uv : TEXCOORD0; float3 viewOS : TEXCOORD1; };

            V2F Vert(Attr v)
            {
                V2F o;
                o.positionCS = TransformObjectToHClip(v.positionOS.xyz);
                o.uv = v.uv;
                float3 world = TransformObjectToWorld(v.positionOS.xyz);
                o.viewOS = TransformWorldToObjectDir(GetWorldSpaceViewDir(world));
                return o;
            }

            half4 Frag(V2F i) : SV_Target
            {
                float2 uv = i.uv;
                float2 parallax = i.viewOS.xy * _Depth * 0.15;
                float2 p = uv + parallax;
                float room = smoothstep(0.08, 0.18, p.x) * smoothstep(0.08, 0.18, 1.0 - p.x);
                room *= smoothstep(0.06, 0.16, p.y) * smoothstep(0.10, 0.22, 1.0 - p.y);
                float counter = smoothstep(0.42, 0.48, p.y) * smoothstep(0.62, 0.56, p.y);
                float lamp = saturate(1.0 - length((p - float2(0.5, 0.78)) * float2(2.2, 3.0)));
                half3 col = lerp(_Cool.rgb, _BaseColor.rgb, room);
                col = lerp(col, _Warm.rgb, counter * 0.65 + lamp * 0.8);
                col += lamp * 0.25;
                return half4(col, 1);
            }
            ENDHLSL
        }
    }
}
