Shader "Gabagool/Nightlife Window Card"
{
    Properties
    {
        _MainTex ("Interior Card", 2D) = "white" {}
        _Depth ("Parallax Depth", Float) = 0.08
        _Intensity ("Glow", Float) = 1.15
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "Queue"="Geometry" "RenderPipeline"="UniversalPipeline" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            ZWrite On
            Cull Back

            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            struct Attributes
            {
                float4 positionOS : POSITION;
                float2 uv : TEXCOORD0;
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float2 uv : TEXCOORD0;
                float3 viewOS : TEXCOORD1;
            };

            TEXTURE2D(_MainTex);
            SAMPLER(sampler_MainTex);
            CBUFFER_START(UnityPerMaterial)
                float4 _MainTex_ST;
                float _Depth;
                float _Intensity;
            CBUFFER_END

            Varyings Vert(Attributes input)
            {
                Varyings output;
                output.positionCS = TransformObjectToHClip(input.positionOS.xyz);
                output.uv = TRANSFORM_TEX(input.uv, _MainTex);
                float3 world = TransformObjectToWorld(input.positionOS.xyz);
                output.viewOS = TransformWorldToObject(GetCameraPositionWS()) - input.positionOS.xyz;
                return output;
            }

            half4 Frag(Varyings input) : SV_Target
            {
                float2 parallax = input.viewOS.xy * _Depth;
                float2 uv = saturate(input.uv + parallax);
                half4 col = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, uv);
                return half4(col.rgb * _Intensity, 1);
            }
            ENDHLSL
        }
    }
}
