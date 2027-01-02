Shader "Gabagool/HendersonInteriorGlass"
{
    Properties
    {
        _BaseColor ("Glass Tint", Color) = (0.72, 0.62, 0.38, 0.35)
        _RoomColor ("Room Light", Color) = (0.86, 0.74, 0.55, 1)
        _RoomDepth ("Room Depth", Float) = 4.5
        _Smoothness ("Smoothness", Range(0,1)) = 0.92
    }
    SubShader
    {
        Tags { "RenderType"="Transparent" "Queue"="Transparent" "RenderPipeline"="UniversalPipeline" }
        Pass
        {
            Name "Forward"
            Tags { "LightMode"="UniversalForward" }
            Blend SrcAlpha OneMinusSrcAlpha
            ZWrite Off
            Cull Back
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            struct Attributes { float4 positionOS : POSITION; float3 normalOS : NORMAL; float2 uv : TEXCOORD0; };
            struct Varyings { float4 positionCS : SV_POSITION; float3 positionWS : TEXCOORD0; float3 normalWS : TEXCOORD1; float2 uv : TEXCOORD2; };

            CBUFFER_START(UnityPerMaterial)
            float4 _BaseColor;
            float4 _RoomColor;
            float _RoomDepth;
            float _Smoothness;
            CBUFFER_END

            Varyings vert(Attributes v)
            {
                Varyings o;
                o.positionWS = TransformObjectToWorld(v.positionOS.xyz);
                o.positionCS = TransformWorldToHClip(o.positionWS);
                o.normalWS = TransformObjectToWorldNormal(v.normalOS);
                o.uv = v.uv;
                return o;
            }

            half4 frag(Varyings i) : SV_Target
            {
                float3 viewWS = normalize(GetCameraPositionWS() - i.positionWS);
                float3 n = normalize(i.normalWS);
                // Interior-map a lit room behind the pane so upper floors are not black voids.
                float3 viewTS = float3(dot(viewWS, normalize(cross(n, float3(0,1,0)) + 1e-4)), viewWS.y, dot(viewWS, -n));
                float depth = max(viewTS.z, 0.08);
                float2 roomUV = i.uv + viewTS.xy / depth * 0.15;
                float back = saturate(1.0 - length(frac(roomUV) - 0.5) * 1.4);
                float3 room = _RoomColor.rgb * (0.35 + 0.65 * back);
                float fresnel = pow(1.0 - saturate(dot(n, viewWS)), 3.0);
                float3 glass = lerp(room, _BaseColor.rgb, 0.25 + fresnel * 0.55);
                float alpha = saturate(_BaseColor.a + fresnel * 0.4);
                return half4(glass, alpha);
            }
            ENDHLSL
        }
    }
}
