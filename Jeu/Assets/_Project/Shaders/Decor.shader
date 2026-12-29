Shader "Valmyr/Decor"
{
    Properties
    {
        _BaseMap ("Couleur", 2D) = "white" {}
        [NoScaleOffset] _Normale ("Normale", 2D) = "bump" {}
        [NoScaleOffset] _Masque ("Masque (ARM, ou M-AO-D-S si HDRP)", 2D) = "white" {}
        _Teinte ("Teinte", Vector) = (1,1,1,1)
        _Gris ("Desaturation", Range(0,1)) = 0
        _Relief ("Force de la normale", Range(0,2)) = 1
        _Rugosite ("Rugosite (multiplie)", Range(0,2)) = 1
        _Metal ("Metal (multiplie)", Range(0,1)) = 0
        _Cendre ("Cendre deposee", Range(0,1)) = .5
        _Terre ("Terre au bas du corps", Range(0,1)) = 0
        _Rebond ("Rebond de l'incendie", Range(0,2)) = .45
        _Lisere ("Lisere a contre-jour", Range(0,3)) = .4
        _Souffle ("Respiration des dormeurs sous l'etoffe, en metres", Range(0,.05)) = 0
        [Toggle] _HDRP ("Masque HDRP", Float) = 0
        [Toggle] _Cuit ("Lumiere cuite dans les sommets", Float) = 0
        _Macro ("Grandes taches, tuile lue huit fois plus large", Range(0,1)) = 0
        _Rouille ("Rouille en plaques et en coulures, 0 = aucune", Range(0,1)) = 0
        _Sang ("Sang seche, lu dans l'alpha des sommets d'un corps", Range(0,1)) = 0
        [Enum(UnityEngine.Rendering.CullMode)] _Face ("Faces cachees", Float) = 2
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry" }
        HLSLINCLUDE
        #include "Valmyr.hlsl"
        TEXTURE2D(_BaseMap); SAMPLER(sampler_BaseMap); TEXTURE2D(_Normale); TEXTURE2D(_Masque);
        CBUFFER_START(UnityPerMaterial)
        float4 _BaseMap_ST; half4 _Teinte; half _Gris, _Relief, _Rugosite, _Metal, _Cendre, _Terre, _Rebond, _Lisere, _HDRP, _Cuit, _Face, _Souffle, _Macro, _Rouille, _Sang;
        CBUFFER_END
        ENDHLSL
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            Cull [_Face]
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex V
            #pragma fragment F
            #pragma multi_compile_fragment _ _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile_fragment _ _SHADOWS_SOFT
            #pragma multi_compile_instancing
            struct A { float4 p : POSITION; half3 n : NORMAL; float2 uv : TEXCOORD0; half4 c : COLOR; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct I { float4 p : SV_POSITION; float3 ws : TEXCOORD0; half3 n : TEXCOORD1; float2 uv : TEXCOORD2; half4 c : TEXCOORD3; };
            I V(A i)
            {
                UNITY_SETUP_INSTANCE_ID(i); I o; o.ws = TransformObjectToWorld(i.p.xyz); o.n = TransformObjectToWorldNormal(i.n); if (_Souffle > 0) { half r = .5h + .5h * sin(_Time.y * 1.25 + dot(floor(o.ws.xz * .45), float2(2.1, 3.7))); o.ws.y += _Souffle * r * r * saturate(o.n.y + .2h); } o.p = TransformWorldToHClip(o.ws);
                o.uv = TRANSFORM_TEX(i.uv, _BaseMap); o.c = half4(_Cuit > .5 ? i.c.rgb : half3(1, i.c.g, 0), i.p.y); if (_Sang > 0) o.c.b = i.c.a; return o;
            }
            half4 F(I i, bool devant : SV_IsFrontFace) : SV_Target
            {
                half3 n = normalize(i.n) * (devant ? 1 : -1); half3 alb = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, i.uv).rgb; half4 m = SAMPLE_TEXTURE2D(_Masque, sampler_BaseMap, i.uv);
                half3 t = UnpackNormalScale(SAMPLE_TEXTURE2D(_Normale, sampler_BaseMap, i.uv), _Relief); half3 nn = NormaleDetail(n, t, i.ws, i.uv);
                if (_Macro > 0) { half g = dot(SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, i.uv * .127 + .31).rgb, half3(.3, .59, .11)); alb *= lerp(1, clamp(g / .115h, .4h, 1.7h), _Macro); }
                half ao = _HDRP > .5 ? m.g : m.r, rug = _HDRP > .5 ? 1 - m.a : m.g, met = (_HDRP > .5 ? m.r : m.b) * _Metal;
                alb = lerp(alb, dot(alb, half3(.3, .59, .11)), _Gris) * _Teinte.rgb * (.84h + .32h * i.c.g);
                if (_Rouille > 0)
                {
                    half3 gris = half3(1.3, 2.56, .48); half tache = dot(SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, i.uv * .061 + .17).rgb, gris), coule = dot(SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, float2((i.ws.x + i.ws.z) * .06, i.ws.y * .009)).rgb, gris);
                    half k = smoothstep(.5h, .95h, tache * .62h + coule * .5h * (1 - abs(n.y)) + (1 - ao) * .4h) * _Rouille; alb = lerp(alb, half3(.2, .072, .03) * (.55h + .9h * tache), k); rug = lerp(rug, 1, k); met *= 1 - k;
                }
                if (_Sang > 0) { half g = dot(alb, half3(.3, .59, .11)), s = smoothstep(.25h, .7h, i.c.b + (ao - .6h) * .5h) * _Sang; alb = lerp(alb, half3(.62, .075, .045) * (g + .02h), s); rug = lerp(rug, .62h, s); }
                half bas = saturate(1 - i.c.a * .9h) * _Terre; alb = lerp(alb, half3(.055, .043, .034), bas);
                half dep = smoothstep(.45h, .95h, nn.y + (ao - .6h) * .5h) * _Cendre * smoothstep(.12h, .5h, i.c.r); alb = lerp(alb, half3(.19, .185, .18), dep); rug = lerp(rug, 1, dep);
                half3 c = Eclaire(alb, nn, i.ws, i.c.r * ao, i.c.b * _Rebond, saturate(rug * _Rugosite), met * (1 - dep), _Lisere); return half4(Brume(c, i.ws), 1);
            }
            ENDHLSL
        }
        Pass
        {
            Tags { "LightMode"="ShadowCaster" }
            ColorMask 0 Cull [_Face]
            HLSLPROGRAM
            #pragma vertex V
            #pragma fragment F
            #pragma multi_compile_instancing
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Shadows.hlsl"
            float3 _LightDirection;
            struct A { float4 p : POSITION; half3 n : NORMAL; UNITY_VERTEX_INPUT_INSTANCE_ID };
            float4 V(A i) : SV_POSITION { UNITY_SETUP_INSTANCE_ID(i); return ApplyShadowClamping(TransformWorldToHClip(ApplyShadowBias(TransformObjectToWorld(i.p.xyz), TransformObjectToWorldNormal(i.n), _LightDirection))); }
            half4 F() : SV_Target { return 0; }
            ENDHLSL
        }
    }
}
