#ifndef VALMYR_INCLUS
#define VALMYR_INCLUS
#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

// Ambiance commune, posee par Ambiance.cs.
half4 _VHaut, _VBas, _VLueur, _VBrume, _VBrumeFeu;
half4 _VFeu;      // xyz direction de l'incendie, w densite de brume
half4 _VVent;     // xy direction, z force, w temps
float4 _VPuits;   // trou du toit : xyz position, w portee
half4 _VPenombre; // lueur diffuse de la salle principale
half4 _VJour;     // jour qui en tombe
float4 _VSalleMin, _VSalleMax, _VJourMin, _VJourMax;
float4 _VRoute;   // route eclairee devant l'auberge : xyz position, w portee
half4 _VRenvoi;   // lumiere qu'elle renvoie sur la facade
float4 _VBouts;   // bouts du terrain en z, noyes dans la brume : sud ferme, sud ouvert, nord ouvert, nord ferme
float4 _VBancs;   // xy : profondeur ou commencent et finissent les nappes de brume
float4 _VNappes; // brume mouvante : x ampleur, y echelle, z derive (m/s), w part de la brume qui reste epaisse en hauteur
float4 _VBrasier; // facade en feu qui se reflete dans le mouille : xy est et nord, zw bas et haut des flammes, haut nul sans facade
half4 _VPluie;    // x sol et corps mouilles, y force de la pluie
half4 _VEclair;   // lumiere de l'eclair en cours
half4 _VEclairDir;
half4 _VSoleil;   // disque du soleil : rgb couleur, w rayon en degres, 0 sans soleil
half4 _VVoile;    // fumee eclairee a partir d'un plan : rgb couleur, w position nord du plan, noir sans voile
float4 _VOmbreCadre; // carte d'ombre lointaine : xy coin, zw 1 / taille, 0 sans carte
TEXTURE2D(_VOmbre);

// 1 au soleil, 0 derriere un obstacle : la carte donne, le long de chaque rayon, la hauteur du dernier obstacle.
half AuSoleil(float3 ws, float doux)
{
    float2 q = (ws.xz - _VFeu.xz / _VFeu.y * ws.y - _VOmbreCadre.xy) * _VOmbreCadre.zw; float h = SAMPLE_TEXTURE2D_LOD(_VOmbre, sampler_LinearClamp, q, 0).r;
    return saturate((ws.y - h) / doux + 1);
}

// Jour du trou du toit, diffuse dans la salle seulement.
half3 Puits(half3 n, float3 ws, half ciel)
{
    float3 hors = max(_VJourMin.xyz - ws, ws - _VJourMax.xyz); half dedans = saturate(1 - max(hors.x, max(hors.y, hors.z)) * 5);
    float3 v = _VPuits.xyz - ws; float d2 = dot(v, v); half face = saturate(dot(n, v * rsqrt(max(d2, .01))) * .7h + .3h);
    float3 bord = max(_VSalleMin.xyz - ws, ws - _VSalleMax.xyz); half salle = saturate(1 - max(bord.x, max(bord.y, bord.z)) * 5);
    return _VJour.rgb * (dedans * face / (1 + d2 / (_VPuits.w * _VPuits.w)) * lerp(.45h, 1, smoothstep(0, .12h, ciel))) + _VPenombre.rgb * (salle * (.75h + .25h * n.y) * lerp(.55h, 1, smoothstep(0, .12h, ciel)));
}

// Epaisseur de la brume le long du regard : nappes lentes poussees par le vent, 1 quand le lieu n'en a pas.
half Nappes(float3 v)
{
    if (_VNappes.x <= 0) return 1;
    float2 q = (_WorldSpaceCameraPos.xz + v.xz * .55 - _VVent.xy * _VVent.w * _VNappes.z) * _VNappes.y; q += .9 * sin(q.yx * 1.31 + float2(.7, 2.3));
    half n = sin(q.x) * sin(q.y + .4 * q.x) + .45h * sin(q.x * 2.3 + 1.7 * sin(q.y * 1.9 + _VVent.w * .05)); return max(.25h, 1 + _VNappes.x * n);
}
half3 Brume(half3 c, float3 ws)
{
    float3 v = ws - _WorldSpaceCameraPos; float d = length(v); half3 dir = v / max(d, .001);
    half vers = saturate(dot(dir, _VFeu.xyz)); half f = exp(-pow(d * _VFeu.w * Nappes(v) * lerp(1, lerp(.52h, 1, _VNappes.w), smoothstep(.8, 5.5, ws.y)), 1.5)) * smoothstep(_VBouts.x, _VBouts.y, ws.z) * smoothstep(_VBouts.w, _VBouts.z, ws.z); // le banc de brume cache les deux bouts du terrain
    c = lerp(lerp(_VBrume.rgb, _VBrumeFeu.rgb, vers * vers * vers) + _VEclair.rgb * .05h, c, f);
    if (_VVoile.r > 0)
    {
        float dans = d * saturate((ws.z - _VVoile.w) / max(ws.z - _WorldSpaceCameraPos.z, .01)); half a = (1 - exp(-dans / 75)) * exp(-max(ws.y, 0) / 34) * smoothstep(_VVoile.w + 6, _VVoile.w - 30, _WorldSpaceCameraPos.z);
        half plat = saturate(dot(normalize(dir.xz + 1e-4), normalize(_VFeu.xz))); c = lerp(c, _VVoile.rgb * (.16h + .84h * plat * plat * plat * plat), a);
    }
    return c;
}

