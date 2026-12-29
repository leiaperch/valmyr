#ifndef VALMYR_GOUTTE
#define VALMYR_GOUTTE
TEXTURE2D(_VAbri); SAMPLER(sampler_VAbri); float4 _VAbriCadre; // hauteur du premier obstacle vu du ciel ; xy coin, zw inverse de la taille

float Obstacle(float2 p) { return SAMPLE_TEXTURE2D_LOD(_VAbri, sampler_VAbri, (p - _VAbriCadre.xy) * _VAbriCadre.zw, 0).r; }

// Une goutte devie la lumiere vers l'avant : elle ne brille que devant une source.
half3 LumiereGoutte(float3 w, float3 v)
{
    half f = saturate(dot(v, _VFeu.xyz)); half f2 = f * f, f8 = f2 * f2; f8 *= f8;
    float3 l = _VLampe.xyz - w; float d2 = dot(l, l); half a = saturate(dot(v, l * rsqrt(max(d2, .01))));
    return _VHaut.rgb * .62h + _VBrume.rgb + _VBrumeFeu.rgb * (.5h * f2 + 5 * f8) + _VLampeCouleur.rgb * ((.25h + 1.6h * a * a) / (1 + d2 * .9)) + _VEclair.rgb * .7h;
}
#endif
