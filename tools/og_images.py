#!/usr/bin/env python3
"""Φτιάχνει την εικόνα προεπισκόπησης <εφαρμογή>/og-image.png (1200x627) που δείχνουν LinkedIn, Facebook, Viber κ.λπ.
όταν μοιράζεσαι ένα link. Τρέχει από το root του repo:  python3 tools/og_images.py   (θέλει Playwright)
Το περιεχόμενο μένει στο κέντρο, ώστε να φαίνεται και όταν η εικόνα κόβεται στα πλάγια."""
import os,base64,html
from playwright.sync_api import sync_playwright
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# φάκελος: (τίτλος, υπότιτλος, χρώμα)
CARDS={
 'veaglecore':('VeagleCore','78 everyday Windows tools in one free program','#FF1E38'),
 'brokeometer':('BrokeOMeter','Βγαίνεις τον μήνα ή όχι; Μηνιαίος προϋπολογισμός','#FFC83A'),
 'googletimelinebyveagle':('Google Timeline by Veagle','Δες σε χάρτη πού έχεις πάει · Your Maps Timeline','#4FD8C4'),
 'misthos':('Υπολόγισε τον μισθό σου','Από μικτά σε καθαρά για μισθωτούς στην Ελλάδα','#3FD6A0'),
 'perfect-egg':('Το Τέλειο Αυγό','Χρονόμετρο βρασμού, memes και μυστικά','#FFD166'),
 'route-planner':('Ο δικός μου δρόμος','Βέλτιστη διαδρομή για έως 30 στάσεις','#6C9BFF'),
 'seismoi':('Σεισμοί στην Ελλάδα','Χάρτης και χρονολόγιο, 5 Ρίχτερ και πάνω από το 1964','#FF7A59'),
 'veagle-argos':('Veagle Argos','All your home cameras on one screen','#FF3B4E'),
 'veagle-argos/pro':('Veagle Argos Pro · Beta','Records by itself when something moves','#FF3B4E'),
 'veagle-bookmarks':('Veagle Bookmarks','Καθαριστής σελιδοδεικτών (Beta)','#FF1E38'),
 'veagle-eye':('Veagle Eye','See what your PC is doing, locally','#FF3B4E'),
 'veagle-notes':('Veagle Notes','Σημειώσεις με εικόνες, με τα δεδομένα στα χέρια σου','#FFD166'),
 'veagle-pc-check':('VEAGLE PC Check','Free read-only health check for Windows 10 and 11','#3DFF9A'),
 'veagle-toolkit':('Veagle Toolkit','51 εργαλεία δικτύου και συστήματος για Windows','#FF1E38'),
 'veaglefinancecalc':('Υπολογιστής Επένδυσης','Σύνθετος τόκος με μηνιαίες καταθέσεις και γράφημα','#34D399'),
 'veagleontheroad':('Veagle on the road','Διαδρομές με μηχανή και πολυήμερα ταξίδια','#D62828'),
 'veagleos':('Veagle OS','Ένα φανταστικό λειτουργικό σύστημα στον browser','#A78BFA'),
 'einaimegalo':('EinaiMegalo','Στείλε αρχεία πολλών GB. Μην αγχώνεσαι, θα χωρέσει.','#FF1E38'),
 'veaglesurvivalbook':('Veagle Survival Book','Εγχειρίδιο επιβίωσης 10 ημερών','#7AC96F'),
}
FONTS=os.path.join(R,'veagleos','fonts')
def b64(p):return base64.b64encode(open(p,'rb').read()).decode()
def font_css():
    css=open(os.path.join(FONTS,'fonts.css'),encoding='utf-8').read()
    for f in os.listdir(FONTS):
        if f.endswith('.woff2'):css=css.replace(f,'data:font/woff2;base64,'+b64(os.path.join(FONTS,f)))
    return css
def page(slug,title,sub,col):
    return f'''<!doctype html><meta charset="utf-8"><style>{font_css()}
*{{margin:0;padding:0;box-sizing:border-box}}
body{{width:1200px;height:627px;overflow:hidden;color:#eef2f8;font-family:'Space Grotesk','IBM Plex Sans',sans-serif;
background:radial-gradient(ellipse 640px 420px at 50% 30%,{col}38,transparent 70%),#0a0e14;
display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center}}
img{{width:270px;height:270px;border-radius:60px;box-shadow:0 0 0 1px #ffffff2e,0 24px 60px #0009}}
h1{{font-size:64px;font-weight:700;margin-top:34px;white-space:nowrap;line-height:1.2}}
p{{font-family:'IBM Plex Sans',sans-serif;font-size:31px;color:#b9c3d3;margin-top:8px;white-space:nowrap}}
small{{font-size:24px;color:{col};margin-top:28px;letter-spacing:3px;font-weight:700}}
i{{position:fixed;left:0;right:0;bottom:0;height:10px;background:{col}}}</style>
<img src="data:image/png;base64,{b64(os.path.join(R,slug,'icon-512.png'))}">
<h1>{html.escape(title)}</h1><p>{html.escape(sub)}</p><small>ferelis.gr</small><i></i>
<script>document.querySelectorAll('h1,p').forEach(e=>{{let s=parseFloat(getComputedStyle(e).fontSize);while(e.scrollWidth>1080&&s>18)e.style.fontSize=(--s)+'px'}})</script>'''
with sync_playwright() as p:
    b=p.chromium.launch();pg=b.new_page(viewport={'width':1200,'height':627})
    for slug,c in CARDS.items():
        pg.set_content(page(slug,*c));pg.evaluate('document.fonts.ready.then(()=>1)')
        pg.evaluate("document.querySelectorAll('h1,p').forEach(e=>{let s=parseFloat(getComputedStyle(e).fontSize);while(e.scrollWidth>1080&&s>18)e.style.fontSize=(--s)+'px'})")
        pg.screenshot(path=os.path.join(R,slug,'og-image.png'));print(slug)
    b.close()