// Nappes de brume inegales au bout de la plaine : le terrain et les collines y partagent la meme trame.
half Bancs(float3 ws)
{
    float2 p = ws.xz * float2(.021, .034); p += 1.3 * sin(p.yx * 1.7 + float2(.4, 2.1)); half b = sin(p.x) * sin(p.y + .6 * p.x) * .5h + .25h * sin(p.x * 2.7 + 1.9 * sin(p.y * 2.3));
    return lerp(1, .52h + .34h * b, smoothstep(_VBancs.x, _VBancs.y, ws.z));
}

// Repere tangent deduit des derivees : les maillages n'ont pas de tangentes.
half3 NormaleDetail(half3 n, half3 t, float3 p, float2 uv)
{
    float3 dx = ddx(p), dy = ddy(p); float2 ux = ddx(uv), uy = ddy(uv);
    float3 a = cross(dy, n), b = cross(n, dx); float3 T = a * ux.x + b * uy.x, B = a * ux.y + b * uy.y;
    float s = dot(cross(dx, dy), n) < 0 ? -1 : 1; float k = s * rsqrt(max(max(dot(T, T), dot(B, B)), 1e-12));
    return normalize(half3(T * k * t.x + B * k * t.y + n * t.z));
}

// Lumiere de la route renvoyee sur la facade, dehors et du cote de la route.
half3 Renvoi(half3 n, float3 ws)
{
    float3 v = _VRoute.xyz - ws; float d2 = dot(v, v); half cote = smoothstep(5, 7, ws.x) * smoothstep(.5, -.1, ws.x - _VSalleMin.x);
    return _VRenvoi.rgb * (cote * saturate(dot(n, v * rsqrt(max(d2, .01)))) / (1 + d2 / (_VRoute.w * _VRoute.w)));
}

float4 _VLampe;        // lanterne de la salle : xyz flamme, w battement
half4 _VLampeCouleur;  // rgb couleur, a portee douce
TEXTURE2D(_VLampeOmbre); SAMPLER(sampler_VLampeOmbre); // distance au premier obstacle, projection octaedrique centree vers le bas

float2 Octaedre(float3 d)
{
    d /= abs(d.x) + abs(d.y) + abs(d.z); float2 p = d.xz;
    if (d.y > 0) p = (1 - abs(p.yx)) * (p >= 0 ? 1 : -1);
    return p * .5 + .5;
}

half3 Lampe(half3 n, float3 ws)
{
    const float Rayon = 16; float3 v = _VLampe.xyz - ws; float d2 = dot(v, v), d = sqrt(d2); half nl = saturate(dot(n, v / max(d, .01)));
    half3 c = 0;
    UNITY_BRANCH if (d < Rayon && nl > 0)
    {
        float3 dir = -v / max(d, .01), a = normalize(cross(dir, abs(dir.y) > .9 ? float3(1, 0, 0) : float3(0, 1, 0))), b = cross(dir, a);
        float t = frac(52.9829189 * frac(dot(floor(ws.xz * 90 + ws.y * 57), float2(.06711056, .00583715)))) * 6.2831853; half l = 0;
        for (int k = 0; k < 8; k++)
        {
            float s, co, r = sqrt((k + .5) / 8) * .016; sincos(t + k * 2.3999632, s, co);
            float o = SAMPLE_TEXTURE2D_LOD(_VLampeOmbre, sampler_VLampeOmbre, Octaedre(normalize(dir + (a * co + b * s) * r)), 0).r; l += smoothstep(-.12, -.05, o - d);
        }
        half bord = saturate(1 - d2 / (Rayon * Rayon)); c = _VLampeCouleur.rgb * (_VLampe.w * nl * l * .125 * bord * bord / (1 + d2 / (_VLampeCouleur.a * _VLampeCouleur.a)));
    }
    // Lumiere renvoyee par les murs et le sol, bornee a la salle.
    float3 hors = max(_VSalleMin.xyz - ws, ws - _VSalleMax.xyz); half salle = saturate(2 - max(hors.x, max(hors.y, hors.z)) * 5);
    c += _VLampeCouleur.rgb * (_VLampe.w * .05h * salle * (.65h + .35h * dot(n, v / max(d, .01))) / (1 + d2 / 160));
    return c;
}

