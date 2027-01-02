"""Illustrated article presentation; all factual text stays accessible as HTML."""
import re
from urllib.parse import quote, urlsplit
from research import esc, SLUG

SITE = 'https://vikinglegacyandlore.com'

def render(a, resources, root):
    refs = dict(resources)
    local_ids = set()
    for r in a.get('references', []):
        if not re.fullmatch(SLUG, r['id']) or r['id'] in local_ids:
            raise ValueError('Invalid or duplicate article reference')
        if urlsplit(r['url']).scheme != 'https' or not urlsplit(r['url']).netloc:
            raise ValueError('Article reference must be HTTPS')
        local_ids.add(r['id']); refs[r['id']] = r
    illustrated = bool(a.get('image'))
    url = '/articles/' + a['slug'] + '/'
    for key in ('image', 'pin_image'):
        if a.get(key):
            asset = a[key]
            if not asset.startswith('/illustrated-guides/') or '..' in asset or not (root/'public'/asset.lstrip('/')).is_file():
                raise ValueError('Missing or unsafe illustration asset: ' + asset)
    if illustrated and not a.get('pin_image'):
        raise ValueError('Illustration requires a full-size download')
    if illustrated and not a.get('image_alt'):
        raise ValueError('Illustration requires alternative text')
    category = a.get('category', 'A reader’s guide')
    cls = 'reading-article illustrated-article' if illustrated else 'reading-article'
    body = f'<nav class="breadcrumbs" aria-label="Breadcrumb"><a href="/">Home</a> / <a href="/articles/">Articles</a></nav><article class="{cls}"><header><div class="eyebrow">{esc(category)}</div><h1 class="page-title">{esc(a["title"])}</h1><p class="meta">By {esc(a["author"])} · <time datetime="{a["published"]}">{a["published"]}</time></p><p class="section-intro">{esc(a["intro"])}</p></header>'
    if any(s.get('table') for s in a['sections']):
        body += '<div class="guide-actions">' + ''.join(
            f'<a class="text-link" href="#table-{i}">Jump to {esc(section["table"].get("label","the table"))} ↓</a>'
            for i, section in enumerate(a['sections'], 1) if section.get('table')) + '</div>'
    if illustrated:
        body += f'<figure class="guide-figure"><a href="{esc(a.get("pin_image",a["image"]))}" aria-label="Open the full-size illustration"><img src="{esc(a["image"])}" width="1000" height="1500" alt="{esc(a["image_alt"])}" fetchpriority="high"></a><figcaption>{esc(a.get("image_caption","Original illustration by Viking Legacy & Lore."))}</figcaption></figure>'
    if a.get('pin_image'):
        pin = 'https://www.pinterest.com/pin/create/button/?url='+quote(SITE+url,safe='')+'&media='+quote(SITE+a['pin_image'],safe='')+'&description='+quote(a['title']+' — '+a['description'],safe='')
        body += f'<div class="guide-actions"><a class="button button-secondary" href="{esc(a["pin_image"])}" download>Download the illustration</a><a class="text-link" href="{esc(pin)}" target="_blank" rel="noopener noreferrer">Save to Pinterest ↗</a></div>'
    body += '<nav class="guide-contents" aria-label="In this article"><strong>In this guide</strong><ol>'+''.join(f'<li><a href="#guide-section-{i}">{esc(s["heading"])}</a></li>' for i,s in enumerate(a['sections'],1))+'</ol></nav>' if illustrated else ''
    body += '<div class="guide-facts">' if a.get('layout') == 'infographic' else '<div class="guide-prose">'
    used = []; backrefs = {}
    for i, s in enumerate(a['sections'],1):
        cites=[]
        for rid in s['sources']:
            if rid not in refs: raise ValueError('Article citation missing: '+rid)
            if rid not in used:used.append(rid)
            n=used.index(rid)+1; ref=f'cite-{i}-{n}';backrefs.setdefault(rid,[]).append(ref)
            cites.append(f'<a id="{ref}" href="#source-{rid}" aria-label="Footnote {n}">[{n}]</a>')
        body+=f'<section id="guide-section-{i}"><h2>{esc(s["heading"])}</h2>'
        for p in s.get('text','').split('\n\n'):
            if p.strip():body+='<p>'+esc(p)+'</p>'
        if s.get('bullets'):body+='<ul>'+''.join('<li>'+esc(t)+'</li>' for t in s['bullets'])+'</ul>'
        if s.get('table'):
            t=s['table'];body+=f'<div id="table-{i}" class="guide-table-wrap" role="region" aria-label="'+esc(s['heading'])+' reference table" tabindex="0"><table class="guide-table"><thead><tr>'+''.join('<th scope="col">'+esc(h)+'</th>' for h in t['headers'])+'</tr></thead><tbody>'
            for row in t['rows']:
                if len(row)!=len(t['headers']):raise ValueError('Article table column mismatch')
                body+='<tr>'+''.join('<td>'+esc(cell)+'</td>' for cell in row)+'</tr>'
            body+='</tbody></table></div>'
        if cites:body+='<p class="claim-citations">'+' '.join(cites)+'</p>'
        body+='</section>'
    body+='</div><section class="source-note"><h2>Footnotes &amp; further reading</h2><p>Original editorial guide by Viking Legacy &amp; Lore. Sources consulted '+a['published']+'. Linked scholarship and editions are credited below; this guide is not itself peer reviewed.</p><ol class="source-list">'
    for rid in used:
        r=refs[rid];body+=f'<li id="source-{rid}"><a href="{esc(r["url"])}">{esc(r.get("citation",r.get("title","")))}</a>'
        if r.get('note'):body+='<p>'+esc(r['note'])+'</p>'
        if rid not in local_ids:body+=f'<p><a href="/library/#resource-{rid}">Edition, access and rights notes →</a></p>'
        body+='<span class="footnote-backlinks">'+ ' '.join(f'<a href="#{ref}" aria-label="Return to citation {j}">↩{j if len(backrefs[rid])>1 else ""}</a>' for j,ref in enumerate(backrefs[rid],1))+'</span></li>'
    body+='</ol><a class="text-link" href="/library/editorial/">How we source and credit →</a></section></article>'
    metadata={'headline':a['title'],'datePublished':a['published'],'dateModified':a.get('reviewed',a['published']),'description':a['description'],'author':{'@type':'Organization','name':a['author']},'publisher':{'@type':'Organization','name':'Viking Legacy & Lore','url':SITE},'mainEntityOfPage':SITE+url,'inLanguage':'en','isAccessibleForFree':True,'citation':[refs[r]['url'] for r in used]}
    if illustrated:metadata['image']=SITE+a['pin_image'];metadata['articleSection']=category
    return body, metadata

def article_card(a):
    url='/articles/'+a['slug']+'/'
    action = 'Read the review' if a.get('series')=='book-reviews' else 'Read the guide'
    body='<article class="resource-card guide-card">'
    if a.get('image'):
        body+=f'<a href="{url}" tabindex="-1" aria-hidden="true"><img src="{esc(a["image"])}" alt="" width="1000" height="1500" loading="lazy" decoding="async"></a>'
    if a.get('category'):body+='<div class="meta">'+esc(a['category'])+'</div>'
    body+=f'<h2><a href="{url}">{esc(a["title"])}</a></h2><p>{esc(a["description"])}</p><a class="text-link" href="{url}">{action} →</a></article>'
    return body
