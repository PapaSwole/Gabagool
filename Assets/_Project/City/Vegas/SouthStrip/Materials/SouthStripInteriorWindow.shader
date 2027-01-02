Shader "Gabagool/SouthStrip/InteriorWindow"
{
    Properties
    {
        _RoomAlbedo ("Room", 2D) = "white" {}
        _GlassTint ("Glass Tint", Color) = (0.55, 0.62, 0.66, 1)
        _RoomDepth ("Room Depth", Range(0.4, 6)) = 2.4
        _Emission ("Interior Light", Range(0, 4)) = 1.1
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "Queue"="Geometry" "RenderPipeline"="UniversalPipeline" }
        Pass
        {
            Name "Forward"
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            TEXTURE2D(_RoomAlbedo);
            SAMPLER(sampler_RoomAlbedo);
            float4 _GlassTint;
            float _RoomDepth;
            float _Emission;

            struct Attr { float4 positionOS : POSITION; float3 normalOS : NORMAL; float2 uv : TEXCOORD0; };
            struct Vary { float4 positionCS : SV_POSITION; float3 positionWS : TEXCOORD0; float3 normalWS : TEXCOORD1; float2 uv : TEXCOORD2; };

            Vary vert(Attr v)
            {
                Vary o;
                o.positionWS = TransformObjectToWorld(v.positionOS.xyz);
                o.positionCS = TransformWorldToHClip(o.positionWS);
                o.normalWS = TransformObjectToWorldNormal(v.normalOS);
                o.uv = v.uv;
                return o;
            }

            half4 frag(Vary i) : SV_Target
            {
                float3 view = normalize(GetWorldSpaceViewDir(i.positionWS));
                float3 n = normalize(i.normalWS);
                // Interior mapping: slide the room sample with view angle so upper floors read as rooms, not black glass.
                float2 roomUV = i.uv + view.xz * (_RoomDepth * 0.08) * (1.0 - saturate(dot(view, n)));
                half3 room = SAMPLE_TEXTURE2D(_RoomAlbedo, sampler_RoomAlbedo, roomUV).rgb;
                half fresnel = pow(1.0 - saturate(dot(view, n)), 3.0);
                half3 col = lerp(room * _Emission, _GlassTint.rgb, 0.28 + fresnel * 0.45);
                return half4(col, 1);
            }
            ENDHLSL
        }
    }
}
