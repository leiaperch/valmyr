Shader "Valmyr/Herbe"
{
    Properties { _Pied ("Pied", Vector) = (.05,.045,.035,1) _Pointe ("Pointe", Vector) = (.24,.2,.14,1) _Modele ("Éclairage selon la forme", Range(0,1)) = 0 }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            Cull Off
            HLSLPROGRAM
            #pragma vertex V
            #pragma fragment F
            #pragma multi_compile_vertex _ _MAIN_LIGHT_SHADOWS_CASCADE
            #include "Valmyr.hlsl"
            CBUFFER_START(UnityPerMaterial) half4 _Pied, _Pointe; half _Modele; CBUFFER_END
            struct A { float4 p : POSITION; half3 n : NORMAL; half4 c : COLOR; float2 l : TEXCOORD0; };
            struct I { float4 p : SV_POSITION; half3 c : TEXCOORD0; };
            I V(A i)
            {
                I o; float3 w = TransformObjectToWorld(i.p.xyz);
                float large = length(i.l); // tiges qui donnent leur demi-largeur : tournées vers l'oeil
                if (large > 1e-5) { w.xz -= i.l; float2 d = normalize(w.xz - _WorldSpaceCameraPos.xz); w.xz += float2(-d.y, d.x) * (dot(i.l, float2(1, .37)) > 0 ? large : -large); }
                half h = i.c.b; float t = _VVent.w;
                float s = sin(t * 1.7 + dot(w.xz, _VVent.xy) * .55) * .6 + sin(t * 3.9 + w.x * 1.7 + w.z * 2.3) * .25 + .5; w.xz += _VVent.xy * (s * h * h * .16 * _VVent.z);
                o.p = TransformWorldToHClip(w); half3 alb = lerp(_Pied.rgb, _Pointe.rgb, h) * (.65h + .7h * i.c.g); half3 v = normalize(_WorldSpaceCameraPos - w);
                Light l = GetMainLight(TransformWorldToShadowCoord(w));
                if (_Modele > 0) { half3 n = TransformObjectToWorldNormal(i.n); half f = dot(n, l.direction); alb *= lerp(1, .42h + .3h * n.y + (f > 0 ? 1.15h * f : -.35h * f), _Modele); } // un peu de soleil traverse la paille
                half3 c = alb * (lerp(_VBas.rgb, _VHaut.rgb, .5h + .5h * h) * (.35h + .65h * h) + l.color * l.shadowAttenuation * h * (.35h + 1.1h * pow(saturate(dot(-v, l.direction)), 3)));
                o.c = Brume(c, w); return o;
            }
            half4 F(I i) : SV_Target { return half4(i.c, 1); }
            ENDHLSL
        }
    }
}
