Shader "Valmyr/Ciel"
{
    Properties { [NoScaleOffset] _Bruit ("Bruit", 2D) = "gray" {} _Zenith ("Zenith", Vector) = (.012,.014,.02,1) _Horizon ("Horizon", Vector) = (.04,.042,.052,1) _Braise ("Braise", Vector) = (1,.27,.06,1) _Couvert ("Ciel couvert", Range(0,1)) = 0 _Noye ("Ciel noye dans la brume", Range(0,1)) = 0 }
    SubShader
    {
        Tags { "Queue"="Background" "RenderType"="Background" "PreviewType"="Skybox" }
        Cull Off ZWrite Off
        Pass
        {
            HLSLPROGRAM
            #pragma vertex V
            #pragma fragment F
            #include "Valmyr.hlsl"
            TEXTURE2D(_Bruit); SAMPLER(sampler_Bruit);
            CBUFFER_START(UnityPerMaterial) half4 _Zenith, _Horizon, _Braise; half _Couvert, _Noye; CBUFFER_END
            struct I { float4 p : SV_POSITION; float3 d : TEXCOORD0; };
            I V(float4 p : POSITION) { I o; o.p = TransformObjectToHClip(p.xyz); o.d = p.xyz; return o; }
            half4 F(I i) : SV_Target
            {
                float3 d = normalize(i.d); float h = max(d.y, 0); float2 a = _VFeu.xz / length(_VFeu.xz); float2 e = d.xz / max(length(d.xz), .001);
                float cote = e.x * a.y - e.y * a.x; float face = dot(e, a); float az = face > 0 ? abs(cote) : 1 + (1 - abs(cote));
                float t = _VVent.w; float2 uv = d.xz / (h + .16);
                half n = SAMPLE_TEXTURE2D(_Bruit, sampler_Bruit, uv * .055 + _VVent.xy * t * .0011).r, n2 = SAMPLE_TEXTURE2D(_Bruit, sampler_Bruit, uv * .16 + _VVent.xy * t * .0024 + n * .12).g;
                half ras = smoothstep(.035, 0, d.y); n2 = lerp(n2, .5h, ras); half nu = lerp(smoothstep(.34, .72, n * .68 + n2 * .32), .5h, ras); half3 c = lerp(_Horizon.rgb, _Zenith.rgb, smoothstep(0, .55, h)); c = lerp(c * 1.25h, c * .55h, nu);
                float foyer = exp(-az * az * 7) * exp(-h * 7.5) + .22 * exp(-az * 1.6) * exp(-h * 3.2); half vie = .92 + .08 * sin(t * 1.3 + sin(t * 2.9));
                c += _Braise.rgb * foyer * vie * (.5 + 1.1 * (1 - nu) * (.4 + n2));
                if (_VSoleil.w > 0)
                {
                    half ang = acos(min(dot(d, _VFeu.xyz), .999999)) * 57.2958; half voile = lerp(1, .5h + .5h * smoothstep(.75h, .2h, n * .5h + n2 * .5h), .75h);
                    half disque = smoothstep(_VSoleil.w * 1.04h, _VSoleil.w * .84h, ang) * (.72h + .28h * sqrt(saturate(1 - ang * ang / (_VSoleil.w * _VSoleil.w)))) * smoothstep(-.4h, 1, voile);
                    half bord = max(ang - _VSoleil.w, 0); c += _VSoleil.rgb * ((exp(-bord / 5) * .2h + exp(-bord / 17) * .1h + exp(-bord / 45) * .022h) * voile * (1 - disque)); c = lerp(c, _VSoleil.rgb * lerp(half3(.5, .22, .2), 1.25h, sqrt(saturate(1 - ang * ang / (_VSoleil.w * _VSoleil.w)))) * voile, disque);
                }
                // Nuages d'orage : ventres sombres, bords eclaires par l'incendie, trouee blanche a chaque eclair.
                half n3 = SAMPLE_TEXTURE2D(_Bruit, sampler_Bruit, uv * .034 + _VVent.xy * t * .0032 + n2 * .05).r; half ventre = lerp(smoothstep(.3h, .75h, n3 * .6h + n * .4h), .5h, ras);
                c *= lerp(1, .45h + 1.1h * ventre, _Couvert);
                half vise = saturate(dot(d, _VEclairDir.xyz)); c += _VEclair.rgb * ((.05h + .34h * vise * vise * vise * vise) * (.25h + 1.5h * ventre * n2));
                half vers = saturate(dot(d, _VFeu.xyz)); half3 brume = lerp(_VBrume.rgb, _VBrumeFeu.rgb, vers * vers * vers); half trouee = _Noye * (1 - .3h * smoothstep(.25, .95, d.y) * (.4h + n)); if (_Noye > 0) return half4(lerp(c, brume, trouee), 1);
                return half4(d.y < 0 ? lerp(c, _VBrume.rgb, saturate(-d.y * 8)) : c, 1);
            }
            ENDHLSL
        }
    }
}
