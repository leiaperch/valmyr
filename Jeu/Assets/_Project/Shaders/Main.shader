Shader "Valmyr/Main"
{
    Properties
    {
        [NoScaleOffset] _Grain ("Grain", 2D) = "gray" {} [NoScaleOffset] _GrainN ("Normale du grain", 2D) = "bump" {}
        _Pas ("Repetitions par metre", Float) = 7
        _Contraste ("Contraste du grain", Range(0,2)) = .5
        _Relief ("Relief", Range(0,2)) = .6
        _Rugosite ("Rugosite", Range(0,1)) = .62
        _Metal ("Metal", Range(0,1)) = 0
        _Lisere ("Lisere a contre-jour", Range(0,1)) = .3
        _Ciel ("Ciel visible", Range(0,1)) = .6
        _Spectre ("Avancee vers le spectre, posee par Mains.cs", Range(0,1)) = 0
        _Part ("Part que le spectre peut prendre : 0 reste solide", Range(0,1)) = 1
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Transparent" "Queue"="Transparent+30" }
        Pass // profondeur seule : une main transparente ne montre ni son dos ni l'interieur de la manche
        {
            Tags { "LightMode"="SRPDefaultUnlit" }
            ColorMask 0
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex V
            #pragma fragment F
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            CBUFFER_START(UnityPerMaterial) half _Pas, _Contraste, _Relief, _Rugosite, _Metal, _Lisere, _Ciel, _Spectre, _Part; CBUFFER_END
            float4 V(float4 p : POSITION) : SV_POSITION { return TransformWorldToHClip(TransformObjectToWorld(p.xyz)); }
            half4 F() : SV_Target { return 0; }
            ENDHLSL
        }
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            Blend SrcAlpha OneMinusSrcAlpha ZWrite Off
            Offset -1, -1
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex V
            #pragma fragment F
            #pragma multi_compile_fragment _ _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile_fragment _ _SHADOWS_SOFT
            #include "Valmyr.hlsl"
            TEXTURE2D(_Grain); SAMPLER(sampler_Grain); TEXTURE2D(_GrainN);
            CBUFFER_START(UnityPerMaterial) half _Pas, _Contraste, _Relief, _Rugosite, _Metal, _Lisere, _Ciel, _Spectre, _Part; CBUFFER_END
            half Grain(float3 p, half3 w) { return dot(SAMPLE_TEXTURE2D(_Grain, sampler_Grain, p.zy).rgb * w.x + SAMPLE_TEXTURE2D(_Grain, sampler_Grain, p.xz).rgb * w.y + SAMPLE_TEXTURE2D(_Grain, sampler_Grain, p.xy).rgb * w.z, half3(.3, .59, .11)); }
            struct A { float4 p : POSITION; half3 n : NORMAL; half4 c : COLOR; };
            struct I { float4 p : SV_POSITION; float3 ws : TEXCOORD0; half3 n : TEXCOORD1; half3 c : TEXCOORD2; float3 o : TEXCOORD3; half3 on : TEXCOORD4; };
            I V(A i) { I o; o.ws = TransformObjectToWorld(i.p.xyz); o.p = TransformWorldToHClip(o.ws); o.n = TransformObjectToWorldNormal(i.n); o.c = i.c.rgb; o.o = i.p.xyz; o.on = i.n; return o; }
            half4 F(I i) : SV_Target
            {
                half3 w = pow(abs(normalize(i.on)), 5); w /= w.x + w.y + w.z; float3 p = i.o * _Pas;
                half g = Grain(p, w);
                half3 x = UnpackNormalScale(SAMPLE_TEXTURE2D(_GrainN, sampler_Grain, p.zy), _Relief), y = UnpackNormalScale(SAMPLE_TEXTURE2D(_GrainN, sampler_Grain, p.xz), _Relief), z = UnpackNormalScale(SAMPLE_TEXTURE2D(_GrainN, sampler_Grain, p.xy), _Relief);
                half3 n = normalize(i.n + TransformObjectToWorldDir(half3(0, x.y, x.x) * w.x + half3(y.x, 0, y.y) * w.y + half3(z.xy, 0) * w.z, false) * rcp(max(length(unity_ObjectToWorld._m00_m10_m20), .001)));
                half3 alb = i.c * lerp(1, .4h + 3.2h * g, _Contraste);
                half s = pow(saturate(_Spectre), .75h) * _Part; alb = lerp(alb, dot(alb, half3(.3, .59, .11)) * half3(.86, 1, 1.08), saturate(s * 1.5h));
                half3 c = Brume(Eclaire(alb, n, i.ws, _Ciel, _Ciel * .06h, _Rugosite, _Metal, _Lisere), i.ws);
                // La chair s'efface de face, le contour reste, et un voile froid monte des doigts vers le poignet.
                half bord = 1 - saturate(dot(n, normalize(_WorldSpaceCameraPos - i.ws))); bord *= bord; half voile = saturate(4.2h * Grain(i.o * 2.6 - float3(0, 0, _VVent.w * .035), w) - .1h) * saturate(4.2h * Grain(i.o * 4.1 + float3(_VVent.w * .021, 0, -_VVent.w * .05), w));
                c += (_VHaut.rgb * .55h + half3(.030, .042, .050)) * (s * (bord * 1.5h + voile * .55h));
                return half4(c, saturate(lerp(1, .10h + .34h * voile + .95h * bord, s)));
            }
            ENDHLSL
        }
    }
}
