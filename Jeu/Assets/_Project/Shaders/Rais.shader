Shader "Valmyr/Rais"
{
    // Rayons du soleil dans la fumee : marche du regard dans la carte d'ombre lointaine. PC seulement, lit la profondeur.
    Properties { _Force ("Force", Float) = .7 _Hauteur ("Hauteur de la fumee (m)", Float) = 26 _Portee ("Portee (m)", Float) = 190 _Halo ("Eblouissement", Float) = .3 _Flou ("Etalement du bord des ombres (m)", Float) = 0 _Egal ("Part renvoyee dans toutes les directions", Range(0,1)) = .035 }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="Transparent+50" "RenderType"="Transparent" "IgnoreProjector"="True" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            Blend One OneMinusSrcAlpha ZWrite Off ZTest Always Cull Off
            HLSLPROGRAM
            #pragma target 5.0
            #pragma vertex V
            #pragma fragment F
            #include "Valmyr.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"
            #define PAS 14
            CBUFFER_START(UnityPerMaterial) float _Force, _Hauteur, _Portee, _Halo, _Flou, _Egal; CBUFFER_END
            struct I { float4 p : SV_POSITION; half vu : TEXCOORD0; };
            I V(float4 p : POSITION) { I o; o.p = float4(p.xy, UNITY_NEAR_CLIP_VALUE, 1); half v = 0; [unroll] for (int i = -2; i <= 2; i++) v += AuSoleil(_WorldSpaceCameraPos + float3(i * .8, i * .35, 0), .8); o.vu = v * .2h; return o; }
            half4 F(I i) : SV_Target
            {
                float2 uv = GetNormalizedScreenSpaceUV(i.p); float z = SampleSceneDepth(uv); float3 ws = ComputeWorldSpacePosition(uv, z, UNITY_MATRIX_I_VP);
                float3 v = ws - _WorldSpaceCameraPos; float d = length(v); v /= d; float fin = min(d, _Portee);
                // quatre departs differents par bloc de 2 x 2 pixels, moyennes ensuite par les derivees : 4 x PAS echantillons percus
                uint2 px = (uint2)i.p.xy; float2 cote = float2(px & 1); float grain = (cote.x + 2 * abs(cote.x - cote.y) + InterleavedGradientNoise(px / 2, 0)) * .25; half somme = 0, plein = 0, opaque = 0; float avant = 0;
                [loop] for (int k = 0; k < PAS; k++)
                {
                    float t = (k + grain) / PAS; t = fin * t * (.35 + .65 * t); float3 p = _WorldSpaceCameraPos + v * t; float dt = t - avant; avant = t;
                    float2 q = p.xz * .045 - _VVent.xy * _VVent.w * .012 + p.y * .03; half volute = .72h + .5h * sin(q.x + 1.7 * sin(q.y * 1.3 + .6)) * sin(q.y - .8 * sin(q.x * 1.7));
                    half dense = exp(-max(p.y, 0) / _Hauteur) * volute * dt; half passe = dense * exp(-t * .004); somme += passe * AuSoleil(p + float3(_Flou * (2 * frac(k * .618 + grain) - 1), 0, 0), 2.4); plein += passe; opaque += dense;
                }
                half2 lisse = half2(somme, plein); half2 sens = .5h - cote;
                if (abs(ddx_fine(d)) + abs(ddy_fine(d)) < d * .08) { lisse += ddx_fine(lisse) * sens.x; lisse += ddy_fine(lisse) * sens.y; }
                half part = lisse.x / max(lisse.y, .001h); somme = lisse.x * lerp(.35h, 1.25h, part * part);
                half c = dot(v, _VFeu.xyz); half phase = _Egal + .16h * pow(saturate(c), 5) + .55h * pow(saturate(c), 36);
                half3 rouge = lerp(half3(1, .1h, .035h), half3(1, .3h, .09h), pow(saturate(c), 22)); half ang = acos(min(c, .99999h)) * 57.3h;
                half3 o = rouge * (somme * phase * _Force * .06h) + _VSoleil.rgb * (_Halo * i.vu * (exp(-ang / 7) * .16h + exp(-ang / 20) * .035h));
                return half4(o, saturate(opaque * .0011h));
            }
            ENDHLSL
        }
    }
}