float4 _VVeille;        // chandelle posee au sol : xyz flamme, w battement
half4 _VVeilleCouleur;  // rgb couleur, a portee douce ; noire quand le lieu n'en a pas

// Petite flamme sans ombre portee, bornee a 5 m.
half3 Veilleuse(half3 n, float3 ws)
{
    float3 v = _VVeille.xyz - ws; float d2 = dot(v, v); half bord = saturate(1 - d2 / 25);
    return _VVeilleCouleur.rgb * (_VVeille.w * saturate(dot(n, v * rsqrt(max(d2, .0001))) * .85h + .15h) * bord * bord / (1 + d2 / max(_VVeilleCouleur.a * _VVeilleCouleur.a, .01)));
}

// Reflet d'une facade en feu, etire en hauteur : le point de la flamme le plus proche du rayon reflechi.
half Embrase(half3 n, half3 v, float3 ws, half rug)
{
    half3 r = reflect(-v, n); float2 e = _VBrasier.xy - ws.xz; float d = length(e); float y = clamp(ws.y + d * r.y / max(length(r.xz), .05), _VBrasier.z, _VBrasier.w);
    half3 l = normalize(float3(e.x, y - ws.y, e.y)), h = normalize(l + v); half nh = saturate(dot(n, h)), a = max(rug * rug, .05h), a2 = a * a, dn = nh * nh * (a2 - 1) + 1.0001h;
    return min(a2 / (dn * dn * (rug * 4 + 2)), 9) * saturate(dot(n, l) * 6);
}

// ciel : part de ciel visible ; rebond : lumiere de l'incendie renvoyee par le decor.
half3 Eclaire(half3 alb, half3 n, float3 ws, half ciel, half rebond, half rug, half metal, half lisere)
{
    half3 v = normalize(_WorldSpaceCameraPos - ws); Light l = GetMainLight(TransformWorldToShadowCoord(ws));
    half fondu = GetMainLightShadowFade(ws); half loin = smoothstep(.02h, .3h, ciel); if (_VOmbreCadre.z > 0 && fondu > 0) loin *= AuSoleil(ws, .5); half ombre = lerp(l.shadowAttenuation, loin, fondu);
    half mouille = _VPluie.x * smoothstep(.12h, .5h, ciel) * saturate(.45h + .55h * n.y); alb *= 1 - .42h * mouille; rug = lerp(rug, rug * (lisere > 0 ? .85h : .42h), mouille); // un drap trempe fonce sans devenir lisse
    half nl = saturate(dot(n, l.direction)); half3 diff = l.color * (nl * ombre);
    diff += _VEclair.rgb * ((saturate(dot(n, _VEclairDir.xyz)) + .16h) * smoothstep(.04h, .45h, ciel));
    half3 amb = lerp(_VBas.rgb, _VHaut.rgb, n.y * .5h + .5h) + _VLueur.rgb * pow(saturate(dot(n, _VFeu.xyz) * .6h + .4h), 2);
    half3 feu = l.color * (_VBrasier.w > 0 ? half3(1.35, 2.1, 1.5) : 1); // plus chaud que le couchant, pres d'une facade en feu
    diff += amb * pow(max(ciel, .012h), .5h) + feu * rebond + Puits(n, ws, ciel) + Renvoi(n, ws) + Lampe(n, ws) + Veilleuse(n, ws);
    half3 h = normalize(l.direction + v); half nh = saturate(dot(n, h)), lh = saturate(dot(l.direction, h)); half a = max(rug * rug, .03h); half a2 = a * a;
    half dn = nh * nh * (a2 - 1) + 1.0001h; half sp = min(a2 / (dn * dn * max(.1h, lh * lh) * (rug * 4 + 2)), 12);
    half3 f0 = lerp(.04h, alb, metal); half3 c = alb * (1 - metal * .85h) * diff + f0 * sp * l.color * (nl * ombre);
    half contre = pow(1 - saturate(dot(n, v)), 3) * saturate(dot(-v, l.direction)); c += l.color * (contre * lisere * ombre) * (alb + .04h);
    UNITY_BRANCH if (_VBrasier.w > 0) c += feu * (Embrase(n, v, ws, rug) * lerp(.35h, 1, mouille) * smoothstep(.1h, .4h, ciel) * (.09h + .7h * pow(1 - saturate(dot(n, v)), 4)));
    c += f0 * amb * ciel * (1 - rug) * 2; return c;
}
#endif
