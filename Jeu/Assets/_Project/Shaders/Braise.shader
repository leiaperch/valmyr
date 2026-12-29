Shader "Valmyr/Braise"
{
    Properties
    {
        [NoScaleOffset] _Bruit ("Bruit", 2D) = "gray" {}
        _Coeur ("Fentes en fusion", Vector) = (5.2,1.5,.26,1)
        _Croute ("Croute refroidie", Vector) = (.20,.022,.008,1)
        _Reglage ("Echelle par metre, derive, part de croute, battement", Vector) = (.23,.012,.5,.18)
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="Geometry" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            Cull Off
            HLSLPROGRAM
            #pragma vertex V
            #pragma fragment F
            #include "Valmyr.hlsl"
            TEXTURE2D(_Bruit); SAMPLER(sampler_Bruit);
            CBUFFER_START(UnityPerMaterial) half4 _Coeur, _Croute; float4 _Reglage; CBUFFER_END
            struct A { float4 p : POSITION; half3 n : NORMAL; }; struct I { float4 p : SV_POSITION; float3 ws : TEXCOORD0; half3 n : TEXCOORD1; };
            I V(A i) { I o; o.ws = TransformObjectToWorld(i.p.xyz); o.n = TransformObjectToWorldNormal(i.n); o.p = TransformWorldToHClip(o.ws); return o; }
            half4 F(I i) : SV_Target
            {
                float2 q = abs(i.n.y) > .5 ? i.ws.xz : float2(i.ws.x + i.ws.z, i.ws.y); float t = _VVent.w; q *= _Reglage.x;
                half a = SAMPLE_TEXTURE2D(_Bruit, sampler_Bruit, q + t * _Reglage.y).r, b = SAMPLE_TEXTURE2D(_Bruit, sampler_Bruit, q * 2.7 - t * _Reglage.y * .6).r;
                half fente = smoothstep(_Reglage.z + .16h, _Reglage.z - .16h, abs(a - .5h) * 2.4h + b * .55h); half bat = 1 + _Reglage.w * sin(t * 1.7 + a * 9);
                return half4(Brume(lerp(_Croute.rgb, _Coeur.rgb, fente * fente) * bat, i.ws), 1);
            }
            ENDHLSL
        }
    }
}
