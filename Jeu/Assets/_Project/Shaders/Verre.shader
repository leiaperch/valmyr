Shader "Valmyr/Verre"
{
    Properties { _Teinte ("Teinte", Vector) = (.05,.05,.045,.35) }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="Transparent" "RenderType"="Transparent" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            Blend SrcAlpha OneMinusSrcAlpha ZWrite Off Cull Off
            HLSLPROGRAM
            #pragma vertex V
            #pragma fragment F
            #include "Valmyr.hlsl"
            CBUFFER_START(UnityPerMaterial) half4 _Teinte; CBUFFER_END
            struct A { float4 p : POSITION; half3 n : NORMAL; }; struct I { float4 p : SV_POSITION; float3 ws : TEXCOORD0; half3 n : TEXCOORD1; };
            I V(A i) { I o; o.ws = TransformObjectToWorld(i.p.xyz); o.p = TransformWorldToHClip(o.ws); o.n = TransformObjectToWorldNormal(i.n); return o; }
            half4 F(I i) : SV_Target
            {
                half3 v = normalize(_WorldSpaceCameraPos - i.ws), n = normalize(i.n); half fr = pow(1 - abs(dot(n, v)), 3); half3 r = lerp(_VBrume.rgb, _VBrumeFeu.rgb * 2, pow(saturate(dot(reflect(-v, n), _VFeu.xyz)), 3));
                return half4(lerp(_Teinte.rgb, r, .25h + .75h * fr), saturate(_Teinte.a + fr * .5h));
            }
            ENDHLSL
        }
    }
}
