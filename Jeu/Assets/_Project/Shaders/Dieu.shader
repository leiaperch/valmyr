Shader "Valmyr/Dieu"
{
    // Peau de Vorhuna, fixe dans le decor. uv : chair a vif, braise. Couleur : ciel visible, os (vers 1) ou plaie (vers 0), lueur recue.
    Properties
    {
        [NoScaleOffset] _Peau ("Peau", 2D) = "white" {} [NoScaleOffset] _PeauR ("Peau : pentes et hauteur", 2D) = "gray" {} [NoScaleOffset] _Chair ("Chair", 2D) = "white" {} [NoScaleOffset] _ChairR ("Chair : pentes et hauteur", 2D) = "gray" {} [NoScaleOffset] _Bruit ("Bruit", 2D) = "gray" {}
        _Clarte ("Clarte : peau, chair, os", Vector) = (1.3,1.1,1,1)
        [HDR] _Braise ("Braise au fond des crevasses", Color) = (4.2,.72,.09,1)
        _Pas ("Repetitions par metre : pres, loin, chair", Vector) = (.38,.055,.3,0)
        _Relief ("Relief", Range(0,3)) = 1.4
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex V
            #pragma fragment F
            #pragma multi_compile_fragment _ _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile_fragment _ _SHADOWS_SOFT
            #include "Valmyr.hlsl"
            TEXTURE2D(_Peau); SAMPLER(sampler_Peau); TEXTURE2D(_PeauR); TEXTURE2D(_Chair); TEXTURE2D(_ChairR); TEXTURE2D(_Bruit); SAMPLER(sampler_Bruit);
            CBUFFER_START(UnityPerMaterial) half4 _Clarte, _Braise; float4 _Pas; half _Relief; CBUFFER_END
            struct A { float4 p : POSITION; half3 n : NORMAL; float2 uv : TEXCOORD0; half4 c : COLOR; };
            struct I { float4 p : SV_POSITION; float3 ws : TEXCOORD0; half3 n : TEXCOORD1; half2 g : TEXCOORD2; half3 c : TEXCOORD3; };
            I V(A i) { I o; o.ws = TransformObjectToWorld(i.p.xyz); o.p = TransformWorldToHClip(o.ws); o.n = TransformObjectToWorldNormal(i.n); o.g = i.uv; o.c = i.c.rgb; return o; }

            // Hauteur et pente d'un relief projete sur trois plans, dans l'espace du monde.
            void Creux(TEXTURE2D(relief), float3 r, half3 k, out half h, out half3 g)
            {
                half3 a = SAMPLE_TEXTURE2D(relief, sampler_Peau, r.zy).rgb, b = SAMPLE_TEXTURE2D(relief, sampler_Peau, r.xz).rgb, c = SAMPLE_TEXTURE2D(relief, sampler_Peau, r.xy).rgb; h = a.b * k.x + b.b * k.y + c.b * k.z;
                a.rg = a.rg * 3 - 1.5; b.rg = b.rg * 3 - 1.5; c.rg = c.rg * 3 - 1.5; g = half3(b.r * k.y + c.r * k.z, a.g * k.x + c.g * k.z, a.r * k.x + b.g * k.y);
            }
            half3 Teint(TEXTURE2D(t), float3 r, half3 k) { return SAMPLE_TEXTURE2D(t, sampler_Peau, r.zy).rgb * k.x + SAMPLE_TEXTURE2D(t, sampler_Peau, r.xz).rgb * k.y + SAMPLE_TEXTURE2D(t, sampler_Peau, r.xy).rgb * k.z; }

            half4 F(I i) : SV_Target
            {
                float3 p = i.ws; half3 n = normalize(i.n), k = n * n; k = k * k; k /= k.x + k.y + k.z; half ao = i.c.r; float d = distance(p, _WorldSpaceCameraPos);
                float2 t = p.xz * .021 + p.yy * float2(.017, .011); half large = SAMPLE_TEXTURE2D(_Bruit, sampler_Bruit, t).r, moyen = SAMPLE_TEXTURE2D(_Bruit, sampler_Bruit, t * 5.1 + large * .1).g;
                half h, hg; half3 g, gg; Creux(_PeauR, p * _Pas.x, k, h, g); Creux(_PeauR, p.zxy * _Pas.y, k, hg, gg); half pres = smoothstep(70, 12, d);
                half os = saturate(i.c.g * 2 - 1), plaie = saturate(1 - i.c.g * 2), s = i.g.x + .55h * plaie + (hg - .5h) * .16h + (h - .5h) * .4h * pres + (moyen - .5h) * .3h, vif = smoothstep(.42h, .56h, s) * (1 - os), bord = smoothstep(.26h, .42h, s) * (1 - vif) * (1 - os);
                half3 alb = Teint(_Peau, p * _Pas.x, k) * _Clarte.x * (.88h + .24h * hg) * (1 + (.6h * h - .3h) * pres) * (.65h + .7h * moyen) * half3(1.08, .93, .84);
                alb = lerp(alb, half3(.062, .05, .042) * (.5h + h), smoothstep(.5h, .74h, large * .6h + n.y * .3h + (1 - hg) * .2h) * .75h); // terre restee dans les plis
                alb = lerp(alb, half3(.085, .016, .011) * (.5h + h), bord * .8h);
                half3 pente = g * pres; half mouille = .25h;
                UNITY_BRANCH if (vif > .01h)
                {
                    half hv; half3 gv; Creux(_ChairR, p * _Pas.z, k, hv, gv); half3 c = Teint(_Chair, p * _Pas.z, k) * _Clarte.y * (.35h + 1.1h * hv) * (.6h + .7h * moyen);
                    c = lerp(c, half3(.21, .11, .055) * (.4h + hv), smoothstep(.56h, .8h, large + (hv - .5h) * .3h) * .55h); // graisse
                    alb = lerp(alb, c, vif); pente = lerp(pente, gv * pres * 1.2h, vif); mouille = lerp(mouille, .8h, vif); h = lerp(h, hv, vif);
                }
                alb = lerp(alb, half3(.36, .27, .17) * (.4h + .5h * hg + .5h * h) * _Clarte.z, os); pente = lerp(pente, pente * .4h, os);
                n = normalize(n - _Relief * (pente - n * dot(pente, n)) * .55h - _Relief * (gg - n * dot(gg, n)) * .16h);
                half rug = max(lerp(.86h, .3h, mouille * smoothstep(.35h, .7h, moyen + (h - .5h) * .4h)), saturate(d * .006)); alb *= lerp(.55h, 1, smoothstep(.02h, .4h, ao));
                half3 c = Eclaire(alb, n, p, ao, i.c.b, rug, 0, .6h);
                // Braise : croute noire dessus, coeur clair au fond, pouls lent qui court le long du corps.
                half b = i.g.y; half croute = smoothstep(.38h, .66h, moyen * .55h + h * .45h), pouls = .74h + .26h * sin(_VVent.w * .8 - p.x * .055 + large * 5);
                half feu = smoothstep(.12h, .85h, b + (1 - croute) * .28h * step(.05h, b)); c = lerp(c, c * .3h, smoothstep(.05h, .4h, b) * croute); c += _Braise.rgb * (feu * feu * lerp(1, .14h, croute) * pouls) * half3(1, .55h + .6h * feu, .3h + .9h * feu);
                return half4(Brume(c, p), 1);
            }
            ENDHLSL
        }
        Pass
        {
            Tags { "LightMode"="ShadowCaster" }
            ColorMask 0
            HLSLPROGRAM
            #pragma vertex V
            #pragma fragment F
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Shadows.hlsl"
            CBUFFER_START(UnityPerMaterial) half4 _Clarte, _Braise; float4 _Pas; half _Relief; CBUFFER_END
            float3 _LightDirection;
            struct A { float4 p : POSITION; half3 n : NORMAL; };
            float4 V(A i) : SV_POSITION { return ApplyShadowClamping(TransformWorldToHClip(ApplyShadowBias(TransformObjectToWorld(i.p.xyz), TransformObjectToWorldNormal(i.n), _LightDirection))); }
            half4 F() : SV_Target { return 0; }
            ENDHLSL
        }
    }
}
