Shader "Gabagool/Panoramic Skybox"
{
    Properties
    {
        _Tex("HDRI", 2D) = "gray" {}
        _Tint("Tint", Color) = (1, 1, 1, 1)
        _Exposure("Exposure", Range(0, 8)) = 1.05
        _Rotation("Rotation", Range(0, 360)) = 0
    }

    SubShader
    {
        Tags { "Queue" = "Background" "RenderType" = "Background" "PreviewType" = "Skybox" }
        Cull Off
        ZWrite Off

        Pass
        {
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            TEXTURE2D(_Tex);
            SAMPLER(sampler_Tex);
            half4 _Tint;
            half _Exposure;
            float _Rotation;

            struct Attributes
            {
                float4 positionOS : POSITION;
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 dir : TEXCOORD0;
            };

            float3 RotateY(float3 v, float degrees)
            {
                float r = degrees * 0.01745329251;
                float s = sin(r);
                float c = cos(r);
                return float3(c * v.x + s * v.z, v.y, -s * v.x + c * v.z);
            }

            Varyings Vert(Attributes input)
            {
                Varyings o;
                o.positionCS = TransformObjectToHClip(input.positionOS.xyz);
                o.dir = RotateY(input.positionOS.xyz, _Rotation);
                return o;
            }

            half4 Frag(Varyings i) : SV_Target
            {
                float3 d = normalize(i.dir);
                float2 uv;
                uv.x = atan2(d.x, d.z) * 0.15915494309 + 0.5;
                uv.y = asin(clamp(d.y, -1.0, 1.0)) * 0.31830988618 + 0.5;
                half4 tex = SAMPLE_TEXTURE2D(_Tex, sampler_Tex, uv);
                return half4(tex.rgb * _Tint.rgb * _Exposure, 1);
            }
            ENDHLSL
        }
    }
    FallBack Off
}
