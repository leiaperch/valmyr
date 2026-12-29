Shader "Valmyr/Pluie"
{
    Properties
    {
        _Boite ("Largeur, hauteur du volume proche, rapport du volume lointain, temps de pose (s)", Vector) = (11,9,3,.03)
        _Chute ("Vitesse de chute d'une grosse goutte (m/s)", Float) = 10.5
        _Force ("Opacite", Range(0,1)) = .62
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="Transparent+20" "RenderType"="Transparent" }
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
            CBUFFER_START(UnityPerMaterial) float4 _Boite; float _Chute; half _Force; CBUFFER_END
            // Le volume suit la camera et chaque goutte y reboucle : p.xyz graine, uv coin du trait.
            struct A { float3 p : POSITION; float2 uv : TEXCOORD0; }; struct I { float4 p : SV_POSITION; half3 c : TEXCOORD0; half3 a : TEXCOORD1; };
            I V(A i)
            {
                I o; float3 cam = _WorldSpaceCameraPos; float3 g = frac(i.p.zxy * float3(37.3, 23.1, 31.7) + i.p.xyz * 5.3); float gros = g.x * g.x, loin = step(.34, i.p.x);
                float3 dim = _Boite.xyx * lerp(1, float3(_Boite.z, 1.7, _Boite.z), loin); float vite = _Chute * lerp(.62, 1.05, gros); float3 vit = float3(_VVent.x * 1.8 + (g.y - .5) * .7, -vite, _VVent.y * 1.8 + (g.z - .5) * .7);
                float3 rel = frac((i.p * dim + vit * _VVent.w - cam) / dim) - .5; rel.y += .12; float3 w = cam + rel * dim, d = normalize(vit), v = normalize(w - cam), cote = normalize(cross(d, v)); float dist = length(w - cam);
                float pixel = dist / (abs(UNITY_MATRIX_P._m11) * _ScreenParams.y), vrai = lerp(.0007, .0017, gros), demi = max(vrai, pixel * 1.5); float toit = Obstacle(w.xz);
                half rafale = .62h + .38h * sin(dot(w.xz, float2(.23, .31)) + _VVent.w * 1.3 + 1.7 * sin(w.z * .09 - _VVent.w * .4));
                half bord = smoothstep(.5, .34, max(abs(rel.x), abs(rel.z))) * smoothstep(.7, 2.4, dist) * lerp(1, smoothstep(5, 9, dist), loin);
                w += d * ((i.uv.y - .5) * vite * _Boite.w) + cote * ((i.uv.x - .5) * 2 * demi);
                o.c = LumiereGoutte(w, v); o.a = half3(i.uv * 2 - 1, _Force * _VPluie.y * bord * rafale * step(toit, w.y) * pow(vrai / demi, .6)); o.p = TransformWorldToHClip(w); return o;
            }
            half4 F(I i) : SV_Target { half l = 1 - i.a.x * i.a.x, h = 1 - i.a.y * i.a.y; return half4(i.c, saturate(i.a.z * l * l * h)); }
            ENDHLSL
        }
    }
}
