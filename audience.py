"""Entry points and original, cited editorial articles."""
import json,re
import book_reviews
from datetime import date
from research import esc,SLUG,local_header
from illustrated import render as render_article, article_card

def generate(root,template,episodes,shell,card,episode_path,resources):
    eps={e['id']:e for e in episodes};refs={r['id']:r for r in resources};pages={}
    def wrap(title,description,url,body,schema_type='CollectionPage',extra=None):
        schema={'@context':'https://schema.org','@type':schema_type,'name':title,'url':'https://vikinglegacyandlore.com'+url}
        schema.update(extra or {})
        return shell(template,title,description,url,body,schema=schema)
    picks=[('17503297','History','Start with the episode about the beginning of the Viking Age.'),('17269686','Mythology','Meet the mythological world before following individual gods and stories.'),('17149679','Ships & travel','Explore the longship episode, then follow our maritime reading path.'),('17850122','Voyages','Listen to the Vinland story, then compare it with the archaeological evidence.'),('17054359','Saga','Enter the world of Grettir. Read this as saga storytelling, with its own relationship to history.')]
    body=local_header('Your first journey into the Viking world.','New to Viking Legacy & Lore? Choose a subject you love, or work through these five starting points. You can listen directly on each episode page.','Start listening')+'<div class="learning-grid">'
    for number,(id,label,note) in enumerate(picks,1):
        e=eps.get('Buzzsprout-'+id)
        if e:body+=f'<article class="learning-card"><div class="eyebrow">{number:02} · {esc(label)}</div><h2><a href="{episode_path(e)}">{esc(e["title"])}</a></h2><p>{esc(note)}</p><a class="text-link" href="{episode_path(e)}#listen">Listen to this episode →</a></article>'
    body+='</div><section class="source-note"><h2>Find your next path</h2><p>For historical context, start with First Steps. For the gods and their surviving sources, choose the mythology path. For saga reading, explore the texts and language route. Each links to credited sources.</p><div class="buttons"><a class="button button-secondary" href="/library/paths/first-steps/">Viking history</a><a class="button button-secondary" href="/library/paths/gods-and-myths/">Norse mythology</a><a class="button button-secondary" href="/library/paths/sagas-and-language/">Sagas &amp; language</a></div></section><section><h2>Keep the stories close</h2><p>Follow the show in your preferred app to find future releases. Know someone who loves these subjects? Share this guide and let them choose their first journey.</p><div class="buttons"><a class="button button-primary" href="https://podcasts.apple.com/podcast/id1803707614">Apple Podcasts</a><a class="button button-secondary" href="https://open.spotify.com/show/7ocooMGKkr9oTVeggU237S">Spotify</a><a class="button button-secondary" href="https://www.youtube.com/playlist?list=PLlScZ6Itayse--imjcPAr8coOn-QSjbQm">YouTube podcast</a></div></section>'
    body=body.replace('<a href="/library/">Library</a></nav>', 'Start Here</nav>',1)
    pages['start/index.html']=wrap('Start Here: Viking History & Norse Mythology Podcast','Five starting episodes for Viking Legacy & Lore, with guided routes into history, Norse mythology, voyages and sagas.','/start/',body)
    articles=[]
    series={'destinations':('Viking destinations','Walk the streets and harbours of the Viking world. Each guide starts with a place you can visit today.'), 'book-reviews':('Book reviews','Find your next book on Viking history and Norse mythology. See who it suits, how it uses evidence and where it falls short.')}
    collections={key:[] for key in series}
    for file in sorted((root/'content/articles').glob('*.json')):
        a=json.loads(file.read_text())
        if not re.fullmatch(SLUG,a['slug']):raise ValueError('Unsafe article slug')
        if date.fromisoformat(a['published'])>date.today():raise ValueError('Future article publication date')
        if a.get('draft'):continue
        group=a.get('series')
        if group and group not in series:raise ValueError('Unknown article series')
        if group:
            if len(collections[group])>=100:raise ValueError('Series complete')
            collections[group].append(a)
        else:articles.append(a)
        url='/articles/'+a['slug']+'/'
        body, metadata = render_article(a, refs, root)
        if group:
            body=body.replace('</nav>',f' / <a href="/{group}/">{series[group][0]}</a></nav>',1)
        if group=='book-reviews':
            body=book_reviews.render(body,a['book'])
        companion_posts = []
        for key in a.get('companion_posts', []):
            if not re.fullmatch(r'(?:blog|stories)/'+SLUG, key):
                raise ValueError('Unsafe companion post path')
            post = json.loads((root/'content'/(key+'.json')).read_text())
            companion_posts.append((key, post))
        if companion_posts:
            body += '<section class="source-note"><h2>Read the story. Explore the setting.</h2><ul>'+''.join('<li><a href="/'+key+'/">'+esc(post['title'])+'</a> — '+esc(post['category'])+'</li>' for key,post in companion_posts)+'</ul></section>'
        selected=[eps[id] for id in a['episode_ids'] if id in eps]
        if companion_posts and selected:
            e=selected[0]
            body=body.replace('</header>', '</header><p><a class="button button-primary" href="'+episode_path(e)+'#listen">Listen to the featured episode →</a></p>', 1)
        body+='<section class="guide-next"><h2>Continue exploring</h2>'
        for slug in a.get('related_articles', []):
            if not re.fullmatch(SLUG,slug) or slug==a['slug']:
                raise ValueError('Invalid related article')
            related=json.loads((root/'content/articles'/(slug+'.json')).read_text())
            body+=f'<p><a class="text-link" href="/articles/{slug}/">{esc(related["title"])} →</a></p>'
        if selected:body+='<p>Related by subject; the episodes are not presented as sources for this article.</p><div class="grid">'+''.join(card(e) for e in selected)+'</div>'
        body+='<div class="support-actions buttons"><a class="button button-secondary" href="/library/paths/'+a['path']+'/">Follow the reading path</a><a class="button button-secondary" href="/articles/">Explore all illustrated guides</a><a class="button button-secondary" href="/start/">Start listening</a></div></section>'
        page=wrap(a['title'],a['description'],url,body,'Article',metadata)
        if a.get('image'):
            for attr in ('property="og:image"','name="twitter:image"'):
                page=re.sub('<meta '+attr+'[^>]*>', '<meta '+attr+' content="https://vikinglegacyandlore.com'+esc(a['pin_image'])+'">',page)
            page=page.replace('</head>','<meta property="og:image:alt" content="'+esc(a['image_alt'])+'"><meta name="twitter:image:alt" content="'+esc(a['image_alt'])+'"></head>')
        page=page.replace('<meta property="og:type" content="website">','<meta property="og:type" content="article">')
        pages['articles/'+a['slug']+'/index.html']=page
    articles.sort(key=lambda a:(not bool(a.get('image')),a['title']))
    body='<div class="eyebrow">Articles</div><h1 class="page-title">Follow the story. Find the source.</h1><p class="section-intro">Original reading guides to Viking history and Norse mythology, with visible citations and a route into the podcast.</p><div class="resource-grid">'
    links=[]
    for key,items in collections.items():
        if not items:continue
        title,summary=series[key]
        links.append(f'<a href="/{key}/">{title} →</a>')
        listing=f'<nav class="breadcrumbs" aria-label="Breadcrumb"><a href="/">Home</a> / <a href="/articles/">Articles</a></nav><h1 class="page-title">{title}</h1><p class="section-intro">{summary}</p>'
        if key=='book-reviews':
            listing+='<p>'+book_reviews.DISCLOSURE+'</p>'
        items.sort(key=lambda x:x['title'])
        groups=sorted({x['country'] for x in items}) if key=='destinations' else ['Books']
        for label in groups:
            listing+=f'<section><h2>{esc(label)}</h2><div class="resource-grid">'
            listing+=''.join(article_card(x) for x in items if x.get('country','Books')==label)
            listing+='</div></section>'
        if key=='destinations':
            listing+='<section class="source-note"><h2>Travel partnerships</h2><p>Planning a port visit or a guided trip? <a href="/contact/">Talk to us about sponsoring a destination guide.</a> We label paid partnerships and retain editorial control.</p></section>'
        pages[key+'/index.html']=wrap(title,summary,'/'+key+'/',listing)
    if links:
        body=body.replace('<div class="resource-grid">','<nav class="research-nav" aria-label="Article series">'+''.join(links)+'</nav><div class="resource-grid">')
    body+=''.join(article_card(a) for a in articles)
    body+='</div><div class="support-actions buttons"><a class="button button-secondary" href="/start/">Start listening</a><a class="button button-secondary" href="/library/">Explore the Norse Library</a></div>'
    pages['articles/index.html']=wrap('Viking History & Norse Mythology Articles','Original, cited guides to Viking history and Norse mythology with related podcast episodes and reading paths.','/articles/',body)
    return pages
