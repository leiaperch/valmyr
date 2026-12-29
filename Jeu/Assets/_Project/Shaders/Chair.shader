Shader "Valmyr/Chair"
{
    Properties
    {
        [NoScaleOffset] _Peau ("Peau", 2D) = "white" {} [NoScaleOffset] _PeauN ("Normale", 2D) = "bump" {}
        [NoScaleOffset] _Grain ("Grain fin", 2D) = "white" {} [NoScaleOffset] _GrainN ("Normale", 2D) = "bump" {}
        [NoScaleOffset] _Bruit ("Bruit", 2D) = "gray" {}
        _Teinte ("Teinte", Vector) = (1,1,1,1)
        _Fulgure ("Lueur des cicatrices", Vector) = (.5,.72,1,1)
        _Reste ("Lueur entre deux eclairs", Range(0,1)) = .02
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex V
            #pragma fragment F
            #pragma multi_compile_fragment _ _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile_fragment _ _SHADOWS_SOFT
            #include "Valmyr.hlsl"
            TEXTURE2D(_Peau); SAMPLER(sampler_Peau); TEXTURE2D(_PeauN); TEXTURE2D(_Grain); TEXTURE2D(_GrainN); TEXTURE2D(_Bruit); SAMPLER(sampler_Bruit);
            CBUFFER_START(UnityPerMaterial) half4 _Teinte, _Fulgure; half _Reste; CBUFFER_END
            struct A { float4 p : POSITION; half3 n : NORMAL; half4 c : COLOR; };
            struct I { float4 p : SV_POSITION; float3 ws : TEXCOORD0; half3 n : TEXCOORD1; half3 c : TEXCOORD2; };
            I V(A i) { I o; o.ws = TransformObjectToWorld(i.p.xyz); o.p = TransformWorldToHClip(o.ws); o.n = TransformObjectToWorldNormal(i.n); o.c = i.c.rgb; return o; }
            half3 Trois(TEXTURE2D(t), float3 p, half3 w) { return SAMPLE_TEXTURE2D(t, sampler_Peau, p.zy).rgb * w.x + SAMPLE_TEXTURE2D(t, sampler_Peau, p.xz).rgb * w.y + SAMPLE_TEXTURE2D(t, sampler_Peau, p.xy).rgb * w.z; }
            half3 Relief(TEXTURE2D(t), float3 p, half3 w, half force)
            {
                half3 x = UnpackNormalScale(SAMPLE_TEXTURE2D(t, sampler_Peau, p.zy), force), y = UnpackNormalScale(SAMPLE_TEXTURE2D(t, sampler_Peau, p.xz), force), z = UnpackNormalScale(SAMPLE_TEXTURE2D(t, sampler_Peau, p.xy), force);
                return half3(0, x.y, x.x) * w.x + half3(y.x, 0, y.y) * w.y + half3(z.xy, 0) * w.z;
            }
            half4 F(I i) : SV_Target
            {
                half3 n = normalize(i.n), w = pow(abs(n), 5); w /= w.x + w.y + w.z; float d = distance(i.ws, _WorldSpaceCameraPos); half pres = smoothstep(26, 7, d);
                half3 peau = Trois(_Peau, i.ws * .23, w); half large = SAMPLE_TEXTURE2D(_Bruit, sampler_Bruit, float2(i.ws.x + i.ws.z, i.ws.y) * .037).r;
                half3 nn = n + Relief(_PeauN, i.ws * .23, w, 1.15h); half grain = dot(peau, half3(.3, .59, .11)); half3 alb = lerp(grain.xxx, peau, .35h) * _Teinte.rgb * (.6h + .8h * large);
                UNITY_BRANCH if (pres > 0) { nn += Relief(_GrainN, i.ws * .92, w, .8h) * pres; alb *= lerp(1, .55h + 2.4h * Trois(_Grain, i.ws * .92, w).g, pres * .6h); }
                nn = normalize(nn);
                // Coulures de pluie le long des chairs, et suie dans les creux.
                half coule = SAMPLE_TEXTURE2D(_Bruit, sampler_Bruit, float2((i.ws.x + i.ws.z) * .31, i.ws.y * .021 + _VVent.w * .004)).g; half raide = saturate(1.15h - abs(n.y) * 1.2h);
                alb *= 1 - .45h * raide * smoothstep(.45h, .75h, coule); alb *= lerp(.5h, 1, smoothstep(.05h, .5h, i.c.r));
                half cic = smoothstep(.25h, .8h, i.c.g + (grain - .12h) * .8h); alb = lerp(alb, half3(.035, .032, .036), cic * .8h);
                half3 c = Eclaire(alb, nn, i.ws, i.c.r, i.c.b * .45h, lerp(.78h, .5h, raide * coule), 0, .35h);
                half vie = _Reste * (.6h + .4h * sin(_VVent.w * .7 + i.ws.y * .4)) + .55h * dot(_VEclair.rgb, .333h); c += _Fulgure.rgb * (cic * vie);
                return half4(Brume(c, i.ws), 1);
            }
            ENDHLSL
        }
    }
}
