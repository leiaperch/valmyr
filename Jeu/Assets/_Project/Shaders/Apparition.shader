Shader "Valmyr/Apparition"
{
    Properties
    {
        [NoScaleOffset] _Bruit ("Bruit", 2D) = "gray" {}
        _Ombre ("Assombrissement par rapport a la brume", Range(0,1)) = .34
        _Voile ("Part de brume devant elle", Range(0,1)) = 1
        _Pres ("Distance ou elle a disparu, en metres", Float) = 8
        _Loin ("Distance ou elle est entiere, en metres", Float) = 13.5
        _Centre ("Centre du corps", Vector) = (0,0,0,0)
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Transparent" "Queue"="Transparent+5" }
        HLSLINCLUDE
        #include "Valmyr.hlsl"
        TEXTURE2D(_Bruit); SAMPLER(sampler_Bruit);
        CBUFFER_START(UnityPerMaterial) float4 _Centre; float _Pres, _Loin; half _Ombre, _Voile; CBUFFER_END
        half Presence() { return smoothstep(_Pres, _Loin, distance(_WorldSpaceCameraPos.xz, _Centre.xz)); }
        ENDHLSL
        Pass // profondeur seule : une silhouette sans plis visibles en transparence
        {
            Tags { "LightMode"="SRPDefaultUnlit" }
            ColorMask 0 Cull Off
            HLSLPROGRAM
            #pragma vertex V
            #pragma fragment F
            float4 V(float4 p : POSITION) : SV_POSITION { return TransformWorldToHClip(TransformObjectToWorld(p.xyz)); }
            half4 F() : SV_Target { clip(Presence() - .01h); return 0; }
            ENDHLSL
        }
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            Blend SrcAlpha OneMinusSrcAlpha ZWrite Off Cull Off
            Offset -1, -1
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex V
            #pragma fragment F
            struct A { float4 p : POSITION; half3 n : NORMAL; }; struct I { float4 p : SV_POSITION; float3 ws : TEXCOORD0; half3 n : TEXCOORD1; };
            I V(A i) { I o; o.ws = TransformObjectToWorld(i.p.xyz); o.p = TransformWorldToHClip(o.ws); o.n = TransformObjectToWorldNormal(i.n); return o; }
            half4 F(I i) : SV_Target
            {
                half la = Presence(); float2 q = float2(i.ws.x + i.ws.z, i.ws.y) * .55 + float2(_VVent.w * .02, -_VVent.w * .035);
                half n = SAMPLE_TEXTURE2D(_Bruit, sampler_Bruit, q).r * .6h + SAMPLE_TEXTURE2D(_Bruit, sampler_Bruit, q * 2.7 + .37).r * .4h; half h = saturate((i.ws.y - _Centre.y) / 1.8);
                half a = smoothstep(0, .35h, la * 1.5h - .42h * n - .35h * (1 - la) * (1 - h)) * lerp(.35h, 1, smoothstep(0, .35h, h));
                half3 c = _VBrume.rgb * _Ombre * (1 + .5h * saturate(normalize(i.n).y));
                return half4(lerp(c, Brume(c, i.ws), _Voile), a * .94h);
            }
            ENDHLSL
        }
    }
}
