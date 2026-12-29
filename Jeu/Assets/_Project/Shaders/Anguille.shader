// Anguille qui rampe : ondulation le long du corps (couleur g : queue 0, tete 1).
Shader "Valmyr/Anguille"
{
    Properties { _Dos ("Dos", Vector) = (.030,.032,.024,1) _Ventre ("Ventre", Vector) = (.16,.13,.085,1) }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma vertex V
            #pragma fragment F
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS_CASCADE
            #include "Valmyr.hlsl"
            CBUFFER_START(UnityPerMaterial) half4 _Dos, _Ventre; CBUFFER_END
            struct A { float4 p : POSITION; float3 n : NORMAL; half4 c : COLOR; }; struct I { float4 p : SV_POSITION; float3 ws : TEXCOORD0; half3 n : TEXCOORD1; half3 c : TEXCOORD2; };
            I V(A i)
            {
                I o; float3 pied = float3(UNITY_MATRIX_M._m03, UNITY_MATRIX_M._m13, UNITY_MATRIX_M._m23); float ph = frac(sin(dot(round(length(UNITY_MATRIX_M._m00_m10_m20) * 1000), 12.9898)) * 43758.5) * 6.28;
                float a = i.p.x * 13 - _VVent.w * 4.2 + ph, k = .075 * (1.15 - .75 * i.c.g); float3 p = i.p.xyz; p.z += k * sin(a); float pente = k * 13 * cos(a); float3 n = normalize(float3(i.n.x - pente * i.n.z, i.n.y, i.n.z));
                o.ws = TransformObjectToWorld(p); o.p = TransformWorldToHClip(o.ws); o.n = TransformObjectToWorldNormal(n); o.c = lerp(_Ventre.rgb, _Dos.rgb, smoothstep(.25h, .6h, i.c.b)); return o;
            }
            half4 F(I i) : SV_Target { return half4(Brume(Eclaire(i.c, normalize(i.n), i.ws, 1, 1, .16h, 0, .2h), i.ws), 1); }
            ENDHLSL
        }
    }
}
