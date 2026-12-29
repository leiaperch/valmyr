Shader "Valmyr/Sol"
{
    Properties
    {
        _Lande ("Terre brulee", 2D) = "white" {} [NoScaleOffset] _LandeN ("Normale", 2D) = "bump" {}
        [NoScaleOffset] _Route ("Gravier de la route", 2D) = "white" {} [NoScaleOffset] _RouteN ("Normale", 2D) = "bump" {}
        [NoScaleOffset] _Boue ("Boue des ornieres", 2D) = "white" {} [NoScaleOffset] _BoueN ("Normale", 2D) = "bump" {}
        [NoScaleOffset] _Bruit ("Bruit", 2D) = "gray" {}
        _Teinte ("Teinte", Vector) = (1,1,1,1)
        [NoScaleOffset] _Roc ("Roche des pentes", 2D) = "white" {} [NoScaleOffset] _RocN ("Normale", 2D) = "bump" {}
        [Toggle(_ROC)] _Pentes ("Roche selon la pente", Float) = 0
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry+10" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex V
            #pragma fragment F
            #pragma multi_compile_fragment _ _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile_fragment _ _SHADOWS_SOFT
            #pragma shader_feature_local_fragment _ROC
            #include "Valmyr.hlsl"
            TEXTURE2D(_Lande); SAMPLER(sampler_Lande); TEXTURE2D(_LandeN); TEXTURE2D(_Route); TEXTURE2D(_RouteN); TEXTURE2D(_Boue); TEXTURE2D(_BoueN); TEXTURE2D(_Bruit); SAMPLER(sampler_Bruit); TEXTURE2D(_Roc); TEXTURE2D(_RocN);
            CBUFFER_START(UnityPerMaterial) float4 _Lande_ST; half4 _Teinte; CBUFFER_END
            struct A { float4 p : POSITION; half3 n : NORMAL; float2 uv : TEXCOORD0; half4 c : COLOR; };
            struct I { float4 p : SV_POSITION; float3 ws : TEXCOORD0; half3 n : TEXCOORD1; float2 uv : TEXCOORD2; half3 c : TEXCOORD3; };
            I V(A i) { I o; o.ws = TransformObjectToWorld(i.p.xyz); o.p = TransformWorldToHClip(o.ws); o.n = TransformObjectToWorldNormal(i.n); o.uv = i.uv; o.c = i.c.rgb; return o; }
            // Ronds de pluie : une goutte par case et par periode.
            half2 Ronds(float2 p, float t)
            {
                float2 c = floor(p), h = frac(sin(float2(dot(c, float2(127.1, 311.7)), dot(c, float2(269.5, 183.3)))) * 43758.5453); float k = frac(t + h.x + h.y * 3); float2 q = frac(p) - .3 - .4 * h; float r = length(q) + 1e-4;
                return q / r * (sin((r - k * .32) * 70) * smoothstep(.07, 0, abs(r - k * .32)) * (1 - k));
            }
            half4 F(I i) : SV_Target
            {
                half3 g = SAMPLE_TEXTURE2D(_Bruit, sampler_Bruit, i.ws.xz * .031).rgb, g2 = SAMPLE_TEXTURE2D(_Bruit, sampler_Bruit, i.ws.xz * .0071).rgb;
                half r = smoothstep(.25h, .75h, i.c.g + (g.g - .5h) * .9h), b = smoothstep(.3h, .8h, i.c.b + (g.r - .5h) * .7h);
                half3 al = SAMPLE_TEXTURE2D(_Lande, sampler_Lande, i.uv).rgb * half3(.8, .74, .7), ar = SAMPLE_TEXTURE2D(_Route, sampler_Lande, i.uv).rgb * .62h, ab = SAMPLE_TEXTURE2D(_Boue, sampler_Lande, i.uv).rgb * .5h;
                half4 nl = SAMPLE_TEXTURE2D(_LandeN, sampler_Lande, i.uv), nr = SAMPLE_TEXTURE2D(_RouteN, sampler_Lande, i.uv), nb = SAMPLE_TEXTURE2D(_BoueN, sampler_Lande, i.uv);
                half3 t = lerp(lerp(UnpackNormalScale(nl, 1.2h), UnpackNormalScale(nr, 1.1h), r), UnpackNormalScale(nb, .8h), b); half3 alb = lerp(lerp(al, ar, r), ab, b);
            #if _ROC
                // Deux projections verticales suffisent : le dessus garde la terre.
                half3 gn = normalize(i.n); half pente = smoothstep(.86h, .68h, gn.y + (g.g - .5h) * .22h) * (1 - r); float2 ux = i.ws.zy * .27, uz = i.ws.xy * .27; half k = smoothstep(.3h, .7h, abs(gn.x) / max(abs(gn.x) + abs(gn.z), .01h));
                half3 roc = lerp(SAMPLE_TEXTURE2D(_Roc, sampler_Lande, uz).rgb, SAMPLE_TEXTURE2D(_Roc, sampler_Lande, ux).rgb, k); roc = lerp(roc, dot(roc, half3(.3, .59, .11)), .5h) * half3(2.5, 2.55, 2.65) * (.55h + .9h * g2.g);
                half3 rn = UnpackNormalScale(lerp(SAMPLE_TEXTURE2D(_RocN, sampler_Lande, uz), SAMPLE_TEXTURE2D(_RocN, sampler_Lande, ux), k), 1.3h); alb = lerp(alb, roc, pente); t = lerp(t, half3(0, 0, 1), pente); b *= 1 - pente;
            #endif
            #if _ROC
                // Au loin, la trame repetee laisse place a des plaques de lande et de terre nue.
                half loin = smoothstep(35, 130, distance(i.ws, _WorldSpaceCameraPos)); half3 g3 = SAMPLE_TEXTURE2D(_Bruit, sampler_Bruit, i.ws.xz * .0023 + .37).rgb; half plaque = smoothstep(.38h, .62h, g2.r * .55h + g3.g * .45h);
                alb = lerp(alb, lerp(half3(.052, .05, .046), half3(.125, .112, .098), plaque) * (.6h + .8h * g.r), loin * .85h * (1 - r) * (1 - pente)); t = normalize(lerp(t, half3(0, 0, 1), loin * .8h));
            #endif
                half eau = smoothstep(.75h, .95h, b * (1.35h - g.b * .5h)) * smoothstep(.93h, .985h, i.n.y);
                t = lerp(t, half3(0, 0, 1), eau * .9h); half3 n = NormaleDetail(normalize(i.n), normalize(t), i.ws, i.uv);
            #if _ROC
                half2 rd = Ronds(i.ws.xz * 4.5, _VVent.w * 1.5) + Ronds(i.ws.xz * 6.1 + 3.7, _VVent.w * 1.9); n = normalize(n + half3(rd.x, 0, rd.y) * (.35h * eau * _VPluie.y * step(.5h, i.c.r)));
                n = normalize(n + (k > .5h ? half3(0, rn.y, rn.x) : half3(rn.x, rn.y, 0)) * pente);
            #endif
                half cen = smoothstep(.42h, .7h, g.r * .5h + g2.g * .5h + (n.y - .9h)) * (1 - b) * .55h;
                alb = lerp(alb * (.7h + .6h * g2.r), half3(.17, .165, .16), cen) * _Teinte.rgb * (1 - .45h * eau); half rug = lerp(lerp(.95h, .42h, b * .8h), .12h, eau);
                half3 c = Eclaire(alb, n, i.ws, i.c.r, 0, rug, 0, 0); 
                half3 v = normalize(_WorldSpaceCameraPos - i.ws), refl = reflect(-v, n); half fr = eau * (.04h + .7h * pow(1 - saturate(dot(n, v)), 4)); c += fr * lerp(_VBrume.rgb, _VBrumeFeu.rgb * 1.6h, pow(saturate(dot(refl, _VFeu.xyz)), 4));
                return half4(Brume(c, i.ws) * Bancs(i.ws), 1);
            }
            ENDHLSL
        }
    }
}
