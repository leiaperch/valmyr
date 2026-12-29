Shader "Valmyr/Flocon"
{
    Properties { }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="Transparent+10" "RenderType"="Transparent" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            Blend SrcAlpha OneMinusSrcAlpha ZWrite Off Cull Off
            HLSLPROGRAM
            #pragma vertex V
            #pragma fragment F
            #include "Valmyr.hlsl"
            struct A { float4 p : POSITION; float2 uv : TEXCOORD0; half4 c : COLOR; }; struct I { float4 p : SV_POSITION; float2 uv : TEXCOORD0; half4 c : TEXCOORD1; };
            I V(A i) { I o; float3 w = TransformObjectToWorld(i.p.xyz); o.p = TransformWorldToHClip(w); o.uv = i.uv * 2 - 1; half vers = saturate(dot(normalize(w - _WorldSpaceCameraPos), _VFeu.xyz)); o.c = half4(i.c.rgb * (_VHaut.rgb * 1.5h + _VBrumeFeu.rgb * vers * 1.5h + _VEclair.rgb * .3h), i.c.a); return o; }
            half4 F(I i) : SV_Target { return half4(i.c.rgb, i.c.a * saturate(1.6 - 1.6 * dot(i.uv, i.uv))); }
            ENDHLSL
        }
    }
}
