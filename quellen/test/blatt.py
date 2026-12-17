import sys,glob
from PIL import Image
n,sp,b=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]);F=sorted(glob.glob(f'../shots/{n}[0-9]*.png'),key=lambda f:int(__import__('re').search(r'(\d+)\.png$',f)[1]))
I=[Image.open(f).convert('RGB') for f in F];I=[i.resize((b,round(i.height*b/i.width))) for i in I];h=max(i.height for i in I);S=Image.new('RGB',(sp*(b+6),-(-len(I)//sp)*(h+6)),'#f0f')
for k,i in enumerate(I):S.paste(i,(k%sp*(b+6),k//sp*(h+6)))
S.save(f'../shots/_{n}.jpg',quality=88)
