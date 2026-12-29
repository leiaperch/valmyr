Shader "Valmyr/Ville"
{
    Properties
    {
        [NoScaleOffset] _Bruit ("Bruit", 2D) = "gray" {}
        _Pierre ("Pierre", Vector) = (.020,.016,.015,1)
        _Eclat ("Lumiere des foyers", Vector) = (1.9,.60,.145,1)
        _Baie ("Feu vu par les ouvertures", Vector) = (4.6,1.45,.27,1)
        _Voile ("Fumee eclairee entre les quartiers", Vector) = (.30,.092,.030,1)
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="Geometry+50" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            Cull Off
            HLSLPROGRAM
            #pragma vertex V
            #pragma fragment F
            #include "Valmyr.hlsl"
            TEXTURE2D(_Bruit); SAMPLER(sampler_Bruit);
            CBUFFER_START(UnityPerMaterial) half4 _Pierre, _Eclat, _Baie, _Voile; CBUFFER_END
            struct A { float4 p : POSITION; float3 n : NORMAL; half4 c : COLOR; };
            struct I { float4 p : SV_POSITION; half3 c : TEXCOORD0; float3 ws : TEXCOORD1; half3 n : TEXCOORD2; float2 l : TEXCOORD3; };
            I V(A i) { I o; o.ws = TransformObjectToWorld(i.p.xyz); o.p = TransformWorldToHClip(o.ws); o.c = i.c.rgb; o.n = TransformObjectToWorldNormal(i.n); o.l = i.p.xz; return o; }
            half4 F(I i) : SV_Target
            {
                float t = _VVent.w; half3 dir = normalize(i.ws - _WorldSpaceCameraPos); half vers = saturate(dot(dir, _VFeu.xyz));
                half3 air = lerp(_VBrume.rgb, _VBrumeFeu.rgb, vers * vers * vers);
                half grain = SAMPLE_TEXTURE2D(_Bruit, sampler_Bruit, float2(i.ws.x + i.ws.z * .6, i.ws.y * 1.7) * .021).g;
                half danse = .84h + .16h * sin(t * 4.3 + i.l.x * .11 + i.l.y * .17) * sin(t * 2.7 + i.l.x * .07);
                half ouvert = step(.65h, i.c.g) * step(i.c.g, .85h), colline = step(.85h, i.c.g), toit = step(.3h, i.c.g) * step(i.c.g, .65h);
                half3 pierre = _Pierre.rgb * (.5h + grain) * (1 + toit * .5h) + _Eclat.rgb * (i.c.b * i.c.b * danse * (.45h + .9h * grain) * (1 - .35h * toit));
                half langue = SAMPLE_TEXTURE2D(_Bruit, sampler_Bruit, float2(i.l.x + i.l.y, i.ws.y - t * 7) * .017).r;
                half3 c = lerp(pierre, _Baie.rgb * (i.c.r * (.35h + 1.3h * langue) * danse), ouvert);
                // Fumee prise entre les quartiers : plus epaisse au fond et au sol.
                half remous = SAMPLE_TEXTURE2D(_Bruit, sampler_Bruit, float2(i.ws.x - t * 1.6, i.ws.y * 1.6 - t * .8) * .0036).r;
                half fond = 1 - exp(-max(i.l.y + 40, 0) * .0032h); half voile = fond * (.35h + .9h * remous) * exp(-max(i.ws.y - 50, 0) * .011h) * (1 - ouvert * .6h);
                half centre = exp(-i.l.x * i.l.x / 26000); c = lerp(c, _Voile.rgb * (.22h + centre), saturate(voile));
                c = lerp(c, air * .8h, (1 - colline) * .42h * exp(-max(i.ws.y, 0) * .075h));
                half crete = smoothstep(-6, 13, i.ws.y); c = lerp(c, air * (Bancs(i.ws) * lerp(1, .5h + .4h * grain, crete)), colline);
                return half4(c, 1);
            }
            ENDHLSL
        }
    }
}
