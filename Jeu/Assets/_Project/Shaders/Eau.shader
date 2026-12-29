Shader "Valmyr/Eau"
{
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="Geometry+20" "RenderType"="Opaque" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma vertex V
            #pragma fragment F
            #include "Valmyr.hlsl"
            struct A { float4 p : POSITION; half3 n : NORMAL; }; struct I { float4 p : SV_POSITION; float3 ws : TEXCOORD0; };
            I V(A i) { I o; o.ws = TransformObjectToWorld(i.p.xyz); o.p = TransformWorldToHClip(o.ws); return o; }
            half4 F(I i) : SV_Target
            {
                float2 p = i.ws.xz * 7; float2 c = floor(p), h = frac(sin(float2(dot(c, float2(127.1, 311.7)), dot(c, float2(269.5, 183.3)))) * 43758.5453); float k = frac(_VVent.w * 1.3 + h.x + h.y * 3); float2 q = frac(p) - .3 - .4 * h; float r = length(q) + 1e-4;
                half2 rond = q / r * (sin((r - k * .32) * 60) * smoothstep(.08, 0, abs(r - k * .32)) * (1 - k)) * _VPluie.y; half3 n = normalize(half3(rond.x * .3h, 1, rond.y * .3h));
                half3 v = normalize(_WorldSpaceCameraPos - i.ws), l = reflect(-v, n); half fr = .06h + .94h * pow(1 - saturate(dot(n, v)), 4); half vers = saturate(dot(l, _VFeu.xyz));
                half3 ciel = lerp(_VHaut.rgb * .5h, _VBrumeFeu.rgb * 1.6h, vers * vers * vers) + _VEclair.rgb * .3h; return half4(Brume(half3(.008, .010, .012) + ciel * fr, i.ws), 1);
            }
            ENDHLSL
        }
    }
}
