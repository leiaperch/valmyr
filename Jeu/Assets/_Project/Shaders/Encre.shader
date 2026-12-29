Shader "Valmyr/Encre"
{
    Properties { [NoScaleOffset] _BaseMap ("Ecriture", 2D) = "white" {} [HideInInspector] _De ("Source", Float) = 0 [HideInInspector] _Vers ("Support", Float) = 3 _Force ("Force", Range(0,1)) = .9 _Gain ("Gain sur le support, 0 encre, 5 chaux", Range(0,8)) = 0 _Couleur ("Teinte du depot", Vector) = (1,1,1,1) }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="Transparent-50" "RenderType"="Transparent" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            Blend [_De] [_Vers] ZWrite Off Offset -1, -1
            HLSLPROGRAM
            #pragma vertex V
            #pragma fragment F
            #include "Valmyr.hlsl"
            TEXTURE2D(_BaseMap); SAMPLER(sampler_BaseMap);
            CBUFFER_START(UnityPerMaterial) half _Force, _Gain, _De, _Vers; half4 _Couleur; CBUFFER_END
            struct A { float4 p : POSITION; float2 uv : TEXCOORD0; }; struct I { float4 p : SV_POSITION; float2 uv : TEXCOORD0; };
            I V(A i) { I o; o.p = TransformObjectToHClip(i.p.xyz); o.uv = i.uv; return o; }
            // Un facteur de fusion se borne a 1 : l'encre sombre multiplie le support (Zero SrcColor), l'encre claire lui ajoute sa part (DstColor One).
            half4 F(I i) : SV_Target
            {
                half a = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, i.uv).a * _Force;
                half3 teinte = _Gain * _Couleur.rgb;
                return half4(_Vers == 1 ? max(0, teinte - 1) * a : lerp(half3(1, 1, 1), teinte, a), 1);
            }
            ENDHLSL
        }
    }
}
