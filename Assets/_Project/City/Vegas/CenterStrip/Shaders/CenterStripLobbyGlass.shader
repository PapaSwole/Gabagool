// Transparent lobby glass so the furnished ground floor is visible from the street.
Shader "Gabagool/CenterStrip Lobby Glass"
{
    Properties
    {
        _BaseColor("Glass Tint", Color) = (0.62, 0.74, 0.78, 0.28)
        _Smoothness("Smoothness", Range(0, 1)) = 0.95
    }
    SubShader
    {
        Tags { "RenderType" = "Transparent" "RenderPipeline" = "UniversalPipeline" "Queue" = "Transparent" }
        Pass
        {
            Name "Forward"
            Tags { "LightMode" = "UniversalForward" }
            Blend SrcAlpha OneMinusSrcAlpha
            ZWrite Off
            Cull Back
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

            CBUFFER_START(UnityPerMaterial)
                float4 _BaseColor;
                float _Smoothness;
            CBUFFER_END

            struct Attr { float4 positionOS : POSITION; float3 normalOS : NORMAL; };
            struct Vary { float4 positionCS : SV_POSITION; float3 positionWS : TEXCOORD0; float3 normalWS : TEXCOORD1; };

            Vary vert(Attr v)
            {
                Vary o;
                VertexPositionInputs pos = GetVertexPositionInputs(v.positionOS.xyz);
                o.positionCS = pos.positionCS;
                o.positionWS = pos.positionWS;
                o.normalWS = TransformObjectToWorldNormal(v.normalOS);
                return o;
            }

            half4 frag(Vary i) : SV_Target
            {
                float3 n = normalize(i.normalWS);
                float3 view = normalize(GetWorldSpaceViewDir(i.positionWS));
                Light light = GetMainLight();
                half fresnel = pow(1.0 - saturate(dot(n, view)), 4.0);
                half spec = pow(saturate(dot(n, normalize(light.direction + view))), 64.0) * _Smoothness;
                half3 col = _BaseColor.rgb + light.color * spec + fresnel * 0.35;
                half alpha = saturate(_BaseColor.a + fresnel * 0.45);
                return half4(col, alpha);
            }
            ENDHLSL
        }
    }
    FallBack Off
}
