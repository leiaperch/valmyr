Shader "Valmyr/Demon"
{
    // Peau noyée d'un démon de la faim. Les matières suivent la pose de repos, rangée dans les coordonnées du maillage.
    Properties
    {
        [NoScaleOffset] _Peau ("Peau", 2D) = "white" {} [NoScaleOffset] _PeauR ("Peau : pentes et hauteur", 2D) = "gray" {} [NoScaleOffset] _Chair ("Chair", 2D) = "white" {} [NoScaleOffset] _ChairR ("Chair : pentes et hauteur", 2D) = "gray" {} [NoScaleOffset] _Bruit ("Bruit", 2D) = "gray" {}
        _Reflet ("Lueur du feu sur la peau mouillée", Range(0,20)) = 11
        _Dose ("Clarté : peau, os tendu, chair, noyés", Vector) = (1.15,2.1,2.0,1.7)
        _Ivoire ("Dents", Vector) = (.66,.42,.22,1)
        _Relief ("Relief", Range(0,3)) = 1.3
        [HDR] _Lueur ("Braise au fond des crevasses (canal bleu)", Color) = (0,0,0,0)
        _Bouts ("Extrémités noircies (corps à taille humaine)", Range(0,1)) = 1
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            Cull Off
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex V
            #pragma fragment F
            #pragma multi_compile_fragment _ _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile_fragment _ _SHADOWS_SOFT
            #include "Valmyr.hlsl"
            TEXTURE2D(_Peau); SAMPLER(sampler_Peau); TEXTURE2D(_PeauR); TEXTURE2D(_Chair); TEXTURE2D(_ChairR); TEXTURE2D(_Bruit); SAMPLER(sampler_Bruit);
            CBUFFER_START(UnityPerMaterial) half4 _Dose, _Ivoire, _Lueur; half _Relief, _Reflet, _Bouts; CBUFFER_END
            struct A { float4 p : POSITION; half3 n : NORMAL; float2 r : TEXCOORD0; float2 h : TEXCOORD1; float2 k : TEXCOORD2; half4 c : COLOR; };
            struct I { float4 p : SV_POSITION; float3 ws : TEXCOORD0; half3 n : TEXCOORD1; float4 r : TEXCOORD2; float2 k : TEXCOORD3; half4 c : TEXCOORD4; };
            I V(A i) { I o; o.ws = TransformObjectToWorld(i.p.xyz); o.p = TransformWorldToHClip(o.ws); o.n = TransformObjectToWorldNormal(i.n); o.r = float4(i.r, i.h); o.k = i.k; o.c = i.c; return o; }

            // Matiere projetee sur trois plans de la pose de repos : couleur, hauteur (0 a 1) et pente en metres par metre.
            void Lit(TEXTURE2D_PARAM(coul, e), TEXTURE2D(relief), float3 r, half3 k, float f, out half3 alb, out half h, out half3 g)
            {
                r *= f; half3 a = SAMPLE_TEXTURE2D(relief, e, r.yz).rgb, b = SAMPLE_TEXTURE2D(relief, e, r.xz).rgb, c = SAMPLE_TEXTURE2D(relief, e, r.xy).rgb;
                alb = SAMPLE_TEXTURE2D(coul, e, r.yz).rgb * k.x + SAMPLE_TEXTURE2D(coul, e, r.xz).rgb * k.y + SAMPLE_TEXTURE2D(coul, e, r.xy).rgb * k.z; h = a.b * k.x + b.b * k.y + c.b * k.z;
                a.rg = a.rg * 3 - 1.5; b.rg = b.rg * 3 - 1.5; c.rg = c.rg * 3 - 1.5; g = half3(b.r * k.y + c.r * k.z, a.r * k.x + c.g * k.z, a.g * k.x + b.g * k.y);
            }

            half4 F(I i, bool face : SV_IsFrontFace) : SV_Target
            {
                float3 r = i.r.xyz; half3 k = half3(i.k, saturate(1 - i.k.x - i.k.y)), n = normalize(i.n) * (face ? 1 : -1); half ao = i.r.w; float d = distance(i.ws, _WorldSpaceCameraPos);
                half fin = length(fwidth(normalize(i.n))); ao = max(ao, .95h * saturate(1.6h * i.c.r) * (1 - _Bouts)); // ongles geants : leur creux est deja dans la couleur
                half dent = i.c.r, noye = step(.5h, i.c.g), bouche = i.c.b;
                half boyau = step(.05h, i.c.g) * (1 - noye); k = k * k; k /= k.x + k.y + k.z;
                float2 t = r.xy * .37 + r.zz * float2(.21, .13); half large = SAMPLE_TEXTURE2D(_Bruit, sampler_Bruit, t).r, moyen = SAMPLE_TEXTURE2D(_Bruit, sampler_Bruit, t * 4.3 + large * .1).r;
                half3 peau, viande, gp, gv; half hp, hv; Lit(TEXTURE2D_ARGS(_Peau, sampler_Peau), _PeauR, r, k, noye > .5h ? 2.4 : 1.0, peau, hp, gp); Lit(TEXTURE2D_ARGS(_Chair, sampler_Peau), _ChairR, r, k, 1.5, viande, hv, gv);
                // Peau arrachee : bord dechiquete par le relief, bourrelet de graisse, chair dessous.
                half s = .03h + i.c.a * 1.1h + smoothstep(.5h, .75h, large) * .3h + (moyen - .5h) * .6h + (hp - .5h) * .6h + noye * smoothstep(.52h, .72h, large) * .8h; s = max(s, smoothstep(.25h, .8h, bouche) + boyau); half plaie = smoothstep(.47h, .53h, s) * (1 - dent), bord = smoothstep(.34h, .47h, s) * (1 - plaie) * (1 - dent) * (1 - boyau), graisse = smoothstep(.47h, .52h, s) * (1 - smoothstep(.55h, .68h, s)) * (1 - boyau) * (1 - dent) * (1 - bouche);
                half h = lerp(hp, hv, plaie); half3 pente = lerp(gp, gv, plaie) * (1 - .85h * dent) * (1 - .55h * boyau); half pres = smoothstep(26, 9, d) * _Relief;
                {
                    float3 wx = ddx(i.ws), wy = ddy(i.ws), a = cross(wy, n), b = cross(n, wx); float det = dot(wx, a);
                    n = normalize(abs(det) * n - pres * sign(det) * (dot(pente, ddx(r)) * a + dot(pente, ddy(r)) * b));
                }
                half3 alb = peau * lerp(_Dose.x, _Dose.y, smoothstep(.45h, .95h, ao) * (.3h + .7h * large)) * (.7h + .6h * moyen) * (.35h + 1.3h * hp) * half3(1.12, .92, .80);
                alb = lerp(alb, half3(.034, .038, .022) * (.5h + hp), smoothstep(.55h, .72h, large * .7h + hp * .4h) * smoothstep(1.1, .1, r.z) * .6h); // vase, surtout dessous
                half bout = smoothstep(.95, 3.1, length(float2(abs(r.x) - .9, r.y + 1))) * smoothstep(.55, 1.1, abs(r.x)); // membres noircis vers les mains et les pieds
                alb *= lerp(half3(1, 1, 1), half3(.20, .17, .19), saturate(bout * 1.25h - .3h * large) * (1 - noye) * _Bouts); alb = lerp(alb, peau * half3(1.0, 1.08, 1.12) * _Dose.w * (.4h + 1.2h * hp), noye);
                alb = lerp(alb, half3(.10, .014, .010) * (.4h + 1.2h * hp), bord * .8h);
                half3 vif = viande * _Dose.z * (.40h + 1.1h * hv) * (.7h + .6h * moyen); vif = lerp(vif, half3(.34, .20, .10) * (.45h + .9h * hv), graisse * .5h); vif = lerp(vif, lerp(half3(.30, .125, .10), viande, .35h) * (.55h + .8h * moyen), boyau); vif *= 1 - .45h * bouche;
                alb = lerp(alb, vif, plaie); alb = lerp(alb, _Ivoire.rgb * (.35h + .9h * moyen) * (.55h + .7h * hp), dent); alb *= lerp(lerp(.18h, .05h, noye), 1, smoothstep(.02h, .55h, ao));
                // Eau : pellicule en filets sur la peau, ligne sombre a la surface.
                half filet = SAMPLE_TEXTURE2D(_Bruit, sampler_Bruit, float2((i.ws.x + i.ws.z) * .9, i.ws.y * .11 + _Time.y * .09)).r, bas = smoothstep(.55, .02, i.ws.y), mouille = saturate(.35h + .9h * smoothstep(.42h, .66h, filet) + bas + .55h * plaie);
                alb *= 1 - lerp(.45h, .22h, plaie) * mouille; half rug = lerp(.62h, .24h, mouille) + .1h * h; rug = lerp(rug, .22h + .22h * (1 - hv), plaie); rug = max(rug, saturate(d * .012));
                half3 v = normalize(_WorldSpaceCameraPos - i.ws); half rasant = pow(1 - saturate(dot(n, v)), 4), net = saturate(1.25h - fin * 1.1h); rug = lerp(.75h, rug, net); // surfaces plus fines qu'un pixel : ni lisere ni eclat
                half3 c = Eclaire(alb, n, i.ws, ao * lerp(ao, 1, .35h), 0, rug, 0, 2.6h * net);
                half3 vu = reflect(-v, n); half feu = pow(saturate(dot(vu, _VFeu.xyz)), 5); // l'incendie se reflete dans la pellicule d'eau
                c += (_VLueur.rgb * feu * _Reflet + _VHaut.rgb * (.3h * saturate(vu.y))) * (.035h + .75h * rasant) * mouille * smoothstep(.1h, .6h, ao) * (1 - rug) * net;
                half fond = smoothstep(.35h, .95h, bouche - (moyen - .5h) * .35h); c += _Lueur.rgb * half3(1, fond, fond * fond) * fond * (.45h + .8h * large) + viande * _Lueur.rgb * (.09h + .46h * plaie) * (.22h + 1.1h * hv);
                return half4(Brume(c, i.ws), 1);
            }
            ENDHLSL
        }
        Pass
        {
            Tags { "LightMode"="ShadowCaster" }
            ColorMask 0 Cull Off
            HLSLPROGRAM
            #pragma vertex V
            #pragma fragment F
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Shadows.hlsl"
            CBUFFER_START(UnityPerMaterial) half4 _Dose, _Ivoire, _Lueur; half _Relief, _Reflet, _Bouts; CBUFFER_END
            float3 _LightDirection;
            struct A { float4 p : POSITION; half3 n : NORMAL; };
            float4 V(A i) : SV_POSITION { return ApplyShadowClamping(TransformWorldToHClip(ApplyShadowBias(TransformObjectToWorld(i.p.xyz), TransformObjectToWorldNormal(i.n), _LightDirection))); }
            half4 F() : SV_Target { return 0; }
            ENDHLSL
        }
    }
}
