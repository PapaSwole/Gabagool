Shader "Gabagool/V11 Interior Mapped Glass"
{
    Properties
    {
        _GlassTint("Glass Tint", Color) = (0.55, 0.62, 0.68, 1)
        _RoomDepth("Room Depth", Float) = 4.5
        _RoomWidth("Room Width", Float) = 3.2
        _RoomHeight("Room Height", Float) = 3.0
        _InteriorLit("Interior Light", Color) = (1.0, 0.86, 0.62, 1)
        _InteriorDim("Interior Shadow", Color) = (0.18, 0.14, 0.12, 1)
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="Transparent" "RenderType"="Transparent" }
        Pass
        {
            Name "InteriorMap"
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
            float4 _GlassTint;
            float _RoomDepth;
            float _RoomWidth;
            float _RoomHeight;
            float4 _InteriorLit;
            float4 _InteriorDim;
            CBUFFER_END

            Varyings vert(Attributes input)
            {
                Varyings output;
                output.positionWS = TransformObjectToWorld(input.positionOS.xyz);
                output.normalWS = TransformObjectToWorldNormal(input.normalOS);
                output.positionCS = TransformWorldToHClip(output.positionWS);
                output.uv = input.uv;
                return output;
            }

            half4 frag(Varyings input) : SV_Target
            {
                float3 viewWS = normalize(GetCameraPositionWS() - input.positionWS);
                float3 n = normalize(input.normalWS);
                // Tangent frame on the glass so the fake room sits behind the pane.
                float3 t = normalize(cross(float3(0, 1, 0), n));
                float3 b = float3(0, 1, 0);
                float3 viewTS = float3(dot(viewWS, t), dot(viewWS, b), max(0.05, dot(viewWS, n)));
                float2 roomUV = input.uv + viewTS.xy / viewTS.z * float2(1.0 / _RoomWidth, 1.0 / _RoomHeight) * _RoomDepth * 0.15;
                float wall = step(0.08, roomUV.x) * step(roomUV.x, 0.92) * step(0.08, roomUV.y) * step(roomUV.y, 0.92);
                float windowGlow = saturate(0.35 + 0.65 * roomUV.y);
                float3 room = lerp(_InteriorDim.rgb, _InteriorLit.rgb, windowGlow);
                // Back wall stays lit so upper floors never read as a black void.
                room = lerp(_InteriorDim.rgb * 0.6, room, wall);
                float fresnel = pow(1.0 - saturate(dot(n, viewWS)), 3.0);
                float3 color = lerp(room, _GlassTint.rgb, 0.28 + fresnel * 0.45);
                return half4(color, 0.72);
            }
            ENDHLSL
        }
    }
}
