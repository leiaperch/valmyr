Shader "Valmyr/Touffe"
{
    Properties { _BaseMap ("Touffe, transparence dans l'alpha", 2D) = "white" {} _Force ("Clarté", Float) = 1 _Contre ("Lumière traversée à contre-jour", Float) = 1.6 }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="TransparentCutout" "Queue"="AlphaTest" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            Cull Off
            HLSLPROGRAM
            #pragma vertex V
            #pragma fragment F
            #pragma multi_compile_vertex _ _MAIN_LIGHT_SHADOWS_CASCADE
            #include "Valmyr.hlsl"
            TEXTURE2D(_BaseMap); SAMPLER(sampler_BaseMap);
            CBUFFER_START(UnityPerMaterial) half _Force, _Contre; CBUFFER_END
            struct A { float4 p : POSITION; half4 c : COLOR; float2 uv : TEXCOORD0; };
            struct I { float4 p : SV_POSITION; float2 uv : TEXCOORD0; half3 e : TEXCOORD1; float3 w : TEXCOORD2; };
            I V(A i)
            {
                I o; float3 w = TransformObjectToWorld(i.p.xyz); half h = i.c.b; float t = _VVent.w; // h : hauteur le long de la tige
                float houle = sin(t * .9 - dot(w.xz, _VVent.xy) * .16 + sin(w.z * .07) * 1.4), fremit = sin(t * 3.1 + w.x * 1.3 + w.z * 1.9);
                w.xz += _VVent.xy * ((houle * .5 + .35 + fremit * .12) * h * h * .2 * _VVent.z); w.y -= saturate(houle) * h * h * .05;
                Light l = GetMainLight(TransformWorldToShadowCoord(w)); half3 v = normalize(_WorldSpaceCameraPos - w); half face = pow(saturate(dot(-v, l.direction)), 4);
                o.e = (lerp(_VBas.rgb, _VHaut.rgb, .3h + .7h * h) * (.22h + .78h * h) + l.color * l.shadowAttenuation * h * h * (.3h + _Contre * face)) * ((.72h + .56h * i.c.g) * _Force);
                o.p = TransformWorldToHClip(w); o.uv = i.uv; o.w = w; return o;
            }
            half4 F(I i) : SV_Target { half4 t = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, i.uv); clip(t.a - .38h); return half4(Brume(t.rgb * i.e, i.w), 1); }
            ENDHLSL
        }
    }
}
