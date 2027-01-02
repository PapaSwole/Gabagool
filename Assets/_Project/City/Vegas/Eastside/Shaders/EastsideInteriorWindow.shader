Shader "Gabagool/Eastside Interior Window"
{
    Properties
    {
        _GlassColor("Glass Tint", Color) = (0.18, 0.28, 0.32, 0.35)
        _RoomWall("Room Wall", Color) = (0.72, 0.66, 0.56, 1)
        _RoomFloor("Room Floor", Color) = (0.28, 0.22, 0.18, 1)
        _RoomCeil("Room Ceiling", Color) = (0.86, 0.84, 0.78, 1)
        _RoomDepth("Room Depth (m)", Float) = 4.5
        _RoomWidth("Room Width (m)", Float) = 3.2
        _RoomHeight("Room Height (m)", Float) = 3.0
        _Smoothness("Smoothness", Range(0, 1)) = 0.92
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

            CBUFFER_START(UnityPerMaterial)
            float4 _GlassColor;
            float4 _RoomWall;
            float4 _RoomFloor;
            float4 _RoomCeil;
            float _RoomDepth;
            float _RoomWidth;
            float _RoomHeight;
            float _Smoothness;
            CBUFFER_END

            struct Attr { float4 positionOS : POSITION; float3 normalOS : NORMAL; float2 uv : TEXCOORD0; };
            struct V2F { float4 positionCS : SV_POSITION; float3 positionWS : TEXCOORD0; float3 normalWS : TEXCOORD1; float2 uv : TEXCOORD2; };

            V2F vert(Attr v)
            {
                V2F o;
                o.positionWS = TransformObjectToWorld(v.positionOS.xyz);
                o.normalWS = TransformObjectToWorldNormal(v.normalOS);
                o.positionCS = TransformWorldToHClip(o.positionWS);
                o.uv = v.uv;
                return o;
            }

            half4 frag(V2F i) : SV_Target
            {
                float3 n = normalize(i.normalWS);
                float3 view = normalize(i.positionWS - GetCameraPositionWS());
                // Trace the view ray into a shallow room behind the glass.
                float3 local = float3(i.uv.x * _RoomWidth, i.uv.y * _RoomHeight, 0);
                float3 dir = float3(dot(view, float3(1, 0, 0)), view.y, abs(dot(view, n)) + 0.15);
                float tx = dir.x > 0 ? (_RoomWidth - local.x) / max(dir.x, 1e-3) : (0 - local.x) / min(dir.x, -1e-3);
                float ty = dir.y > 0 ? (_RoomHeight - local.y) / max(dir.y, 1e-3) : (0 - local.y) / min(dir.y, -1e-3);
                float tz = _RoomDepth / max(dir.z, 1e-3);
                float t = min(tz, min(tx, ty));
                float3 hit = local + dir * t;
                half3 room = _RoomWall.rgb;
                if (t >= tz - 1e-3) room = _RoomWall.rgb * 0.85;
                else if (hit.y <= 0.05) room = _RoomFloor.rgb;
                else if (hit.y >= _RoomHeight - 0.05) room = _RoomCeil.rgb;
                // A warm lamp so the room never reads as a black void.
                room += half3(0.18, 0.12, 0.06);
                float fres = pow(1.0 - saturate(dot(-view, n)), 3.0);
                half3 col = lerp(room, _GlassColor.rgb, 0.28 + fres * 0.45);
                half alpha = saturate(_GlassColor.a + fres * 0.25);
                return half4(col, alpha);
            }
            ENDHLSL
        }
    }
}
