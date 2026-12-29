Shader "Valmyr/Fumee"
{
    Properties
    {
        [NoScaleOffset] _Bruit ("Bruit", 2D) = "gray" {}
        _Sombre ("Fumee dans l'ombre", Vector) = (.016,.012,.013,1)
        _Eclairee ("Fumee eclairee par le feu", Vector) = (1.25,.36,.085,1)
        _Echelle ("Metres par motif", Float) = 90
        _Vitesse ("Montee (m/s)", Float) = 5
        _Portee ("Part de la hauteur ou monte la lumiere", Float) = .3
        _Dense ("Densite", Float) = 1
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="Transparent-50" "RenderType"="Transparent" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            Blend One OneMinusSrcAlpha ZWrite Off Cull Off
            HLSLPROGRAM
            #pragma vertex V
            #pragma fragment F
            #include "Valmyr.hlsl"
            TEXTURE2D(_Bruit); SAMPLER(sampler_Bruit);
            CBUFFER_START(UnityPerMaterial) half4 _Sombre, _Eclairee; float _Echelle, _Vitesse; half _Portee, _Dense; CBUFFER_END
            struct A { float4 p : POSITION; float2 uv : TEXCOORD0; half4 c : COLOR; };
            struct I { float4 p : SV_POSITION; float2 uv : TEXCOORD0; half3 c : TEXCOORD1; float2 m : TEXCOORD2; };
            I V(A i) { I o; float3 w = TransformObjectToWorld(i.p.xyz); o.p = TransformWorldToHClip(w); o.uv = i.uv; o.c = i.c.rgb; o.m = i.p.xy / _Echelle + i.c.g * 7.3; return o; }
            half Volute(float2 q, float t)
            {
                half g = SAMPLE_TEXTURE2D(_Bruit, sampler_Bruit, q * .42 - float2(0, t * .42)).r;
                half f = SAMPLE_TEXTURE2D(_Bruit, sampler_Bruit, q * 1.15 + g * .33 - float2(0, t * 1.5)).r;
                return g * .62h + (1 - abs(2 * f - 1)) * .38h;
            }
            half4 F(I i) : SV_Target
            {
                float t = _VVent.w * _Vitesse / _Echelle; half y = i.uv.y, bord = 1 - i.uv.x * i.uv.x;
                half d = Volute(i.m, t), dl = Volute(i.m + float2(-.05, -.085), t);
                half a = smoothstep(.30h, .80h, d * .8h + bord * .78h - .42h - .16h * y) * smoothstep(0, .05h, y) * smoothstep(1, .55h, y) * i.c.b * _Dense; a = saturate(a) * smoothstep(0, .25h, bord);
                half relief = saturate(.42h + (d - dl) * 2.4h); half lueur = i.c.r * exp(-y / _Portee);
                half3 c = _Sombre.rgb * (.6h + relief) + _Eclairee.rgb * (lueur * (.18h + relief) * (1.15h - .5h * a));
                return half4(c * a, a);
            }
            ENDHLSL
        }
    }
}
