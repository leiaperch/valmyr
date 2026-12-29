cd "$(dirname "$0")"; export BLENDER_USER_RESOURCES="C:/Users/leiap/Documents/Projets/Valmyr/Jeu/Source/blender_user"; O="$1"; D="$(pwd -W)/sortie/mains"
B(){ "/c/Program Files/Blender Foundation/Blender 5.1/blender.exe" -b --factory-startup -P mains_vue.py -- "$@" 2>&1 < /dev/null | grep -E "Error|line "; }
B "$D/mains_lecture.vmsh" "$O/h1.png" 0,0,0.05 0,.36,-.03 45 "$D/mains.json" & B "$D/mains_reveil.vmsh" "$O/h2.png" 0,.02,.27 .01,.40,.02 40 & wait
B "$D/mains_reveil.vmsh" "$O/h3.png" -.12,.26,.17 -.10,.50,.02 50 & B "$D/mains_lecture.vmsh" "$O/h4.png" .35,.05,.10 .02,.36,-.03 45 "$D/mains.json" & wait
python -c "
from PIL import Image;W=Image.new('RGB',(1600,1066));[W.paste(Image.open('$O/h%d.png'%(i+1)).convert('RGB').resize((800,533)),(i%2*800,i//2*533)) for i in range(4)];W.save('$O/h.jpg',quality=88)"
