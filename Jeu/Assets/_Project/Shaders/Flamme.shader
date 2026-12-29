Shader "Valmyr/Flamme"
{
    Properties
    {
        [HDR] _Coeur ("Coeur", Color) = (6,3.6,1.7,1)
        [HDR] _Halo ("Halo", Color) = (.5,.24,.09,1)
        _Taille ("Demi-largeur du halo (m)", Float) = .42
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="Transparent" "RenderType"="Transparent" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            Blend One One ZWrite Off Cull Off
            HLSLPROGRAM
            #pragma vertex V
            #pragma fragment F
            #include "Valmyr.hlsl"
            CBUFFER_START(UnityPerMaterial) half4 _Coeur, _Halo; float _Taille; CBUFFER_END
            struct I { float4 p : SV_POSITION; float2 uv : TEXCOORD0; };
            I V(float4 p : POSITION)
            {
                I o; float3 c = TransformObjectToWorld(float3(0, 0, 0)), v = normalize(_WorldSpaceCameraPos - c), d = normalize(cross(float3(0, 1, 0), v)), h = cross(v, d);
                o.uv = p.xy * 2; o.p = TransformWorldToHClip(c + (d * o.uv.x + h * o.uv.y) * _Taille + v * .02); return o;
            }
            half4 F(I i) : SV_Target
            {
                half2 m = i.uv * _Taille; half y = saturate((m.y + .035h) / .11h); half large = .019h * sqrt(y) * (1 - y) * 2.6h;
                half flamme = smoothstep(large, large * .35h, abs(m.x)) * step(.001h, y) * step(y, .999h); half r = saturate(1 - length(i.uv));
                return half4((_Coeur.rgb * flamme + _Halo.rgb * r * r * r * r) * _VLampe.w, 1);
            }
            ENDHLSL
        }
    }
}
