Shader "Valmyr/Lointain"
{
    Properties
    {
        _Corps ("Corps", Vector) = (.010,.006,.005,1)
        _Air ("Part de fumee : corps, pieds, hauteur des pieds en metres", Vector) = (.16,.70,9,0)
        _Sol ("Hauteur du sol", Float) = 1.4
        _Perte ("Positions est ou il se perd dans la fumee : debut, fin", Vector) = (-190,-275,0,0)
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="Geometry+51" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            Cull Off
            HLSLPROGRAM
            #pragma vertex V
            #pragma fragment F
            #include "Valmyr.hlsl"
            CBUFFER_START(UnityPerMaterial) half4 _Corps, _Air; float4 _Perte; float _Sol; CBUFFER_END
            struct A { float4 p : POSITION; }; struct I { float4 p : SV_POSITION; float3 ws : TEXCOORD0; };
            I V(A i) { I o; o.ws = TransformObjectToWorld(i.p.xyz); o.p = TransformWorldToHClip(o.ws); return o; }
            half4 F(I i) : SV_Target
            {
                half reste = saturate((i.ws.x - _Perte.y) / (_Perte.x - _Perte.y));
                clip(reste - .004h - .99h * InterleavedGradientNoise(i.p.xy, 0));
                half vers = saturate(dot(normalize(i.ws - _WorldSpaceCameraPos), _VFeu.xyz)); half3 air = lerp(_VBrume.rgb, _VBrumeFeu.rgb, vers * vers * vers);
                half pied = saturate(1 - (i.ws.y - _Sol) / _Air.z);
                return half4(lerp(_Corps.rgb, air, max(lerp(_Air.x, _Air.y, pied * pied), 1 - reste)), 1);
            }
            ENDHLSL
        }
    }
}
