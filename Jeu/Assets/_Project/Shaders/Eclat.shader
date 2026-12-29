Shader "Valmyr/Eclat"
{
    Properties
    {
        _Etendue ("Largeur couverte autour de la camera", Float) = 15
        _Force ("Opacite", Range(0,1)) = .5
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="Transparent+18" "RenderType"="Transparent" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            Blend SrcAlpha OneMinusSrcAlpha ZWrite Off Cull Off
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex V
            #pragma fragment F
            #include "Valmyr.hlsl"
            #include "Goutte.hlsl"
            CBUFFER_START(UnityPerMaterial) float _Etendue; half _Force; CBUFFER_END
            // Couronne d'une goutte qui frappe le sol : une par graine et par periode, a un endroit nouveau.
            struct A { float3 p : POSITION; float2 uv : TEXCOORD0; }; struct I { float4 p : SV_POSITION; half3 c : TEXCOORD0; float4 a : TEXCOORD1; };
            I V(A i)
            {
                I o; float3 cam = _WorldSpaceCameraPos; float t = _VVent.w / (.2 + .13 * i.p.y) + i.p.x * 9, n = floor(t), age = t - n;
                float2 q = frac(i.p.xz + n * float2(.6180, .7549)), rel = frac(q - cam.xz / _Etendue) - .5, p = cam.xz + rel * _Etendue; float y = Obstacle(p);
                float creux = max(abs(Obstacle(p + float2(.3, 0)) - y), max(abs(Obstacle(p - float2(.3, 0)) - y), max(abs(Obstacle(p + float2(0, .3)) - y), abs(Obstacle(p - float2(0, .3)) - y))));
                float3 w = float3(p.x, y - .025, p.y), v = normalize(w - cam), cote = normalize(cross(float3(0, 1, 0), v)); float dist = length(w - cam), r = lerp(.022, .05, i.p.y);
                o.a = float4(i.uv.x * 2 - 1, i.uv.y, age, _Force * _VPluie.y * step(creux, .2) * step(y, cam.y - .3) * smoothstep(.5, .32, max(abs(rel.x), abs(rel.y))) * smoothstep(.5, 1.2, dist));
                w += cote * ((i.uv.x * 2 - 1) * r) + float3(0, i.uv.y * r * 1.5, 0); o.c = LumiereGoutte(w, v) * 1.25h; o.p = TransformWorldToHClip(w); return o;
            }
            half4 F(I i) : SV_Target
            {
                float x = i.a.x, y = i.a.y, k = i.a.z, l = .3 + .6 * k, h = (.75 * k * (1.15 - k)) * 2.1; float bord = h * saturate(x * x / (l * l)) * (.75 + .25 * sin(x * 13));
                half paroi = smoothstep(.16, .02, abs(y - bord)) * step(abs(x), l), perle = smoothstep(.10, .03, length(float2(abs(x) - l * 1.05, y - h * 1.2))) + smoothstep(.09, .03, length(float2(x - .12, y - h * 1.45)));
                return half4(i.c, saturate((paroi * .55h + perle) * (1 - k) * i.a.w));
            }
            ENDHLSL
        }
    }
}
