// PC seulement : lit la couleur et la profondeur de l'ecran.
Shader "Valmyr/Marais"
{
    Properties
    {
        [NoScaleOffset] _Bruit ("Bruit", 2D) = "gray" {}
        _Absorption ("Absorption par metre, rouge en couche mince", Vector) = (1.15, 4.6, 5.6, 1)
        _Trouble ("Couleur de l'eau profonde", Vector) = (.020, .0055, .0045, 1)
        _Film ("Couleur du film gras", Vector) = (.050, .046, .030, 1)
        _Couvert ("Part de l'eau couverte de film", Range(0,1)) = .42
        _Rides ("Hauteur des vaguelettes", Range(0,1)) = .3
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="Transparent-20" "RenderType"="Transparent" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            ZWrite On
            HLSLPROGRAM
            #pragma vertex V
            #pragma fragment F
            #pragma multi_compile_fragment _ _MAIN_LIGHT_SHADOWS_CASCADE
            #include "Valmyr.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareOpaqueTexture.hlsl"
            #define PAS_REFLET 11
            TEXTURE2D(_Bruit); SAMPLER(sampler_Bruit);
            float4 _VSillages[8]; // xy : marcheur, z : force
            CBUFFER_START(UnityPerMaterial) half4 _Absorption, _Trouble, _Film; half _Couvert, _Rides; CBUFFER_END
            struct A { float4 p : POSITION; }; struct I { float4 p : SV_POSITION; float3 ws : TEXCOORD0; };
            I V(A i) { I o; o.ws = TransformObjectToWorld(i.p.xyz); o.p = TransformWorldToHClip(o.ws); return o; }

            half2 Pente(float2 p, float t)
            {
                float2 q = p + .35 * sin(p.yx * .8 + t * .3);
                half2 s = half2(cos(q.x * 2.1 + q.y * 1.3 + t * .9), cos(q.y * 2.7 - q.x * 1.1 - t * .8)) * .35h + half2(cos(q.x * 6.7 - q.y * 3.9 + t * 1.9), cos(q.y * 7.3 + q.x * 4.3 + t * 1.6)) * .22h;
                for (int k = 0; k < 8; k++)
                {
                    float2 d = p - _VSillages[k].xy; float r2 = dot(d, d); if (r2 > 9 || _VSillages[k].z <= 0) continue;
                    float r = sqrt(r2) + .001; s += d / r * (sin(r * 17 - t * 6.5) * exp(-r * 1.5) * smoothstep(.12, .35, r) * 2.6 * _VSillages[k].z);
                }
                return s;
            }

            half3 Scene(float2 uv) { return SampleSceneColor(uv).rgb; }

            // Hors de l'image : on prolonge le bord, puis le ciel moyen quand le rayon sort loin par le haut.
            half3 Bord(float2 uv, half3 secours) { return lerp(Scene(clamp(uv, .004, .996)), secours, saturate(max(uv.y - 1, max(abs(uv.x - .5) - .5, 0) * .5) * 2.5)); }

            half3 Reflet(float3 ws, half3 l, half3 secours, float grain)
            {
                float pas = .22; float d = pas * (.5 + grain); float2 uv = 0;
                UNITY_LOOP for (int k = 0; k < PAS_REFLET; k++)
                {
                    float4 c = TransformWorldToHClip(ws + l * d); if (c.w < .05) return secours;
                    uv = c.xy / c.w * .5 + .5; uv.y = _ProjectionParams.x < 0 ? 1 - uv.y : uv.y; if (any(uv != saturate(uv))) return Bord(uv, secours);
                    float z = LinearEyeDepth(SampleSceneDepth(uv), _ZBufferParams); if (z < c.w && c.w - z < pas * 1.6 + .15) break;
                    pas *= 1.85; d += pas;
                }
                return Scene(uv);
            }

            half4 F(I i) : SV_Target
            {
                float t = _VVent.w; float3 vue = _WorldSpaceCameraPos - i.ws; float loin = length(vue); half3 v = vue / loin; half calme = 1 / (1 + loin * .05h);
                half2 s = Pente(i.ws.xz, t) * _Rides * calme; half3 n = normalize(half3(-s.x * .16h, 1, -s.y * .16h));
                float2 uv = i.p.xy / _ScaledScreenParams.xy; float oeil = i.p.w;
                float2 tordu = uv + n.xz * .10 / (1 + oeil * .25); float fond = LinearEyeDepth(SampleSceneDepth(tordu), _ZBufferParams);
                if (fond < oeil) { tordu = uv; fond = LinearEyeDepth(SampleSceneDepth(uv), _ZBufferParams); }
                float trajet = max(0, (fond - oeil) * loin / oeil); half3 passe = exp(-_Absorption.rgb * min(trajet, 12));
                Light soleil = GetMainLight(TransformWorldToShadowCoord(i.ws)); half3 ambiant = lerp(_VBas.rgb, _VHaut.rgb, .8h) + soleil.color * (.35h * soleil.shadowAttenuation * saturate(soleil.direction.y * 4));
                half3 eau = Scene(tordu) * passe + _Trouble.rgb * ambiant * 2.2h * (1 - passe);

                half3 l = reflect(-v, n); l.y = max(l.y, .015h); l = normalize(l); half vers = saturate(dot(l, _VFeu.xyz)); half3 ciel = lerp(_VHaut.rgb * half3(.19h, .145h, .14h), _VBrumeFeu.rgb * 1.1h, vers * vers * vers);
                float grain = frac(52.9829189 * frac(dot(i.p.xy, float2(.06711056, .00583715)))); half fr = .03h + .97h * pow(1 - saturate(dot(n, v)), 5);
                half3 c = lerp(eau, Reflet(i.ws, l, ciel, grain * .6), fr);

                float2 p = i.ws.xz; half g = SAMPLE_TEXTURE2D(_Bruit, sampler_Bruit, p * .021 + float2(t * .0006, 0)).r, m = SAMPLE_TEXTURE2D(_Bruit, sampler_Bruit, p * .13 + g * .2).r, f = SAMPLE_TEXTURE2D(_Bruit, sampler_Bruit, p * .9 + s * .02).r;
                half ouvert = 0; for (int k = 0; k < 8; k++) { float2 d = p - _VSillages[k].xy; ouvert = max(ouvert, _VSillages[k].z * smoothstep(1.1, .3, length(d))); }
                half film = smoothstep(1 - _Couvert, 1.16h - _Couvert, g * .55h + m * .33h + f * .22h + .10h * smoothstep(.35, .02, trajet)) * (1 - ouvert) * smoothstep(.0, .03, trajet);
                half3 peau = _Film.rgb * (.55h + .9h * f) * (ambiant * 1.5h + soleil.color * (.45h * soleil.shadowAttenuation * saturate(soleil.direction.y * 3))) * 1.8h; c = lerp(c, peau + c * .18h, film * .82h);
                return half4(Brume(c, i.ws), 1);
            }
            ENDHLSL
        }
    }
}
