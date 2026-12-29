Shader "Valmyr/Brasier"
{
    Properties { [NoScaleOffset] _Bruit ("Bruit", 2D) = "gray" {} _Coeur ("Coeur", Vector) = (7,3.1,.8,1) _Bord ("Bord", Vector) = (2.4,.46,.05,1) _Pied ("Hauteur ou la flamme se detache de sa base", Range(.1,.7)) = .1 }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="Transparent-40" "RenderType"="Transparent" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            Blend One One ZWrite Off Cull Off
            HLSLPROGRAM
            #pragma vertex V
            #pragma fragment F
            #include "Valmyr.hlsl"
            TEXTURE2D(_Bruit); SAMPLER(sampler_Bruit);
            CBUFFER_START(UnityPerMaterial) half4 _Coeur, _Bord; half _Pied; CBUFFER_END
            struct A { float4 p : POSITION; float2 uv : TEXCOORD0; half4 c : COLOR; };
            struct I { float4 p : SV_POSITION; float2 uv : TEXCOORD0; half3 c : TEXCOORD1; };
            I V(A i) { I o; o.p = TransformWorldToHClip(TransformObjectToWorld(i.p.xyz)); o.uv = i.uv; o.c = i.c.rgb; return o; }
            half4 F(I i) : SV_Target
            {
                float t = _VVent.w; half y = i.uv.y; float g = i.c.g * 11.7;
                half n = SAMPLE_TEXTURE2D(_Bruit, sampler_Bruit, float2(i.uv.x * .16 + g, y * .22 - t * .23 + g)).r, n2 = SAMPLE_TEXTURE2D(_Bruit, sampler_Bruit, float2(i.uv.x * .4 - g, y * .45 - t * .52)).r;
                half x = i.uv.x + (n - .5h) * 1.5h * y; half f = 1 - abs(x) * (1.05h + y) - y * .75h - n2 * .62h * (.35h + y);
                f = saturate(f * 1.9h) * smoothstep(0, .1h, y); f *= smoothstep(0, 1, saturate((y + (n2 - .5h) * (_Pied - .1h) * 1.6h) / _Pied)) * step(.101h, _Pied) + step(_Pied, .101h); return half4((_Bord.rgb * f + _Coeur.rgb * f * f * f) * i.c.r, 0);
            }
            ENDHLSL
        }
    }
}
