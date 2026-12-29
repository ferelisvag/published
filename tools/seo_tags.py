#!/usr/bin/env python3
"""Προσθέτει (μόνο όσα λείπουν) canonical, robots, Open Graph, Twitter card και JSON-LD στο <head> κάθε εφαρμογής,
βάζει παντού τη μεγάλη εικόνα προεπισκόπησης og-image.png (φτιάχνεται από το tools/og_images.py) και ξαναγράφει το sitemap.xml. Τρέχει από το root του repo:  python3 tools/seo_tags.py
Δεν πειράζει τίποτα άλλο στις σελίδες. Πειράζει και τις δευτερεύουσες σελίδες της λίστας EXTRA. Για το veagle-pc-check πειράζει και το source/landing.template.html."""
import re,os,json,datetime,html
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE='https://ferelisvag.github.io/published/'
# slug: (applicationCategory, operatingSystem, og:locale, εναλλακτική γλώσσα, inLanguage)
APPS={
 'veagle-ping':('UtilitiesApplication','Windows 10, Windows 11','en_US','el_GR',['en','el']),
 'veagle-core':('UtilitiesApplication','Windows 10, Windows 11','en_US','el_GR',['en','el']),
 'veagle-brokeometer':('FinanceApplication','Any (web browser)','el_GR','en_US',['el','en']),
 'veagle-salary-calculator':('FinanceApplication','Any (web browser)','el_GR','en_US',['el','en']),
 'veagle-perfect-egg':('LifestyleApplication','Any (web browser)','el_GR','en_US',['el','en']),
 'veagle-stops':('TravelApplication','Any (web browser)','el_GR','en_US',['el','en']),
 'veagle-quakes':('ReferenceApplication','Any (web browser)','el_GR','en_US',['el','en']),
 'veagle-notes':('ProductivityApplication','Chrome, Edge (desktop)','el_GR','en_US',['el','en']),
 'veagle-pc-check':('UtilitiesApplication','Windows 10, Windows 11','en_US','el_GR',['en','el']),
 'veagle-investment-calculator':('FinanceApplication','Any (web browser)','el_GR','en_US',['el','en']),
 'veagle-pc-pulse':('UtilitiesApplication','Windows 10, Windows 11','en_US','el_GR',['en','el']),
 'veagle-toolkit':('UtilitiesApplication','Windows 10, Windows 11','el_GR','en_US',['el','en']),
 'veagle-bookmark-manager':('UtilitiesApplication','Any (web browser)','el_GR','en_US',['el','en']),
 'veagle-argos':('MultimediaApplication','Windows 10, Windows 11','en_US','el_GR',['en','el']),
 'veagle-argos/pro':('MultimediaApplication','Windows 10, Windows 11','en_US','el_GR',['en','el']),
 'veagle-size-matters':('UtilitiesApplication','Any (web browser)','el_GR','en_US',['el','en']),
 'veagle-os':('UtilitiesApplication','Any (web browser)','el_GR','en_US',['el','en']),
 'veagle-on-the-road':('TravelApplication','Any (web browser)','el_GR','en_US',['el','en']),
 'veagle-survival-book':('LifestyleApplication','Any (web browser)','el_GR','en_US',['el','en']),
 'veagle-solo-book':('LifestyleApplication','Any (web browser)','el_GR','en_US',['el']),
 'veagle-timeline':None,   # έχει δικά του tags από το build.py
}
# Δευτερεύουσες σελίδες που μπορεί να μοιραστεί κάποιος: παίρνουν την εικόνα της εφαρμογής τους.
EXTRA=['veagle-os/%s.html'%n for n in ('city','cyber','galaxy','mindmap','ocean','orbit','reactor','wall')]+[
 'veagle-notes/readme_instructions.html','veagle-notes/instructions_en.html','veagle-notes/veaglenotes.html','veagle-pc-check/demo.html']
def image_url(slug):
    for n in ('og-image.png','icon-512.png','icon-192.png'):
        if os.path.exists(os.path.join(R,slug,n)):return BASE+slug+'/'+n
def big_image(s,slug,title):
    """Αντικαθιστά τις παλιές μικρές εικόνες με την og-image.png (1200x627). Ξανατρέχει χωρίς διπλές εγγραφές."""
    if not os.path.exists(os.path.join(R,slug,'og-image.png')):return s
    img=image_url(slug)
    block=''.join(['<meta property="og:image" content="%s">\n'%img,'<meta property="og:image:type" content="image/png">\n',
        '<meta property="og:image:width" content="1200">\n','<meta property="og:image:height" content="627">\n',
        '<meta property="og:image:alt" content="%s">'%title])
    s=re.sub(r'<meta property="og:image:(?:type|width|height|alt)" content="[^"]*">\n?','',s)
    s,n=re.subn(r'<meta property="og:image" content="[^"]*">',lambda m:block,s,count=1)
    assert n==1,slug
    s=re.sub(r'(<meta name="twitter:card" content=")[^"]*',r'\1summary_large_image',s,count=1)
    s=re.sub(r'(<meta name="twitter:image" content=")[^"]*',lambda m:m.group(1)+img,s,count=1)
    s=re.sub(r'("image": ?")%s/icon-(?:192|512)\.png"'%re.escape(BASE+slug),lambda m:m.group(1)+img+'"',s)
    return s
