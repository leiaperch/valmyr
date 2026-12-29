Shader "Valmyr/Foudre"
{
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="Transparent-60" "RenderType"="Transparent" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            Blend One One ZWrite Off Cull Off
            HLSLPROGRAM
            #pragma vertex V
            #pragma fragment F
            #include "Valmyr.hlsl"
            struct A { float4 p : POSITION; float2 uv : TEXCOORD0; half4 c : COLOR; }; struct I { float4 p : SV_POSITION; half3 u : TEXCOORD0; };
            I V(A i) { I o; o.p = TransformObjectToHClip(i.p.xyz); o.u = half3(i.uv.x, i.c.r, i.uv.y); return o; }
            half4 F(I i) : SV_Target { half x = abs(i.u.x); half trait = exp(-x * x * 90) * 6 + exp(-x * 5) * .35h; return half4(half3(.72, .82, 1) * (trait * i.u.y * i.u.z * dot(_VEclair.rgb, .333h) * saturate(1.3h - x * 1.3h)), 1); }
            ENDHLSL
        }
    }
}