def patch_extra(rel):
    path=os.path.join(R,rel);slug=rel.split('/')[0]
    s=open(path,encoding='utf-8').read();head=s[:s.index('</head>')]
    m=re.search(r'<title>(.*?)</title>',head,re.S);assert m,rel
    title=html.escape(html.unescape(m.group(1).strip()),quote=True)
    d=re.search(r'<meta name="description" content="([^"]*)"',head)
    if not d:
        main=open(os.path.join(R,slug,'index.html'),encoding='utf-8').read()
        d=re.search(r'<meta name="description" content="([^"]*)"',main)
    url=BASE+rel;desc=d.group(1)
    tags=[('property="og:type"','<meta property="og:type" content="website">'),
     ('property="og:site_name"','<meta property="og:site_name" content="ferelis.gr">'),
     ('property="og:title"','<meta property="og:title" content="%s">'%title),
     ('property="og:description"','<meta property="og:description" content="%s">'%desc),
     ('property="og:url"','<meta property="og:url" content="%s">'%url),
     ('property="og:image"','<meta property="og:image" content="">'),
     ('name="twitter:card"','<meta name="twitter:card" content="summary">'),
     ('name="twitter:image"','<meta name="twitter:image" content="">')]
    add=[x for k,x in tags if k not in head]
    if add:s=s.replace('</head>','<!-- SEO -->\n'+'\n'.join(add)+'\n</head>',1)
    cut=s.index('</head>')
    s=big_image(s[:cut],slug,title)+s[cut:]
    open(path,'w',encoding='utf-8').write(s);return len(add)
def snippet(slug,t,title,desc):
    cat,osys,loc,alt,langs=t
    url=BASE+slug+'/'
    img=image_url(slug)
    ld=json.dumps({"@context":"https://schema.org","@type":"SoftwareApplication" if slug=='veagle-pc-check' else "WebApplication","name":html.unescape(title),"url":url,"description":html.unescape(desc),"applicationCategory":cat,"operatingSystem":osys,"inLanguage":langs,"isAccessibleForFree":True,"offers":{"@type":"Offer","price":"0","priceCurrency":"EUR"},"image":img,"publisher":{"@type":"Person","name":"Vagelis Ferelis","url":"https://ferelis.gr/"}},ensure_ascii=False)
    tags=[
     ('name="robots"','<meta name="robots" content="index,follow,max-image-preview:large">'),
     ('rel="canonical"','<link rel="canonical" href="%s">'%url),
     ('property="og:type"','<meta property="og:type" content="website">'),
     ('property="og:site_name"','<meta property="og:site_name" content="ferelis.gr">'),
     ('property="og:title"','<meta property="og:title" content="%s">'%title),
     ('property="og:description"','<meta property="og:description" content="%s">'%desc),
     ('property="og:url"','<meta property="og:url" content="%s">'%url),
     ('property="og:image"','<meta property="og:image" content="%s">'%img),
     ('property="og:locale"','<meta property="og:locale" content="%s">'%loc),
     ('property="og:locale:alternate"','<meta property="og:locale:alternate" content="%s">'%alt),
     ('name="twitter:card"','<meta name="twitter:card" content="summary">'),
     ('name="twitter:title"','<meta name="twitter:title" content="%s">'%title),
     ('name="twitter:description"','<meta name="twitter:description" content="%s">'%desc),
     ('name="twitter:image"','<meta name="twitter:image" content="%s">'%img),
     ('application/ld+json','<script type="application/ld+json">%s</script>'%ld)]
    return tags
def patch(path,slug,t):
    s=open(path,encoding='utf-8').read()
    m=re.search(r'<title>(.*?)</title>',s,re.S);d=re.search(r'<meta name="description" content="([^"]*)"',s)
    assert m and d,path
    title,desc=html.escape(html.unescape(m.group(1).strip()),quote=True),d.group(1)
    add=[x for k,x in snippet(slug,t,title,desc) if k not in s] if t else []
    if add:s=s.replace('</head>','<!-- SEO -->\n'+'\n'.join(add)+'\n</head>',1)
    cut=s.index('</head>')
    s=big_image(s[:cut],slug,title)+s[cut:]
    open(path,'w',encoding='utf-8').write(s);return len(add)
for slug,t in APPS.items():
    files=[os.path.join(R,slug,'index.html')]
    if slug=='veagle-pc-check':files.append(os.path.join(R,slug,'source','landing.template.html'))
    for f in files:
        if os.path.exists(f):print(slug,os.path.relpath(f,R),'+%d tags'%patch(f,slug,t))
for rel in EXTRA:print(rel,'+%d tags'%patch_extra(rel))
today=datetime.date.today().isoformat()
urls=[BASE+s+'/' for s in APPS]
open(os.path.join(R,'sitemap.xml'),'w').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join('  <url><loc>%s</loc><lastmod>%s</lastmod></url>\n'%(u,today) for u in urls)+'</urlset>\n')
print('sitemap.xml',len(urls),'urls')
